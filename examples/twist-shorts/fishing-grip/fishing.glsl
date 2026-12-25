void deform(inout vec3 p, inout vec3 n) {}

void paint(inout vec3 col, int k, vec3 p, vec3 n, float nl, float a, float grit) {
    if (k < 80) return;

    vec3 V = normalize(eye - p);
    vec3 L = normalize(light);
    vec3 H = normalize(V + L);
    float ndl = max(0.0, dot(n, L));
    float ndv = max(0.0, dot(n, V));
    float ndh = max(0.0, dot(n, H));
    float fres = pow(1.0 - ndv, 4.0);

    // Rich golden-hour hemisphere ambient + soft front bounce + warm directional dawn sun
    vec3 skyFill = vec3(0.42, 0.50, 0.66);
    vec3 groundBounce = vec3(0.22, 0.18, 0.15);
    vec3 sunCol = vec3(1.42, 1.08, 0.74);
    vec3 hemi = mix(groundBounce, skyFill, n.y * 0.5 + 0.5);
    float camFill = max(0.0, dot(n, normalize(V + vec3(0.0, 0.25, 0.0)))) * 0.22;
    float rim = pow(1.0 - ndv, 3.0) * smoothstep(-0.22, 0.68, dot(n, -V + L * 0.7));

    vec3 base = vec3(0.5);
    float rough = 0.7;
    float specAmt = 0.15;
    float reflAmt = 0.0;
    float coat = 0.0;
    float emissive = 0.0;
    float wrap = 0.0;

    if (k == 80) {
        // Stylized realistic alpine lake: smooth Fresnel reflection + ripples + subtle foam
        float rDist = length(p.xz - vec2(0.25, 2.9));
        float wave = noise(p.xz * 0.38 + vec2(tm * 0.12, -tm * 0.08));
        float micro = noise(p.xz * 1.9 - vec2(tm * 0.18, tm * 0.14)) - 0.5;
        vec3 wn = normalize(n + vec3(micro * 0.12, 0.0, (wave - 0.5) * 0.12));
        float wndv = max(0.0, dot(wn, V));
        float wfres = pow(1.0 - wndv, 3.5);
        float depthMix = smoothstep(2.0, 22.0, rDist);
        base = mix(vec3(0.035, 0.175, 0.205), vec3(0.022, 0.088, 0.155), depthMix);
        base += vec3(0.018, 0.045, 0.038) * wave;
        float ring = exp(-pow((rDist - 1.15 - mod(tm * 1.4, 1.6)), 2.0) * 18.0) * 0.24;
        float centerFoam = exp(-rDist * rDist * 0.8) * (0.24 + 0.16 * sin(tm * 14.0));
        float foam = clamp(ring + centerFoam * (1.0 - smoothstep(4.5, 6.2, tm)), 0.0, 0.62);
        base = mix(base, vec3(0.84, 0.90, 0.94), foam);
        rough = mix(0.07, 0.62, foam);
        specAmt = mix(1.30, 0.18, foam);
        reflAmt = mix(0.78, 0.08, foam) * (0.28 + 0.72 * wfres);
        n = wn;
        ndh = max(0.0, dot(n, H));
    } else if (k == 81) {
        // Weathered cedar dock planks with fine wood grain & damp water edge
        float grain = sin(p.x * 34.0 + a * 9.0) * 0.045 + sin(p.z * 7.0) * 0.025 + grit * 0.04;
        float plankTint = hash(floor(vec2(p.x * 0.1 + 3.0, p.z * 2.9)));
        base = mix(vec3(0.26, 0.17, 0.11), vec3(0.41, 0.28, 0.18), plankTint * 0.72 + 0.14) + grain;
        float wet = 1.0 - smoothstep(0.0, 0.34, p.y);
        base *= mix(1.0, 0.54, wet);
        rough = mix(0.74, 0.22, wet);
        specAmt = mix(0.14, 0.55, wet);
    } else if (k == 82) {
        // Weathered mossy pilings & shoreline boulders
        float moss = smoothstep(0.50, 0.88, n.y) * smoothstep(0.18, 0.45, p.y);
        base = mix(vec3(0.17, 0.155, 0.135), vec3(0.28, 0.25, 0.21), a) + grit * 0.04;
        base = mix(base, vec3(0.13, 0.22, 0.10), moss * 0.68);
        float wet = 1.0 - smoothstep(-0.05, 0.30, p.y);
        base *= mix(1.0, 0.48, wet);
        rough = mix(0.78, 0.18, wet);
        specAmt = mix(0.12, 0.62, wet);
    } else if (k == 83) {
        // Shoreline sand/gravel blending into soft grassy bank
        float grass = smoothstep(0.12, 0.92, p.y + (a - 0.5) * 0.35);
        vec3 pebble = mix(vec3(0.31, 0.26, 0.21), vec3(0.21, 0.17, 0.13), grit + 0.5);
        vec3 meadow = mix(vec3(0.14, 0.22, 0.09), vec3(0.26, 0.29, 0.11), a) + grit * 0.03;
        base = mix(pebble, meadow, grass);
        rough = 0.88;
        specAmt = 0.05;
    } else if (k == 84) {
        // Sculpted alpine peaks with crisp sunlit snow-line transitions
        vec3 granite = mix(vec3(0.14, 0.17, 0.24), vec3(0.30, 0.32, 0.39), sat(a * 0.8 + 0.2)) + grit * 0.03;
        float snowLine = smoothstep(8.2, 13.8, p.y + n.y * 3.8 + (a - 0.5) * 3.5);
        float slope = smoothstep(0.22, 0.58, n.y);
        base = mix(granite, vec3(0.92, 0.90, 0.88), snowLine * slope);
        rough = mix(0.84, 0.52, snowLine * slope);
        specAmt = mix(0.08, 0.26, snowLine * slope);
    } else if (k == 85) {
        // Rich evergreen pine needles
        base = mix(vec3(0.055, 0.15, 0.085), vec3(0.14, 0.26, 0.12), sat(a * 0.65 + n.y * 0.45)) + grit * 0.03;
        rough = 0.84;
        specAmt = 0.07;
    } else if (k == 86) {
        // Bark with subtle vertical grain
        base = vec3(0.19, 0.125, 0.085) * (0.85 + 0.28 * a) + vec3(0.025) * sin(p.x * 24.0 + p.z * 24.0);
        rough = 0.9;
        specAmt = 0.05;
    } else if (k == 87) {
        // Realistic angler skin with soft wrap lighting
        base = vec3(0.75, 0.52, 0.39) * (0.94 + 0.08 * grit);
        rough = 0.58;
        specAmt = 0.18;
        wrap = 0.22;
    } else if (k == 88) {
        // Olive utility fishing vest (woven canvas micro-grain)
        float weave = 0.018 * sin(p.x * 90.0) * sin(p.y * 90.0);
        base = vec3(0.23, 0.27, 0.165) * (0.90 + 0.18 * a) + weave;
        rough = 0.85;
        specAmt = 0.08;
    } else if (k == 89) {
        // Classic muted rust/red flannel shirt
        float plaid = 0.065 * sin(p.y * 30.0) + 0.055 * sin(p.x * 28.0 + p.z * 28.0);
        base = vec3(0.45, 0.175, 0.125) + plaid;
        rough = 0.86;
        specAmt = 0.06;
    } else if (k == 90) {
        // Khaki canvas cap
        base = vec3(0.40, 0.34, 0.24) * (0.92 + 0.14 * a) + grit * 0.025;
        rough = 0.80;
        specAmt = 0.10;
    } else if (k == 91) {
        // Slate/charcoal outdoor waders
        base = vec3(0.14, 0.17, 0.19) * (0.90 + 0.16 * a) + grit * 0.02;
        rough = 0.56;
        specAmt = 0.24;
    } else if (k == 92) {
        // Matte rubber fishing boots
        base = vec3(0.10, 0.09, 0.085);
        rough = 0.36;
        specAmt = 0.38;
    } else if (k == 93) {
        // Warm dark brown hair / trimmed beard
        base = vec3(0.22, 0.145, 0.095) * (0.92 + 0.16 * grit);
        rough = 0.72;
        specAmt = 0.16;
    } else if (k == 94) {
        // Wet glistening angler hands
        base = vec3(0.67, 0.44, 0.32) * (0.94 + 0.08 * grit);
        rough = 0.14;
        specAmt = 1.05;
        coat = 0.85;
        reflAmt = 0.30 * fres;
        wrap = 0.20;
    } else if (k == 95) {
        // BIG RAINBOW TROUT: sleek emerald-teal back, silver scales, rose lateral stripe, wet slime clearcoat
        float dorsal = smoothstep(-0.02, 0.48, n.y);
        float stripe = exp(-pow((n.y - 0.04) / 0.17, 2.0));
        float belly = smoothstep(0.06, -0.58, n.y);
        vec3 backCol = vec3(0.035, 0.155, 0.115);
        vec3 midCol = vec3(0.32, 0.40, 0.39);
        vec3 pinkCol = vec3(0.64, 0.21, 0.30);
        vec3 bellyCol = vec3(0.66, 0.70, 0.71);
        float scales = 0.5 + 0.5 * sin(p.x * 62.0 + p.y * 54.0) * sin(p.z * 62.0 - p.y * 54.0);
        base = mix(midCol, backCol, dorsal * 0.94);
        base = mix(base, pinkCol, stripe * 0.54);
        base = mix(base, bellyCol, belly * 0.80);
        base += vec3(0.055, 0.072, 0.068) * scales * (0.35 + 0.65 * fres);
        float spots = smoothstep(0.79, 0.88, hash(floor(p.xz * 26.0 + p.y * 18.0)));
        base = mix(base, vec3(0.02, 0.04, 0.03), spots * smoothstep(0.08, 0.42, n.y) * 0.78);
        rough = 0.10;
        specAmt = 1.18;
        coat = 0.95;
        reflAmt = 0.38 * (0.20 + 0.80 * fres);
    } else if (k == 96) {
        // Fin rays
        float rays = 0.06 * sin(p.x * 55.0 + p.y * 45.0);
        base = mix(vec3(0.24, 0.22, 0.20), vec3(0.54, 0.32, 0.28), sat(a * 0.6 + 0.2)) + rays;
        rough = 0.22;
        specAmt = 0.82;
        coat = 0.65;
    } else if (k == 97) {
        base = vec3(0.04, 0.04, 0.05);
        rough = 0.05;
        specAmt = 1.8;
        reflAmt = 0.5 * fres;
    } else if (k == 98) {
        // Brass buckle / reel knob / fish iris
        base = vec3(0.82, 0.64, 0.24);
        rough = 0.24;
        specAmt = 1.35;
        reflAmt = 0.45 * fres;
    } else if (k == 99) {
        base = vec3(0.11, 0.13, 0.16);
        rough = 0.22;
        specAmt = 1.15;
        reflAmt = 0.25 * fres;
    } else if (k == 100) {
        base = vec3(0.76, 0.80, 0.84);
        rough = 0.18;
        specAmt = 1.45;
        reflAmt = 0.55 * fres;
    } else if (k == 101) {
        base = vec3(0.72, 0.14, 0.11);
        rough = 0.34;
        specAmt = 0.55;
    } else if (k == 102) {
        base = vec3(0.72, 0.67, 0.56) * (0.9 + 0.18 * a);
        rough = 0.72;
        specAmt = 0.14;
    } else if (k == 103) {
        base = vec3(0.24, 0.36, 0.22);
        rough = 0.78;
        specAmt = 0.10;
    } else if (k == 104) {
        base = vec3(0.88, 0.94, 0.99);
        rough = 0.05;
        specAmt = 1.8;
        emissive = 0.38;
        reflAmt = 0.6;
    } else if (k == 105) {
        base = vec3(0.92, 0.96, 1.0);
        rough = 0.1;
        specAmt = 1.2;
        emissive = 0.28;
    } else if (k == 106) {
        base = vec3(0.11, 0.12, 0.14);
        rough = 0.26;
        specAmt = 1.20;
        reflAmt = 0.38 * fres;
    } else if (k == 107) {
        base = vec3(1.0, 0.72, 0.22);
        rough = 0.2;
        specAmt = 0.0;
        emissive = 1.65;
    } else if (k == 108) {
        base = vec3(0.28, 0.14, 0.08) * (0.92 + 0.14 * a);
        rough = 0.62;
        specAmt = 0.20;
    } else if (k == 109) {
        // Dark leather belt
        base = vec3(0.14, 0.085, 0.055);
        rough = 0.42;
        specAmt = 0.35;
    }

    float diffTerm = wrap > 0.0 ? max(0.0, (dot(n, L) + wrap) / (1.0 + wrap)) : ndl;
    float shininess = mix(110.0, 10.0, rough * rough);
    vec3 diffuse = base * (hemi * 0.96 + camFill + sunCol * diffTerm * 1.15);
    vec3 spec = sunCol * pow(ndh, shininess) * specAmt;
    if (coat > 0.0) {
        spec += vec3(1.15, 1.08, 0.96) * pow(ndh, 140.0) * coat * 1.25;
    }
    vec3 refl = reflAmt > 0.0 ? sky(reflect(-V, n)) * reflAmt : vec3(0.0);
    vec3 rimLight = vec3(1.05, 0.78, 0.48) * rim * (k >= 87 && k <= 97 ? 0.32 : 0.11);

    col = diffuse + spec + refl + rimLight + base * emissive;
}
