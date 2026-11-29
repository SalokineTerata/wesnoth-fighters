shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;

// Wesnoth Fighters v1.1 — Stage & Ground PBR Shader with Z-Depth Value Blocking (ADR-004)
// Compresses contrast, saturation, and micro-specular noise behind the Z=0 combat plane
// so the Weldyn Citadel backdrop never competes with fighter silhouettes.

group_uniforms pbr_textures;
uniform sampler2D albedo_texture : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_texture : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D orm_texture : hint_default_white, filter_linear_mipmap, repeat_enable;

group_uniforms pbr_calibration;
uniform vec4 albedo_tint : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform vec2 uv_scale = vec2(1.0, 1.0);
uniform float roughness_scale : hint_range(0.0, 2.0) = 1.0;
uniform float metallic_scale : hint_range(0.0, 1.0) = 1.0;
uniform float ao_strength : hint_range(0.0, 1.0) = 0.50;
uniform float normal_scale : hint_range(0.0, 2.0) = 1.0;

group_uniforms value_blocking;
uniform float depth_start_z = -2.0;
uniform float depth_end_z = -16.0;
uniform float floor_contrast_compression : hint_range(0.0, 0.5) = 0.12;
uniform float bg_desaturation : hint_range(0.0, 1.0) = 0.68;
uniform float bg_contrast : hint_range(0.1, 1.0) = 0.55;
uniform float bg_value_pivot : hint_range(0.0, 1.0) = 0.24;
uniform vec4 atmospheric_tint : source_color = vec4(0.231, 0.267, 0.329, 1.0); // #3B4454 Weldyn Slate
uniform float atmospheric_blend : hint_range(0.0, 1.0) = 0.45;
uniform float bg_roughness_boost : hint_range(0.0, 1.0) = 0.35;

varying vec3 v_world_pos;

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	UV = UV * uv_scale;
}

void fragment() {
	vec3 tex_albedo = texture(albedo_texture, UV).rgb * albedo_tint.rgb;
	vec3 orm = texture(orm_texture, UV).rgb;

	// Safe monotonic depth factor: 0.0 at combat plane (Z >= depth_start_z), 1.0 in deep background.
	float dist_behind = max(0.0, depth_start_z - v_world_pos.z);
	float depth_span = max(0.001, depth_start_z - depth_end_z);
	float depth_factor = smoothstep(0.0, 1.0, clamp(dist_behind / depth_span, 0.0, 1.0));

	// Compress contrast slightly on the combat floor, and strongly in the distant citadel.
	float contrast = mix(1.0 - floor_contrast_compression, bg_contrast, depth_factor);
	vec3 blocked_albedo = mix(vec3(bg_value_pivot), tex_albedo, contrast);

	// Desaturate background so fighter palettes (Royal Blue, Gold, Crimson, Olive) pop cleanly.
	float luminance = dot(blocked_albedo, vec3(0.2126, 0.7152, 0.0722));
	blocked_albedo = mix(blocked_albedo, vec3(luminance), depth_factor * bg_desaturation);

	// Subtle twilight atmospheric haze toward Weldyn slate.
	blocked_albedo = mix(blocked_albedo, atmospheric_tint.rgb, depth_factor * atmospheric_blend);

	float stage_roughness = mix(orm.g * roughness_scale, 0.94, depth_factor * bg_roughness_boost);
	float stage_metallic = orm.b * metallic_scale * (1.0 - depth_factor * 0.70);

	ALBEDO = blocked_albedo;
	NORMAL_MAP = texture(normal_texture, UV).rgb;
	NORMAL_MAP_DEPTH = normal_scale * (1.0 - depth_factor * 0.65);
	AO = mix(1.0, orm.r, ao_strength);
	AO_LIGHT_AFFECT = 0.55;
	ROUGHNESS = clamp(stage_roughness, 0.05, 1.0);
	METALLIC = clamp(stage_metallic, 0.0, 1.0);
}
