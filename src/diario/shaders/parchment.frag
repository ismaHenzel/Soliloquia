#version 440
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
};

float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
               mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
               u.y);
}

float fbm(vec2 p) {
    float v = 0.0;
    float a = 0.5;
    for (int i = 0; i < 5; i++) {
        v += a * noise(p);
        p *= 2.0;
        a *= 0.5;
    }
    return v;
}

void main() {
    vec2 uv = qt_TexCoord0;

    // Wobbly torn side edges.
    float wobble = 0.012 * sin(uv.y * 40.0 + fbm(vec2(uv.y * 6.0, 0.0)) * 8.0);
    if (uv.x < 0.015 + wobble || uv.x > 0.985 + wobble) {
        fragColor = vec4(0.0);
        return;
    }

    vec3 light = vec3(0.788, 0.663, 0.420);  // #c9a96b
    vec3 dark = vec3(0.722, 0.580, 0.353);   // #b8945a

    float grain = fbm(uv * vec2(90.0, 60.0));   // paper fiber
    float stains = fbm(uv * 3.5);               // large-scale aging
    vec3 col = mix(light, dark, stains * 0.9);
    col -= 0.06 * grain;

    float blotch = smoothstep(0.55, 0.75, fbm(uv * 5.0 + 13.7));
    col = mix(col, dark * 0.82, blotch * 0.35);

    float d = distance(uv, vec2(0.5));
    col *= 1.0 - 0.35 * smoothstep(0.25, 0.75, d);

    fragColor = vec4(col, 1.0) * qt_Opacity;
}
