#version 440
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    // Custom uniforms must follow qt_Matrix (offset 0) and qt_Opacity
    // (offset 64): the built-in vertex shader expects them exactly there.
    // Colours arrive premultiplied, which for opaque ones is the identity.
    vec4 paperColor;
    vec4 edgeColor;
    // 1 for a sheet torn down its sides, 0 for one cut straight. A number
    // rather than a bool because that is what a uniform block can hold, and
    // it doubles as the amplitude: the tear scales to nothing on its way out.
    float tornEdges;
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

// Flat woodblock-print paper: even tone, no modelled light. The only
// shading left is enough grain to read as paper rather than as a plain
// rectangle -- depth cues (vignette, gradients) belong to the 3D look
// this deliberately avoids.
void main() {
    vec2 uv = qt_TexCoord0;

    // Wobbly torn side edges, or none: at tornEdges 0 the wobble and the inset
    // both go to zero, which leaves the sheet cut square at uv 0 and 1. The
    // outline below is measured off these two, so it hugs whichever edge the
    // sheet ended up with rather than needing a second branch.
    float wobble = tornEdges * 0.012 * sin(uv.y * 40.0 + fbm(vec2(uv.y * 6.0, 0.0)) * 8.0);
    float leftEdge = tornEdges * 0.015 + wobble;
    float rightEdge = 1.0 - tornEdges * 0.015 + wobble;
    if (uv.x < leftEdge || uv.x > rightEdge) {
        fragColor = vec4(0.0);
        return;
    }

    vec3 paper = paperColor.rgb;
    vec3 ink = edgeColor.rgb;

    float grain = fbm(uv * vec2(90.0, 60.0));   // paper fiber
    float stains = fbm(uv * 3.0);               // large-scale aging
    vec3 col = paper - 0.045 * grain - 0.055 * stains;

    // Printed outline hugging the torn edge, drawn flat like a carved line.
    float edge = min(uv.x - leftEdge, rightEdge - uv.x);
    col = mix(col, ink, (1.0 - smoothstep(0.0, 0.005, edge)) * 0.5);

    fragColor = vec4(col, 1.0) * qt_Opacity;
}
