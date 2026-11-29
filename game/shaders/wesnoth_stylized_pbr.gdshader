shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

// Wesnoth Fighters v1.1 — Stylized Fantasy PBR Fighter Shader (ADR-001 / ADR-004)
// Supports packed ORM textures (R=AO, G=Roughness, B=Metallic), Fresnel Rim silhouette
// separation, and combat state flashes (Hit, Block/Guard, Hyper-Armor / Super Gold Pulse).

group_uniforms pbr_textures;
uniform sampler2D albedo_texture : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_texture : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D orm_texture : hint_default_white, filter_linear_mipmap, repeat_enable;

group_uniforms pbr_calibration;
uniform vec4 albedo_tint : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform float roughness_scale : hint_range(0.0, 2.0) = 1.0;
uniform float metallic_scale : hint_range(0.0, 1.0) = 1.0;
uniform float ao_strength : hint_range(0.0, 1.0) = 0.50;
uniform float normal_scale : hint_range(0.0, 2.0) = 1.0;

group_uniforms rim_lighting;
uniform vec4 rim_color : source_color = vec4(0.863, 0.933, 1.0, 1.0); // #DCEEFF
uniform float rim_power : hint_range(0.5, 8.0) = 3.8;
uniform float rim_intensity : hint_range(0.0, 2.5) = 0.26;
uniform float rim_upward_bias : hint_range(0.0, 1.0) = 0.25;

group_uniforms combat_feedback;
uniform float hit_flash_intensity : hint_range(0.0, 1.0) = 0.0;
uniform vec4 hit_flash_color : source_color = vec4(1.0, 0.94, 0.82, 1.0);
uniform vec4 guard_tint : source_color = vec4(0.357, 0.643, 1.0, 0.0); // #5BA4FF; alpha drives intensity
uniform float guard_flash_intensity : hint_range(0.0, 1.0) = 0.0;
uniform float armor_gold_pulse : hint_range(0.0, 1.0) = 0.0;
uniform vec4 armor_gold_color : source_color = vec4(1.0, 0.78, 0.24, 1.0);

void fragment() {
	vec4 albedo_sample = texture(albedo_texture, UV);
	vec3 orm = texture(orm_texture, UV).rgb;

	vec3 base_albedo = albedo_sample.rgb * albedo_tint.rgb;
	float ao_factor = mix(1.0, orm.r, ao_strength);
	float calibrated_roughness = clamp(orm.g * roughness_scale, 0.04, 1.0);
	float calibrated_metallic = clamp(orm.b * metallic_scale, 0.0, 1.0);

	// View-space vertex normal keeps Fresnel rim silhouette clean without normal-map speckle.
	// Smoothstep cutoff guarantees rim emission only highlights grazing outer silhouette edges
	// (1.0 - ndotv > 0.35) and never pollutes front-facing flat armor or weapon blades.
	vec3 view_normal = normalize(NORMAL);
	vec3 view_dir = normalize(VIEW);
	float ndotv = clamp(dot(view_normal, view_dir), 0.0, 1.0);
	float rim_mask = smoothstep(0.35, 0.92, 1.0 - ndotv);
	float fresnel = pow(1.0 - ndotv, rim_power) * rim_mask;
	float up_mask = mix(1.0, clamp(view_normal.y * 0.5 + 0.65, 0.25, 1.0), rim_upward_bias);

	vec3 emission_accum = rim_color.rgb * (fresnel * rim_intensity * up_mask);

	// Guard / Block state tint & shield rim sheen (albedo_mix <= 0.14, flat_emission <= 0.08 — 0 lavage visage).
	float guard_weight = clamp(guard_tint.a + guard_flash_intensity, 0.0, 1.0);
	if (guard_weight > 0.001) {
		float guard_albedo_mix = clamp(guard_weight * 0.14, 0.0, 0.14);
		base_albedo = mix(base_albedo, guard_tint.rgb, guard_albedo_mix);
		emission_accum += guard_tint.rgb * guard_weight * (0.07 + 0.85 * fresnel);
	}

	// Hyper-Armor / Super gold pulse hugging silhouette edges.
	if (armor_gold_pulse > 0.001) {
		float pulse_wave = 0.78 + 0.22 * sin(TIME * 14.0);
		float armor_rim = pow(1.0 - ndotv, 2.2);
		base_albedo = mix(base_albedo, armor_gold_color.rgb, armor_gold_pulse * 0.20);
		emission_accum += armor_gold_color.rgb * armor_gold_pulse * pulse_wave * (0.22 + 1.05 * armor_rim);
	}

	// Subtle ambient twilight-sky specular lift on metallic surfaces (metallic > 0.5)
	if (calibrated_metallic > 0.5) {
		float metal_mask = smoothstep(0.5, 0.85, calibrated_metallic);
		float spec_lobe = pow(clamp(dot(view_normal, normalize(vec3(-0.25, 0.65, 0.70))), 0.0, 1.0), mix(18.0, 6.0, calibrated_roughness));
		float sky_hemi = clamp(view_normal.y * 0.5 + 0.5, 0.15, 1.0);
		vec3 ambient_env_spec = mix(vec3(0.18, 0.22, 0.28), vec3(0.62, 0.56, 0.48), sky_hemi) * base_albedo;
		emission_accum += ambient_env_spec * metal_mask * (0.10 + 0.28 * spec_lobe);
	}

	// Crisp hit-confirm flash calibrated in linear space (albedo_mix <= 0.14, flat_emission <= 0.08).
	if (hit_flash_intensity > 0.001) {
		float flash_alpha = clamp(hit_flash_intensity * 0.14, 0.0, 0.14);
		base_albedo = mix(base_albedo, hit_flash_color.rgb, flash_alpha);
		emission_accum += hit_flash_color.rgb * (clamp(hit_flash_intensity * 0.07, 0.0, 0.08) + flash_alpha * 1.15 * fresnel);
	}

	ALBEDO = base_albedo;
	NORMAL_MAP = texture(normal_texture, UV).rgb;
	NORMAL_MAP_DEPTH = normal_scale;
	AO = ao_factor;
	AO_LIGHT_AFFECT = 0.55;
	ROUGHNESS = calibrated_roughness;
	METALLIC = calibrated_metallic;
	EMISSION = emission_accum;
}
