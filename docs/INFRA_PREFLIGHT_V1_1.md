# Audit Pré-Vol Infrastructure — Cycle `v1.1` (`PHASE_0_PREFLIGHT`)

- **Ticket PAG** : `PAG-V11-INFRA-01`
- **Responsable** : `ops-infra-provisioning` (Pôle 4 — Transverse)
- **Studio** : **Wesnoth Fighters Studio** (`Studio = v2.0.0` à la date de l'audit) | **Workspace** : `D:\dev\wesnoth-fighters`
- **Date de l'audit** : `2026-11-22`
- **Verdict global** : **OPÉRATIONNEL SOUS VIGILANCE** (tous les runtimes cœurs `GPU RTX 2060`, `Godot 4.7.2`, `Blender 5.2.2 LTS`, `Python 3.12.10`, `FFmpeg 8.1.1`, `Git 2.54.0`, `MCP/SQLite` sont présents et vérifiés ; **2 alertes matérielles** et **outils optionnels manquants** documentés ci-dessous).

---

## 1. Santé Matérielle (GPU & Stockage)

### 1.1 GPU — NVIDIA GeForce RTX 2060 (6 Go VRAM)
Mesures relevées via `C:\Windows\system32\nvidia-smi.exe` :

| Métrique | Valeur mesurée | Statut |
| :--- | :--- | :--- |
| Modèle | `NVIDIA GeForce RTX 2060` (`WDDM`) | Conforme |
| Driver / CUDA | `591.59` / `CUDA 13.1` | Conforme |
| VRAM totale | `6144 MiB` | Conforme |
| VRAM libre / utilisée (process) | `5955 MiB` libres / `0 MiB` alloués (~`189 MiB` réservés WDDM) | Conforme |
| État d'alimentation | `P0` (`34 W` – `35.13 W` / `80 W` cap) | Observé |
| Utilisation GPU au repos | `0 %` | Conforme |
| **Température GPU au repos** | **`82 °C`** | **ALERTE THERMIQUE** |

> [!WARNING]
> **Alerte Thermique (`82 °C` à `0 %` d'utilisation)** : La carte atteint `82 °C` sans charge 3D active. Risque élevé de *thermal throttling* lors des compilations de shaders Godot Forward+, du rendu ou du baking Blender.
> **Mesure imposée** : Exécution strictement headless (`blender -b`, `godot_console --headless`) pour tout pipeline automatisé (verrouillée par le hook `PreToolUse` `[HOOK GPU GUARD]`) et surveillance thermique avant toute charge soutenue.

### 1.2 Espace Disque
Relevé via `Get-PSDrive -PSProvider FileSystem` :

| Volume | Utilisé (Go) | Libre (Go) | Total (Go) | Statut |
| :--- | :---: | :---: | :---: | :--- |
| `C:\` | `207,83` | **`10,99`** | `218,82` | **ALERTE CRITIQUE (~95 % plein)** |
| `D:\` (Workspace) | `579,02` | `352,36` | `931,39` | Conforme |
| `E:\` | `596,64` | `334,74` | `931,39` | Conforme |

> [!WARNING]
> **Saturation imminente de `C:\` (`10,99 Go` libres)** : Les caches WinGet/Python/AppData, les *export templates* Godot et les fichiers temporaires résident par défaut sur `C:\`. Éviter tout téléchargement volumineux (modèles IA locaux ou packs d'assets) sur `C:\` et privilégier `D:\` ou `E:\`.

---

## 2. Inventaire Factuel des Runtimes & Outils

| Outil | Statut | Version exacte vérifiée | Chemin exact exécutable | Test de validation |
| :--- | :---: | :--- | :--- | :--- |
| **Godot Engine** | **PRÉSENT** | `4.7.2.stable.official.ed1daf0bf` | `%LOCALAPPDATA%\Microsoft\WinGet\Links\godot_console.exe` <br> `%LOCALAPPDATA%\Microsoft\WinGet\Links\godot.exe` <br> Cible WinGet : `%LOCALAPPDATA%\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\Godot_v4.7.2-stable_win64_console.exe` | `godot_console.exe --headless --version` $\rightarrow$ `4.7.2.stable.official.ed1daf0bf` (code `0`) |
| **Blender** | **PRÉSENT** | `Blender 5.2.2 LTS` (`hash d13f752e3b9c`, Python embarqué `3.13.13`) | `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` *(absent du `PATH`, appeler par chemin complet)* | `blender.exe -b --version` et `-b --python-expr` $\rightarrow$ code `0` |
| **Python** | **PRÉSENT** | `Python 3.12.10` | `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` *(aussi présent dans PATH : `...\WindowsApps\python.exe`, `...\Local\Python\bin\python.exe`)* | `python --version` $\rightarrow$ `Python 3.12.10` |
| **FFmpeg** | **PRÉSENT** | `8.1.1-full_build-www.gyan.dev` | `%LOCALAPPDATA%\Microsoft\WinGet\Links\ffmpeg.exe` | `ffmpeg -version` $\rightarrow$ code `0` |
| **Git** | **PRÉSENT** | `2.54.0.windows.2` | `C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe` | `git --version` $\rightarrow$ code `0` |
| **Node.js / npm** | **PRÉSENT** | `node v26.13.0` / `npm 11.20.0` | `C:\Program Files\nodejs\node.exe` / `C:\Program Files\nodejs\npm.ps1` | `--version` $\rightarrow$ code `0` |
| **MCP & SQLite** | **PRÉSENT** | `wesnoth-studio-v2-mcp` (stdlib JSON-RPC 2.0) | `D:\dev\wesnoth-fighters\studio\mcp\wesnoth_v2_mcp_server.py` <br> Base : `D:\dev\wesnoth-fighters\studio\data\studio_v2.db` (`86 016` octets) | Appels MCP (`studio_get_state`, `pag_update_task`) OK ; `PRAGMA integrity_check` $\rightarrow$ `ok` (9 tables) |

### 2.1 Librairies Python (`Python 3.12.10`)
- **Installées et vérifiées** :
  - 3D / Géométrie / Calcul : `trimesh 5.2.0`, `numpy 2.4.6`, `scipy 1.18.1`
  - Image / Vision / QA Visuelle : `pillow 13.0.0`, `opencv-python 5.0.0.93`, `scikit-image 0.26.0`, `matplotlib 3.11.2`, `rembg 2.0.87`, `mediapipe 1.2.0`, `onnxruntime 1.31.1`
  - Audio : `pydub 0.25.1`, `soundfile 0.13.1`, `edge-tts 7.3.1`
  - Web / Cockpit / Automation / Git : `playwright 1.58.0`, `fastapi 0.128.8`, `pydantic 2.12.5`, `requests 2.32.5`, `GitPython 3.1.46`, `PyYAML 6.0.3`, `sqlite3` (stdlib)
- **Absentes dans l'environnement Python 3.12** :
  - `pytest` : **ABSENT** (la stdlib `unittest` reste utilisable sans installation).
  - `mcp` (package PyPI) : **ABSENT** (non bloquant : `wesnoth_v2_mcp_server.py` n'a aucune dépendance externe).

---

## 3. Éléments Manquants & Gouvernance (`PDG_APPROVAL_REQUIRED`)

Conformément au périmètre `ops-infra-provisioning` (`Studio = v2.0.0`), aucun nouveau logiciel n'a été installé sans arbitrage du PDG :

1. **Templates d'export Godot (`%APPDATA%\Godot\export_templates`)** : **ABSENTS**.
   - *Impact* : Aucun impact pour l'exécution éditeur/headless en `v1.1`, mais **bloquant si un binaire autonome exporté** est exigé.
   - *Statut* : Composant officiel d'un outil déjà approuvé (`Godot 4.7.2`), installable sur demande de la coordination ou du build integrator.
2. **`gdtoolkit` (`gdlint` / `gdformat`)** : **ABSENT**.
   - *Impact* : Linting/formatage automatisé GDScript non disponible hors éditeur Godot.
   - *Statut* : **`PDG_APPROVAL_REQUIRED`** (nouveau package tiers à valider par le PDG avant `pip install`).
3. **`pytest`** : **ABSENT**.
   - *Impact* : Contournable via `python -m unittest` (stdlib), sinon **`PDG_APPROVAL_REQUIRED`** si `pytest` est exigé par la QA.
4. **`gh` (GitHub CLI)** : **ABSENT**.
   - *Impact* : Non bloquant pour `ops-devops-git-release` (`git 2.54.0` présent et suffisant pour push `main`). **`PDG_APPROVAL_REQUIRED`** si usage explicite de `gh` demandé.
5. **Mises à jour mineures disponibles (non bloquantes, `AUTHORIZED_BY_DEFAULT`)** :
   - `Blender` : `5.2.2 LTS` installée (`5.3.0` disponible via `winget` — non appliquée afin de conserver la LTS stable durant `PHASE_0_PREFLIGHT`, sauf ADR contraire du Pôle 1 Veille).
   - `FFmpeg` : `8.1.1` installée (`9.1` disponible via `winget` — `8.1.1` pleinement fonctionnelle).
6. **Outils IA-to-3D / Pipeline 3D additionnels (ex. Hunyuan3D, TRELLIS, glTF-Transform)** :
   - En attente de l'arbitrage souverain du Pôle 1 Veille (`PAG-V11-VEILLE-3D-ADR` / `ADR-002`) puis validation **`PDG_APPROVAL_REQUIRED`** pour tout nouveau logiciel local (en tenant compte du plafond `6 Go VRAM` de la RTX 2060 et des `10,99 Go` restants sur `C:\`).
