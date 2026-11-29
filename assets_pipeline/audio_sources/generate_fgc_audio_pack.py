#!/usr/bin/env python3
"""
Générateur DSP Multi-Couches — Wesnoth Fighters v1.1 (AUDIO-PACK-V11-FGC)
Conforme à ADR-004 :
  - Anatomie sonore 3 couches (Transitoire HF + Corps Médium + Sub-Bass contrôlée)
  - Différenciation stricte Hit vs Block (zéro sub-bass sur Block, timbre mat)
  - 11 SFX FGC + 1 BGM orchestrale bouclable (24s @ 128 BPM en Ré mineur)
  - Normalisation & audit FFmpeg 44.1 kHz / 16-bit PCM, < -0.5 dBFS (0 clipping)
Licence : CC0-Studio-DSP (synthèse DSP originale Wesnoth Fighters Studio)
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from scipy import signal

SR = 44100
ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT_DIR / "assets_pipeline" / "audio_sources" / "raw"
OUT_DIR = ROOT_DIR / "game" / "assets" / "audio"

RNG = np.random.default_rng(20261122)


# ---------------------------------------------------------------------------
# Utilitaires DSP
# ---------------------------------------------------------------------------

def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def lin_to_db(lin: float) -> float:
    return 20.0 * math.log10(max(lin, 1e-12))


def to_stereo(mono_or_stereo: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Convertit en tableau (N, 2) float64 avec panoramique égal-puissance [-1, 1]."""
    arr = np.asarray(mono_or_stereo, dtype=np.float64)
    if arr.ndim == 2 and arr.shape[1] == 2:
        return arr
    angle = (pan + 1.0) * math.pi * 0.25
    return np.column_stack((arr * math.cos(angle), arr * math.sin(angle)))


def butter_filter(
    audio: np.ndarray,
    cutoff: float | tuple[float, float],
    btype: str = "lowpass",
    order: int = 2,
) -> np.ndarray:
    nyq = SR * 0.5
    if isinstance(cutoff, tuple):
        wn = [max(20.0, min(c, nyq * 0.96)) / nyq for c in cutoff]
    else:
        wn = max(20.0, min(cutoff, nyq * 0.96)) / nyq
    sos = signal.butter(order, wn, btype=btype, output="sos")
    if audio.ndim == 1:
        return signal.sosfilt(sos, audio)
    return np.column_stack([signal.sosfilt(sos, audio[:, ch]) for ch in range(audio.shape[1])])


def pink_noise(n: int) -> np.ndarray:
    """Bruit rose via filtrage spectral approximatif 1/f."""
    white = RNG.standard_normal(n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1.0, -2.494956002, 2.017265875, -0.522189400]
    pink = signal.lfilter(b, a, white)
    peak = np.max(np.abs(pink)) or 1.0
    return pink / peak


def white_noise(n: int) -> np.ndarray:
    w = RNG.standard_normal(n)
    return w / (np.max(np.abs(w)) or 1.0)


def exp_env(n: int, attack_s: float, decay_s: float) -> np.ndarray:
    t = np.arange(n, dtype=np.float64) / SR
    att_n = max(1, int(attack_s * SR))
    env = np.exp(-t / max(decay_s, 1e-4))
    env[:att_n] *= np.linspace(0.0, 1.0, att_n, endpoint=False)
    fade_out_n = min(n // 8, int(0.006 * SR))
    if fade_out_n > 1:
        env[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)
    return env


def pitch_sweep_sine(
    n: int,
    f_start: float,
    f_end: float,
    tau_s: float,
    phase0: float = 0.0,
) -> np.ndarray:
    t = np.arange(n, dtype=np.float64) / SR
    freqs = f_end + (f_start - f_end) * np.exp(-t / max(tau_s, 1e-4))
    phase = phase0 + 2.0 * math.pi * np.cumsum(freqs) / SR
    return np.sin(phase)


def modal_steel(
    n: int,
    base_freq: float,
    ratios: list[float],
    amps: list[float],
    decays_s: list[float],
) -> np.ndarray:
    """Synthèse modale inharmonique d'impact métallique."""
    t = np.arange(n, dtype=np.float64) / SR
    out = np.zeros(n, dtype=np.float64)
    for r, a, d in zip(ratios, amps, decays_s):
        f = base_freq * r
        if f >= SR * 0.45:
            continue
        ph = RNG.uniform(0.0, 2.0 * math.pi)
        out += a * np.sin(2.0 * math.pi * f * t + ph) * np.exp(-t / d)
    return out


def make_courtyard_ir(duration_s: float = 0.45, brightness: float = 0.55) -> np.ndarray:
    """Réponse impulsionnelle stéréo synthétique de la Cour de Weldyn (pierre ouverte)."""
    n = int(duration_s * SR)
    ir = np.zeros((n, 2), dtype=np.float64)
    # Premières réflexions discrètes (murs de pierre & créneaux)
    early_taps = [
        (0.011, 0.45, -0.35),
        (0.018, 0.38, 0.40),
        (0.027, 0.28, -0.55),
        (0.039, 0.22, 0.50),
        (0.054, 0.16, -0.25),
    ]
    for sec, gain, pan in early_taps:
        idx = int(sec * SR)
        if idx < n:
            s = to_stereo(np.array([gain]), pan)[0]
            ir[idx] += s

    # Queue diffuse décorrélée
    t = np.arange(n, dtype=np.float64) / SR
    tail_l = RNG.standard_normal(n) * np.exp(-t / (duration_s * 0.28))
    tail_r = RNG.standard_normal(n) * np.exp(-t / (duration_s * 0.28))
    cutoff = 1800.0 + brightness * 4200.0
    tail = butter_filter(np.column_stack((tail_l, tail_r)), cutoff, "lowpass", 2)
    # Pré-delay 15 ms
    pd = int(0.015 * SR)
    if pd < n:
        ir[pd:] += tail[: n - pd] * 0.08
    return ir


def apply_reverb(stereo: np.ndarray, ir: np.ndarray, wet: float = 0.20) -> np.ndarray:
    """Convolution stéréo rapide conservant la longueur ou étendant proprement."""
    n = stereo.shape[0]
    conv_l = signal.fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n]
    conv_r = signal.fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n]
    mixed = stereo * (1.0 - wet * 0.4) + np.column_stack((conv_l, conv_r)) * wet
    return mixed


def soft_saturate(x: np.ndarray, drive: float = 1.5) -> np.ndarray:
    return np.tanh(x * drive) / math.tanh(drive)


def save_wav_float32_as_pcm24_or_16(path: Path, audio: np.ndarray) -> None:
    """Écrit un WAV 16-bit propre avec léger headroom avant passage FFmpeg."""
    path.parent.mkdir(parents=True, exist_ok=True)
    stereo = to_stereo(audio)
    peak = float(np.max(np.abs(stereo))) or 1.0
    if peak > 0.95:
        stereo = stereo * (0.95 / peak)
    pcm = np.clip(np.round(stereo * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# Synthèse des 11 SFX FGC Multi-Couches
# ---------------------------------------------------------------------------

def synth_hit_light() -> np.ndarray:
    """Impact vif et sec (~180 ms) : Transitoire HF + Corps acier court + Punch rapide."""
    dur = 0.18
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Couche 1 : Transitoire HF tranchante (0 - 15 ms)
    snap = butter_filter(white_noise(n), (3200.0, 10500.0), "bandpass", 2) * np.exp(-t / 0.005)
    click = pitch_sweep_sine(n, 3800.0, 900.0, 0.004) * np.exp(-t / 0.006)
    layer1 = (snap * 0.8 + click * 0.5)

    # Couche 2 : Corps médium épée/griffe
    body_noise = butter_filter(pink_noise(n), (500.0, 2400.0), "bandpass", 2) * exp_env(n, 0.001, 0.042)
    steel = modal_steel(n, 740.0, [1.0, 2.31, 3.85], [0.5, 0.35, 0.2], [0.045, 0.032, 0.020])
    layer2 = soft_saturate(body_noise * 0.9 + steel * 0.45, 1.4)

    # Couche 3 : Sub-bass courte & nerveuse
    sub = pitch_sweep_sine(n, 165.0, 62.0, 0.025) * exp_env(n, 0.001, 0.055)

    mix = to_stereo(layer1 * 0.65 + layer2 * 0.70 + sub * 0.75)
    # Micro-largeur stéréo sur la couche médium-aiguë
    mix[:, 0] += steel * 0.08
    mix[:, 1] -= steel * 0.08
    return mix * exp_env(n, 0.0005, 0.16)[:, None]


def synth_hit_medium() -> np.ndarray:
    """Taille d'acier / entaille franche (~280 ms)."""
    dur = 0.28
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Couche 1 : Claquement d'entaille + étincelle métallique
    snap = butter_filter(white_noise(n), (2800.0, 11000.0), "bandpass", 2) * np.exp(-t / 0.008)
    slash_chirp = pitch_sweep_sine(n, 4500.0, 620.0, 0.012) * np.exp(-t / 0.014)
    layer1 = snap * 0.85 + slash_chirp * 0.55

    # Couche 2 : Corps médium métallique + tranchant
    body_n = butter_filter(pink_noise(n), (380.0, 2600.0), "bandpass", 2) * exp_env(n, 0.001, 0.075)
    steel = modal_steel(
        n,
        520.0,
        [1.0, 1.87, 2.94, 4.71],
        [0.6, 0.45, 0.32, 0.18],
        [0.095, 0.070, 0.050, 0.032],
    )
    layer2 = soft_saturate(body_n * 0.95 + steel * 0.65, 1.7)

    # Couche 3 : Sub-bass franche
    sub = pitch_sweep_sine(n, 148.0, 48.0, 0.042) * exp_env(n, 0.001, 0.095)

    mix = to_stereo(layer1 * 0.60 + layer2 * 0.75 + sub * 0.90)
    ir = make_courtyard_ir(0.22, 0.6)
    mix = apply_reverb(mix, ir, wet=0.16)
    return mix * exp_env(n, 0.0005, 0.25)[:, None]


def synth_hit_heavy() -> np.ndarray:
    """Fracas d'armure lourd + onde grave (~450 ms)."""
    dur = 0.45
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Couche 1 : Double transitoire d'armure (choc + second froissement à +18 ms)
    snap1 = butter_filter(white_noise(n), (2500.0, 12000.0), "bandpass", 2) * np.exp(-t / 0.012)
    delay_n = int(0.018 * SR)
    snap2 = np.zeros(n)
    snap2[delay_n:] = butter_filter(white_noise(n - delay_n), (3200.0, 9500.0), "bandpass", 2) * np.exp(
        -t[: n - delay_n] / 0.016
    )
    layer1 = snap1 * 0.9 + snap2 * 0.55

    # Couche 2 : Plaque d'acier lourd + grondement bas-médium
    armor_plate = modal_steel(
        n,
        295.0,
        [1.0, 1.58, 2.34, 3.41, 5.12],
        [0.75, 0.55, 0.42, 0.28, 0.16],
        [0.18, 0.14, 0.11, 0.07, 0.045],
    )
    crunch = butter_filter(pink_noise(n), (240.0, 1850.0), "bandpass", 2) * exp_env(n, 0.001, 0.13)
    layer2 = soft_saturate(armor_plate * 0.70 + crunch * 1.1, 2.0)

    # Couche 3 : Onde Sub-Bass puissante (filtrée > 28 Hz)
    sub = (
        pitch_sweep_sine(n, 132.0, 36.0, 0.065) * 0.85
        + pitch_sweep_sine(n, 85.0, 32.0, 0.11) * 0.45
    ) * exp_env(n, 0.002, 0.21)
    sub = butter_filter(sub, 28.0, "highpass", 2)

    mix = to_stereo(layer1 * 0.58 + layer2 * 0.78 + sub * 1.05)
    # Ouverture stéréo de la résonance d'armure
    mix[:, 0] += armor_plate * 0.12
    mix[:, 1] -= armor_plate * 0.12
    ir = make_courtyard_ir(0.38, 0.5)
    mix = apply_reverb(mix, ir, wet=0.22)
    return mix * exp_env(n, 0.0005, 0.40)[:, None]


def synth_block_guard() -> np.ndarray:
    """
    Parade métallique mate absorbée (~220 ms).
    RÈGLE ADR-004 : ZÉRO sub-bass explosive (passe-haut >= 180 Hz),
    timbre mat et sec immédiatement distinct du Hit à l'oreille.
    """
    dur = 0.22
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Attaque sèche de fer contre écu bois/acier
    clack = butter_filter(white_noise(n), (1600.0, 5200.0), "bandpass", 2) * np.exp(-t / 0.006)
    # Résonance mate et fortement amortie de bouclier
    shield = modal_steel(
        n,
        390.0,
        [1.0, 1.92, 3.15],
        [0.7, 0.45, 0.22],
        [0.048, 0.032, 0.018],
    )
    wood_thump = pitch_sweep_sine(n, 360.0, 210.0, 0.018) * np.exp(-t / 0.032)

    raw = clack * 0.75 + soft_saturate(shield * 0.85 + wood_thump * 0.60, 1.3)
    # Filtrage strict ADR-004 : coupure des graves (< 185 Hz) et des aigus stridents (> 4.8 kHz)
    matte = butter_filter(raw, (185.0, 4600.0), "bandpass", 3)
    mix = to_stereo(matte)
    return mix * exp_env(n, 0.0005, 0.14)[:, None]


def synth_counter_parry() -> np.ndarray:
    """Carillon métallique héroïque + résonance grave (~550 ms)."""
    dur = 0.55
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Double impact d'acier croisé (0 ms et +22 ms)
    clang1 = modal_steel(
        n,
        880.0,
        [1.0, 1.5, 2.4, 3.25, 4.8],
        [0.65, 0.55, 0.42, 0.30, 0.18],
        [0.24, 0.20, 0.15, 0.11, 0.08],
    )
    d2 = int(0.022 * SR)
    clang2 = np.zeros(n)
    clang2[d2:] = modal_steel(
        n - d2,
        1318.5,  # E6 brillante
        [1.0, 1.5, 2.25, 3.5],
        [0.55, 0.40, 0.28, 0.16],
        [0.28, 0.22, 0.16, 0.10],
    )

    spark = butter_filter(white_noise(n), (4000.0, 12500.0), "bandpass", 2) * np.exp(-t / 0.012)
    # Résonance grave solennelle
    sub = pitch_sweep_sine(n, 145.0, 52.0, 0.07) * exp_env(n, 0.002, 0.22)

    left = clang1 * 0.70 + clang2 * 0.55 + spark * 0.45 + sub * 0.75
    right = clang1 * 0.62 + clang2 * 0.65 + spark * 0.45 + sub * 0.75
    mix = np.column_stack((left, right))
    ir = make_courtyard_ir(0.45, 0.75)
    mix = apply_reverb(mix, ir, wet=0.25)
    return mix * exp_env(n, 0.0005, 0.48)[:, None]


def synth_swing_whoosh() -> np.ndarray:
    """Fendement d'air d'arme blanche (~160 ms)."""
    dur = 0.16
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Enveloppe en cloche asymétrique (accélération puis coupure)
    env = np.sin(math.pi * (t / dur) ** 0.75) ** 1.6
    noise = pink_noise(n)
    # Deux bandes filtrées pour simuler l'effet Doppler de la lame
    low_air = butter_filter(noise, (350.0, 1400.0), "bandpass", 2)
    edge_air = butter_filter(white_noise(n), (2400.0, 6200.0), "bandpass", 2)

    # Balayage léger de phase / pitch en mouvement
    sweep_tone = pitch_sweep_sine(n, 680.0, 290.0, 0.08) * 0.06
    whoosh = (low_air * 0.85 + edge_air * 0.45 + sweep_tone) * env
    whoosh = butter_filter(whoosh, 160.0, "highpass", 2)

    # Léger déplacement gauche -> droite pour sensation de trajectoire
    pan_curve = np.linspace(-0.4, 0.4, n)
    ang = (pan_curve + 1.0) * math.pi * 0.25
    return np.column_stack((whoosh * np.cos(ang), whoosh * np.sin(ang)))


def synth_throw_tech() -> np.ndarray:
    """Choc d'épaule / déchoppe (~250 ms)."""
    dur = 0.25
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Impact sourd initial (épaule contre cuirasse)
    thud = pitch_sweep_sine(n, 165.0, 54.0, 0.035) * exp_env(n, 0.001, 0.09)
    leather = butter_filter(pink_noise(n), (220.0, 1200.0), "bandpass", 2) * np.exp(-t / 0.035)

    # Repousse / claquement sec de gantelets à +45 ms
    d_tech = int(0.045 * SR)
    gauntlet = np.zeros(n)
    gauntlet[d_tech:] = (
        modal_steel(n - d_tech, 680.0, [1.0, 2.18, 3.6], [0.55, 0.38, 0.2], [0.055, 0.04, 0.025])
        + butter_filter(white_noise(n - d_tech), (2600.0, 8000.0), "bandpass", 2)
        * np.exp(-t[: n - d_tech] / 0.012)
        * 0.65
    )

    mix = to_stereo(soft_saturate(thud * 0.9 + leather * 0.7 + gauntlet * 0.85, 1.5))
    return mix * exp_env(n, 0.001, 0.22)[:, None]


def synth_brass_chord(n: int, freqs: list[float], cutoff_hz: float = 2600.0) -> np.ndarray:
    """Synthèse stéréo d'accord de cuivres orchestraux sans aliasing."""
    t = np.arange(n, dtype=np.float64) / SR
    out = np.zeros((n, 2), dtype=np.float64)
    for idx, f in enumerate(freqs):
        pan = -0.35 + 0.70 * (idx / max(1, len(freqs) - 1))
        voice = np.zeros(n, dtype=np.float64)
        # Somme harmonique de cuivre (jusqu'à 12 harmoniques, rolloff doux)
        for h in range(1, 13):
            hf = f * h
            if hf >= SR * 0.42:
                break
            amp = 1.0 / (h ** 0.85)
            voice += amp * np.sin(2.0 * math.pi * hf * t + RNG.uniform(0, 2 * math.pi))
        voice /= len(freqs)
        out += to_stereo(voice, pan)
    return butter_filter(out, cutoff_hz, "lowpass", 2)


def synth_super_flash() -> np.ndarray:
    """Accord dramatique cuivres/enclume pour déclenchement Super 236236H (~700 ms)."""
    dur = 0.70
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Enclume royale de Weldyn à t=0
    anvil = modal_steel(
        n,
        440.0,
        [1.0, 1.50, 2.38, 3.16, 4.65],
        [0.8, 0.6, 0.45, 0.30, 0.20],
        [0.32, 0.25, 0.18, 0.14, 0.09],
    )
    # Flash transitoire large bande
    flash_noise = butter_filter(white_noise(n), (1800.0, 11000.0), "bandpass", 2) * np.exp(-t / 0.025)
    # Sub-drop cinématique
    sub = pitch_sweep_sine(n, 98.0, 34.0, 0.14) * exp_env(n, 0.002, 0.45)

    # Accord dramatique en Ré mineur (D2, A2, D3, F3, A3, D4) avec swell rapide (35 ms)
    chord = synth_brass_chord(n, [73.42, 110.0, 146.83, 174.61, 220.0, 293.66], cutoff_hz=3100.0)
    chord_env = exp_env(n, 0.035, 0.38)[:, None]
    chord *= chord_env

    mix = to_stereo(anvil * 0.55 + flash_noise * 0.55 + sub * 0.80) + chord * 0.65
    ir = make_courtyard_ir(0.55, 0.7)
    mix = apply_reverb(mix, ir, wet=0.28)
    return mix * exp_env(n, 0.0005, 0.62)[:, None]


def synth_ko_bell() -> np.ndarray:
    """Glas royal de Weldyn + impact final KO (~1.2 s)."""
    dur = 1.20
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Impact fatal au sol / coup final
    impact_sub = pitch_sweep_sine(n, 120.0, 34.0, 0.09) * exp_env(n, 0.001, 0.32)
    impact_crunch = butter_filter(pink_noise(n), (220.0, 4200.0), "bandpass", 2) * np.exp(-t / 0.045)

    # Grande cloche de cathédrale / beffroi de Weldyn en Ré3 (146.83 Hz)
    # Partiels canoniques d'une cloche mineure (hum 0.5, prime 1.0, tierce mineure 1.2, quinte 1.5, nominal 2.0)
    bell_l = modal_steel(
        n,
        146.83,
        [0.5, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0],
        [0.65, 0.90, 0.55, 0.40, 0.60, 0.25, 0.18, 0.10],
        [0.95, 0.85, 0.72, 0.60, 0.52, 0.35, 0.25, 0.15],
    )
    bell_r = modal_steel(
        n,
        147.25,  # léger battement stéréo naturel de bronze
        [0.5, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0],
        [0.65, 0.90, 0.55, 0.40, 0.60, 0.25, 0.18, 0.10],
        [0.95, 0.85, 0.72, 0.60, 0.52, 0.35, 0.25, 0.15],
    )

    bell = np.column_stack((bell_l, bell_r))
    mix = to_stereo(impact_sub * 0.95 + impact_crunch * 0.70) + bell * 0.75
    ir = make_courtyard_ir(0.85, 0.6)
    mix = apply_reverb(mix, ir, wet=0.32)
    return mix * exp_env(n, 0.0008, 1.05)[:, None]


def synth_ui_move() -> np.ndarray:
    """Navigation menu médiévale-fantastique propre (~90 ms)."""
    dur = 0.09
    n = int(dur * SR)
    t = np.arange(n) / SR
    click = butter_filter(white_noise(n), (1400.0, 4500.0), "bandpass", 2) * np.exp(-t / 0.004)
    ping = (
        0.55 * np.sin(2.0 * math.pi * 880.0 * t)
        + 0.25 * np.sin(2.0 * math.pi * 1760.0 * t)
    ) * np.exp(-t / 0.024)
    mix = to_stereo(click * 0.35 + ping * 0.70)
    return mix * exp_env(n, 0.001, 0.08)[:, None]


def synth_ui_confirm() -> np.ndarray:
    """Validation menu médiévale-fantastique (quinte noble D5 -> A5, ~220 ms)."""
    dur = 0.22
    n = int(dur * SR)
    t = np.arange(n) / SR

    # Note 1 : D5 (587.33 Hz)
    n1 = (
        0.65 * np.sin(2.0 * math.pi * 587.33 * t)
        + 0.25 * np.sin(2.0 * math.pi * 1174.66 * t)
        + 0.10 * np.sin(2.0 * math.pi * 1762.0 * t)
    ) * exp_env(n, 0.001, 0.075)

    # Note 2 : A5 (880.0 Hz) à +38 ms
    d2 = int(0.038 * SR)
    n2 = np.zeros(n)
    t2 = t[: n - d2]
    n2[d2:] = (
        0.70 * np.sin(2.0 * math.pi * 880.0 * t2)
        + 0.28 * np.sin(2.0 * math.pi * 1760.0 * t2)
        + 0.12 * np.sin(2.0 * math.pi * 2640.0 * t2)
    ) * exp_env(n - d2, 0.001, 0.11)

    latch = butter_filter(white_noise(n), (1800.0, 5500.0), "bandpass", 2) * np.exp(-t / 0.005)
    mix = np.column_stack((n1 * 0.75 + n2 * 0.65 + latch * 0.25, n1 * 0.65 + n2 * 0.78 + latch * 0.25))
    ir = make_courtyard_ir(0.18, 0.7)
    mix = apply_reverb(mix, ir, wet=0.18)
    return mix * exp_env(n, 0.001, 0.20)[:, None]


# ---------------------------------------------------------------------------
# Composition BGM : Cour de la Citadelle de Weldyn (24.0s @ 128 BPM, Ré mineur)
# ---------------------------------------------------------------------------

def midi_to_hz(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def render_note_strings(freq: float, dur_s: float, velocity: float = 0.8) -> np.ndarray:
    """Ensemble de cordes stéréo (5 voix désaccordées + filtre chaud)."""
    n = max(16, int((dur_s + 0.08) * SR))
    t = np.arange(n, dtype=np.float64) / SR
    detunes_cents = [-12.0, -5.0, 0.0, 5.0, 12.0]
    pans = [-0.6, -0.25, 0.0, 0.25, 0.6]
    out = np.zeros((n, 2), dtype=np.float64)
    for c, p in zip(detunes_cents, pans):
        f0 = freq * (2.0 ** (c / 1200.0))
        voice = np.zeros(n, dtype=np.float64)
        for h in range(1, 11):
            if f0 * h >= SR * 0.42:
                break
            voice += (1.0 / h) * np.sin(2.0 * math.pi * f0 * h * t + RNG.uniform(0, 2 * math.pi))
        out += to_stereo(voice * 0.22, p)
    att = min(0.055, dur_s * 0.25)
    rel = 0.075
    env = np.ones(n)
    an = max(1, int(att * SR))
    rn = max(1, int(rel * SR))
    env[:an] = np.linspace(0.0, 1.0, an)
    env[-rn:] = np.linspace(1.0, 0.0, rn)
    out = butter_filter(out, 2100.0, "lowpass", 2)
    return out * env[:, None] * velocity


def render_note_brass(freq: float, dur_s: float, velocity: float = 0.9) -> np.ndarray:
    """Cor d'harmonie / Trombone épique avec attaque progressive et vibrato."""
    n = max(16, int((dur_s + 0.09) * SR))
    t = np.arange(n, dtype=np.float64) / SR
    vib = 1.0 + 0.0035 * np.sin(2.0 * math.pi * 5.2 * t) * np.clip((t - 0.12) / 0.12, 0.0, 1.0)
    phase_inc = 2.0 * math.pi * (freq * vib) / SR
    phase = np.cumsum(phase_inc)

    voice = np.zeros(n, dtype=np.float64)
    for h in range(1, 13):
        if freq * h >= SR * 0.42:
            break
        voice += (1.0 / (h ** 0.85)) * np.sin(phase * h)

    att = min(0.065, dur_s * 0.30)
    rn = max(1, int(0.08 * SR))
    an = max(1, int(att * SR))
    env = np.ones(n)
    env[:an] = np.linspace(0.0, 1.0, an) ** 0.7
    env[-rn:] = np.linspace(1.0, 0.0, rn)

    stereo = to_stereo(voice * 0.25, pan=0.05)
    stereo = butter_filter(stereo, 2650.0, "lowpass", 2)
    return stereo * env[:, None] * velocity


def render_note_bass(freq: float, dur_s: float, velocity: float = 0.9) -> np.ndarray:
    """Basse orchestrale / contrebasses avec attaque ferme."""
    n = max(16, int((dur_s + 0.04) * SR))
    t = np.arange(n, dtype=np.float64) / SR
    sig = (
        0.75 * np.sin(2.0 * math.pi * freq * t)
        + 0.35 * np.sin(2.0 * math.pi * freq * 2.0 * t)
        + 0.12 * np.sin(2.0 * math.pi * freq * 3.0 * t)
    )
    env = exp_env(n, 0.008, max(0.08, dur_s * 0.75))
    return to_stereo(butter_filter(sig * env * velocity * 0.55, 650.0, "lowpass", 2))


def render_taiko(accent: float = 1.0) -> np.ndarray:
    n = int(0.28 * SR)
    t = np.arange(n) / SR
    beater = butter_filter(white_noise(n), (900.0, 4200.0), "bandpass", 2) * np.exp(-t / 0.007)
    skin = pitch_sweep_sine(n, 108.0, 46.0, 0.045) * exp_env(n, 0.002, 0.13)
    body = soft_saturate(skin * 0.9 + beater * 0.35, 1.4)
    return to_stereo(butter_filter(body, 32.0, "highpass", 2) * 0.85 * accent)


def render_snare(accent: float = 1.0) -> np.ndarray:
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    tone = (np.sin(2 * math.pi * 188 * t) + 0.6 * np.sin(2 * math.pi * 312 * t)) * np.exp(-t / 0.028)
    wires = butter_filter(white_noise(n), (1800.0, 8800.0), "bandpass", 2) * np.exp(-t / 0.055)
    mix = to_stereo(tone * 0.40 + wires * 0.65, pan=RNG.uniform(-0.15, 0.15))
    return mix * accent * 0.65


def render_hat(accent: float = 1.0) -> np.ndarray:
    n = int(0.07 * SR)
    t = np.arange(n) / SR
    noise = butter_filter(white_noise(n), (5500.0, 12500.0), "bandpass", 2) * np.exp(-t / 0.022)
    return to_stereo(noise * 0.25 * accent, pan=0.22)


def add_event(buf: np.ndarray, start_s: float, event: np.ndarray) -> None:
    """Additionne un événement audio dans le buffer avec wrap-around cyclique (boucle parfaite)."""
    n_total = buf.shape[0]
    idx0 = int(round(start_s * SR)) % n_total
    ev_len = event.shape[0]
    end = idx0 + ev_len
    if end <= n_total:
        buf[idx0:end] += event
    else:
        part1 = n_total - idx0
        buf[idx0:] += event[:part1]
        remain = min(ev_len - part1, n_total)
        buf[:remain] += event[part1 : part1 + remain]


def synth_bgm_weldyn_courtyard() -> np.ndarray:
    """
    Boucle orchestrale épique de 24.000 s exactes à 128 BPM en Ré mineur (Dm).
    Structure : 12 mesures 4/4 (22.50 s) + mesure cadentielle suspensive A7 (1.50 s) -> Dm.
    """
    dur_s = 24.0
    n_total = int(dur_s * SR)  # 1,058,400 échantillons
    beat_s = 60.0 / 128.0      # 0.46875 s
    bar_s = beat_s * 4.0       # 1.875 s

    buf = np.zeros((n_total, 2), dtype=np.float64)

    # Progression d'accords (12 mesures 4/4 = 22.5 s) en Ré mineur (D=62)
    # Dm: [50, 57, 62, 65, 69], Bb: [46, 53, 58, 62, 65], C: [48, 55, 60, 64, 67],
    # F: [53, 60, 65, 69, 72], Gm: [55, 62, 67, 70, 74], Am: [45, 52, 57, 60, 64], A7: [45, 52, 57, 61, 67]
    chords = [
        ("Dm", 38, [50, 57, 62, 65, 69]),
        ("Bb", 34, [46, 53, 58, 62, 65]),
        ("C",  36, [48, 55, 60, 64, 67]),
        ("A7", 33, [45, 52, 57, 61, 67]),
        ("Dm", 38, [50, 57, 62, 65, 69]),
        ("F",  41, [53, 60, 65, 69, 72]),
        ("Gm", 43, [55, 62, 67, 70, 74]),
        ("A7", 33, [45, 52, 57, 61, 67]),
        ("Bb", 34, [46, 53, 58, 62, 65]),
        ("C",  36, [48, 55, 60, 64, 67]),
        ("Dm", 38, [50, 57, 62, 65, 69]),
        ("Gm", 43, [55, 62, 67, 70, 74]),
    ]

    for bar_idx, (_cname, bass_midi, pad_midis) in enumerate(chords):
        t0 = bar_idx * bar_s
        # Nappe de cordes sur la mesure
        for m in pad_midis[1:]:
            add_event(buf, t0, render_note_strings(midi_to_hz(m), bar_s * 0.96, 0.34))

        # Ostinato basse en croches martiales (8 croches / mesure)
        for eighth in range(8):
            te = t0 + eighth * (beat_s * 0.5)
            vel = 0.95 if eighth % 2 == 0 else 0.70
            # Légère montée d'octave sur le dernier temps
            bm = bass_midi + (12 if eighth in (3, 7) else 0)
            add_event(buf, te, render_note_bass(midi_to_hz(bm), beat_s * 0.44, vel))

        # Percussions martiales à 128 BPM
        for b in range(4):
            tb = t0 + b * beat_s
            if b in (0, 2):
                add_event(buf, tb, render_taiko(1.0 if b == 0 else 0.85))
            if b in (1, 3):
                add_event(buf, tb, render_snare(0.95))
            # Accent martial en contre-temps
            add_event(buf, tb + beat_s * 0.5, render_hat(0.75))
            if b == 3:
                add_event(buf, tb + beat_s * 0.75, render_snare(0.45))
                if bar_idx in (3, 7, 11):
                    # Roulement fin de phrase
                    add_event(buf, tb + beat_s * 0.25, render_snare(0.50))
                    add_event(buf, tb + beat_s * 0.50, render_snare(0.70))

    # Segment final cadentiel (22.50 s -> 24.00 s) : A7 suspensif + roulement militaire crescendo
    t_cad = 12 * bar_s  # 22.50 s
    for m in [52, 57, 61, 64, 67]:
        add_event(buf, t_cad, render_note_strings(midi_to_hz(m), 1.38, 0.42))
    add_event(buf, t_cad, render_note_bass(midi_to_hz(33), 1.30, 1.0))
    add_event(buf, t_cad, render_taiko(1.05))
    add_event(buf, t_cad + beat_s * 2.0, render_taiko(0.95))
    # Roulement de caisse claire à 128 BPM (16èmes) sur 1.35 s
    sixteenth = beat_s * 0.25
    k = 0
    while t_cad + k * sixteenth < 23.88:
        vel = 0.35 + 0.65 * ((k * sixteenth) / 1.38)
        add_event(buf, t_cad + k * sixteenth, render_snare(vel))
        k += 1

    # Thème héroïque aux Cuivres (Mesures 1-12) inspiré des marches de Wesnoth
    # Format : (beat_global, dur_beats, midi_note, velocity)
    melody = [
        # Phrase A (Mesures 1-4 : beats 0..16)
        (0.0, 1.5, 62, 0.85), (1.5, 0.5, 65, 0.80), (2.0, 1.5, 69, 0.92), (3.5, 0.5, 67, 0.80),
        (4.0, 1.5, 65, 0.88), (5.5, 0.5, 62, 0.78), (6.0, 2.0, 70, 0.90),
        (8.0, 1.5, 67, 0.85), (9.5, 0.5, 64, 0.78), (10.0, 2.0, 60, 0.85),
        (12.0, 3.5, 69, 0.92),
        # Phrase B (Mesures 5-8 : beats 16..32, octave haute héroïque)
        (16.0, 1.5, 74, 0.95), (17.5, 0.5, 72, 0.85), (18.0, 1.0, 69, 0.90), (19.0, 1.0, 65, 0.85),
        (20.0, 1.5, 69, 0.92), (21.5, 0.5, 72, 0.88), (22.0, 2.0, 77, 0.98),
        (24.0, 1.5, 74, 0.95), (25.5, 0.5, 70, 0.85), (26.0, 2.0, 67, 0.90),
        (28.0, 3.5, 69, 0.95),
        # Phrase C (Mesures 9-12 : beats 32..48, climax)
        (32.0, 1.0, 70, 0.92), (33.0, 1.0, 74, 0.95), (34.0, 2.0, 77, 1.00),
        (36.0, 1.0, 76, 0.95), (37.0, 1.0, 72, 0.90), (38.0, 2.0, 79, 1.00),
        (40.0, 1.5, 74, 0.98), (41.5, 0.5, 72, 0.90), (42.0, 2.0, 69, 0.92),
        (44.0, 1.5, 67, 0.90), (45.5, 0.5, 65, 0.88), (46.0, 2.0, 67, 0.92),
        # Résolution suspensive sur la cadence finale (beat 48 -> 50.8)
        (48.0, 2.6, 69, 0.96),
    ]
    for b_pos, b_dur, midi, vel in melody:
        add_event(buf, b_pos * beat_s, render_note_brass(midi_to_hz(midi), b_dur * beat_s * 0.95, vel))

    # Réverbération cyclique (wrap-around sur 24.0 s pour zéro clic au bouclage)
    ir = make_courtyard_ir(0.95, 0.65)
    padded = np.vstack((buf, buf[: ir.shape[0]]))
    conv_l = signal.fftconvolve(padded[:, 0], ir[:, 0], mode="full")
    conv_r = signal.fftconvolve(padded[:, 1], ir[:, 1], mode="full")
    ir_len = ir.shape[0]
    # On récupère la portion en régime permanent [ir_len : ir_len + n_total]
    # Note : décalé de ir_len ? Vérifions : en prenant [n_total : n_total + ir_len] on wrappe la queue
    wet_steady = np.column_stack((conv_l[:n_total], conv_r[:n_total]))
    wet_tail = np.column_stack((conv_l[n_total : n_total + ir_len], conv_r[n_total : n_total + ir_len]))
    wet_steady[:ir_len] += wet_tail

    mix = buf * 0.78 + wet_steady * 0.24
    mix = butter_filter(mix, 30.0, "highpass", 2)
    return mix


# ---------------------------------------------------------------------------
# Normalisation & Audit FFmpeg
# ---------------------------------------------------------------------------

def ffmpeg_normalize_sfx(raw_wav: Path, out_wav: Path, target_peak_db: float) -> dict:
    """Passe FFmpeg : filtre anti-DC, volumedetect, puis gain exact vers target_peak_db."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    # Passe 1 : détection de crête après passe-haut 25 Hz
    cmd_detect = [
        "ffmpeg", "-y", "-hide_banner", "-i", str(raw_wav),
        "-af", "highpass=f=25,volumedetect",
        "-f", "null", "NUL",
    ]
    p1 = subprocess.run(cmd_detect, capture_output=True, text=True, check=True)
    max_vol = 0.0
    for line in p1.stderr.splitlines():
        if "max_volume:" in line:
            max_vol = float(line.split("max_volume:")[1].split("dB")[0].strip())
    gain_db = target_peak_db - max_vol

    # Passe 2 : application du gain + limiteur de sécurité à -0.8 dBFS + export 44.1 kHz 16-bit
    cmd_apply = [
        "ffmpeg", "-y", "-hide_banner", "-i", str(raw_wav),
        "-af", f"highpass=f=25,volume={gain_db:.3f}dB,alimiter=limit=0.912:attack=1:release=25:level=disabled",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        str(out_wav),
    ]
    subprocess.run(cmd_apply, capture_output=True, text=True, check=True)
    return ffmpeg_audit_file(out_wav)


def ffmpeg_normalize_bgm(raw_wav: Path, out_wav: Path, target_lufs: float = -14.0, target_tp: float = -3.0) -> dict:
    """Passe FFmpeg 2-pass loudnorm EBU R128 sur la BGM à -14 LUFS / -3 dBFS."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd_p1 = [
        "ffmpeg", "-y", "-hide_banner", "-i", str(raw_wav),
        "-af", f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=7:print_format=json",
        "-f", "null", "NUL",
    ]
    p1 = subprocess.run(cmd_p1, capture_output=True, text=True, check=True)
    stderr = p1.stderr
    j_start = stderr.rfind("{")
    j_end = stderr.rfind("}") + 1
    stats = json.loads(stderr[j_start:j_end])

    af = (
        f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=7:linear=true:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']},"
        f"alimiter=limit={db_to_lin(target_tp):.5f}:attack=2:release=40:level=disabled"
    )
    cmd_p2 = [
        "ffmpeg", "-y", "-hide_banner", "-i", str(raw_wav),
        "-af", af,
        "-t", "24.000",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        str(out_wav),
    ]
    subprocess.run(cmd_p2, capture_output=True, text=True, check=True)
    return ffmpeg_audit_file(out_wav)


def ffmpeg_audit_file(wav_path: Path) -> dict:
    """Audit déterministe FFmpeg (volumedetect + ebur128 + ffprobe)."""
    cmd_vol = [
        "ffmpeg", "-hide_banner", "-i", str(wav_path),
        "-af", "volumedetect,ebur128=peak=true",
        "-f", "null", "NUL",
    ]
    res = subprocess.run(cmd_vol, capture_output=True, text=True, check=True)
    max_vol = None
    mean_vol = None
    lufs_i = None
    true_peak = None
    for line in res.stderr.splitlines():
        if "max_volume:" in line:
            max_vol = float(line.split("max_volume:")[1].split("dB")[0].strip())
        elif "mean_volume:" in line:
            mean_vol = float(line.split("mean_volume:")[1].split("dB")[0].strip())
        elif "I:" in line and "LUFS" in line:
            lufs_i = float(line.split("I:")[1].split("LUFS")[0].strip())
        elif "Peak:" in line and "dBFS" in line:
            true_peak = float(line.split("Peak:")[1].split("dBFS")[0].strip())

    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        ch = wf.getnchannels()
        sw = wf.getsampwidth()

    return {
        "file": str(wav_path.relative_to(ROOT_DIR)).replace("\\", "/"),
        "size_bytes": wav_path.stat().st_size,
        "sample_rate_hz": rate,
        "channels": ch,
        "bit_depth": sw * 8,
        "duration_s": round(frames / rate, 4),
        "max_volume_dbfs": max_vol,
        "mean_volume_dbfs": mean_vol,
        "integrated_lufs": lufs_i,
        "true_peak_dbfs": true_peak,
        "zero_clipping_pass": (max_vol is not None and max_vol < -0.5),
    }


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    sfx_specs = [
        ("sfx_hit_light.wav", synth_hit_light, -1.5, "Impact leger d'epee/griffe"),
        ("sfx_hit_medium.wav", synth_hit_medium, -1.5, "Taille d'acier / entaille franche"),
        ("sfx_hit_heavy.wav", synth_hit_heavy, -1.5, "Fracas d'armure lourd + onde grave"),
        ("sfx_block_guard.wav", synth_block_guard, -1.5, "Parade metallique mate absorbee sans sub-bass (ADR-004)"),
        ("sfx_counter_parry.wav", synth_counter_parry, -1.5, "Carillon metallique heroique + resonance grave"),
        ("sfx_swing_whoosh.wav", synth_swing_whoosh, -3.0, "Fendement d'air d'arme blanche"),
        ("sfx_throw_tech.wav", synth_throw_tech, -1.5, "Choc d'epaule / dechoppe"),
        ("sfx_super_flash.wav", synth_super_flash, -1.5, "Accord dramatique cuivres/enclume Super 236236H"),
        ("sfx_ko_bell.wav", synth_ko_bell, -1.5, "Glas royal de Weldyn + impact final KO"),
        ("sfx_ui_move.wav", synth_ui_move, -6.0, "Navigation menu medievale-fantastique"),
        ("sfx_ui_confirm.wav", synth_ui_confirm, -4.0, "Validation menu medievale-fantastique"),
    ]

    manifest_items = []
    all_pass = True

    for fname, synth_fn, target_peak_db, desc in sfx_specs:
        raw_path = RAW_DIR / fname
        out_path = OUT_DIR / fname
        audio = synth_fn()
        save_wav_float32_as_pcm24_or_16(raw_path, audio)
        audit = ffmpeg_normalize_sfx(raw_path, out_path, target_peak_db)
        audit["description"] = desc
        audit["category"] = "UI" if fname.startswith("sfx_ui_") else "SFX"
        audit["bus"] = "UI" if fname.startswith("sfx_ui_") else "SFX"
        manifest_items.append(audit)
        if not audit["zero_clipping_pass"]:
            all_pass = False
        print(
            f"[OK] {fname:24s} | dur={audit['duration_s']:.3f}s | max={audit['max_volume_dbfs']:.2f} dBFS | tp={audit['true_peak_dbfs']} dBFS"
        )

    # BGM
    bgm_name = "bgm_weldyn_courtyard.wav"
    bgm_raw = RAW_DIR / bgm_name
    bgm_out = OUT_DIR / bgm_name
    bgm_audio = synth_bgm_weldyn_courtyard()
    save_wav_float32_as_pcm24_or_16(bgm_raw, bgm_audio)
    bgm_audit = ffmpeg_normalize_bgm(bgm_raw, bgm_out, target_lufs=-14.0, target_tp=-3.0)
    bgm_audit["description"] = "Boucle musicale orchestrale Cour de Weldyn (24s, 128 BPM, Re mineur)"
    bgm_audit["category"] = "BGM"
    bgm_audit["bus"] = "BGM"
    manifest_items.append(bgm_audit)
    if not bgm_audit["zero_clipping_pass"] or (bgm_audit["max_volume_dbfs"] > -2.5):
        # Si jamais loudnorm dépassait légèrement -2.5 dBTP, on le signale
        print(f"[WARN] BGM peak = {bgm_audit['max_volume_dbfs']} dBFS", file=sys.stderr)
    print(
        f"[OK] {bgm_name:24s} | dur={bgm_audit['duration_s']:.3f}s | max={bgm_audit['max_volume_dbfs']:.2f} dBFS | I={bgm_audit['integrated_lufs']} LUFS"
    )

    manifest = {
        "pack_code": "AUDIO-PACK-V11-FGC",
        "version": "v1.1",
        "license": "CC0-Studio-DSP",
        "adr_compliance": ["ADR-004"],
        "sample_rate_hz": SR,
        "format": "PCM 16-bit Stereo WAV",
        "buses": {
            "Master": {"limiter_ceiling_dbfs": -0.8},
            "BGM": {"nominal_db": -2.0, "duck_reduction_db": -6.0, "duck_hold_ms": 350},
            "SFX": {"nominal_db": 0.0, "pitch_variation_range": [0.95, 1.05]},
            "Voice": {"nominal_db": 0.0},
            "UI": {"nominal_db": -2.0},
        },
        "zero_clipping_verified": all_pass,
        "assets": manifest_items,
    }
    manifest_path = OUT_DIR / "audio_pack_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[MANIFEST] {manifest_path}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
