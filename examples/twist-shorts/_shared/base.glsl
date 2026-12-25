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

    vec3 skyFill = __SKY_FILL__;
    vec3 groundBounce = __GROUND_BOUNCE__;
    vec3 sunCol = __SUN_COL__;
    vec3 hemi = mix(groundBounce, skyFill, n.y * 0.5 + 0.5);
    float camFill = max(0.0, dot(n, normalize(V + vec3(0.0, 0.25, 0.0)))) * 0.24;
    float rim = pow(1.0 - ndv, 3.0) * smoothstep(-0.22, 0.68, dot(n, -V + L * 0.7));

    vec3 base = vec3(0.5);
    float rough = 0.7;
    float specAmt = 0.14;
    float reflAmt = 0.0;
    float emissive = 0.0;
    float wrap = 0.0;

    if (k == 81) {
        float grain = sin(p.x * 28.0 + p.z * 26.0 + a * 8.0) * 0.04;
        base = mix(vec3(0.24, 0.15, 0.095), vec3(0.39, 0.25, 0.155), a) + grain;
        rough = 0.86;
        specAmt = 0.07;
    } else if (k == 82) {
        float strata = sin(p.y * 16.0 + p.x * 4.5 + a * 5.0) * 0.032;
        float fleck = sin(p.x * 44.0) * sin(p.z * 42.0) * 0.018;
        float moss = smoothstep(0.52, 0.88, n.y) * smoothstep(0.12, 0.36, p.y);
        base = mix(vec3(0.17, 0.17, 0.165), vec3(0.32, 0.30, 0.28), a) + grit * 0.055 + strata + fleck;
        base = mix(base, vec3(0.12, 0.21, 0.095), moss * 0.56);
        rough = 0.82;
        specAmt = 0.11;
    } else if (k == 83) {
        base = mix(vec3(0.10, 0.17, 0.075), vec3(0.20, 0.24, 0.095), a) + grit * 0.03;
        rough = 0.92;
        specAmt = 0.04;
    } else if (k == 84) {
        vec3 granite = mix(vec3(0.12, 0.145, 0.225), vec3(0.29, 0.29, 0.37), sat(a * 0.8 + 0.2));
        float snowLine = smoothstep(7.8, 13.4, p.y + n.y * 3.8 + (a - 0.5) * 3.2);
        float slope = smoothstep(0.20, 0.56, n.y);
        base = mix(granite, vec3(0.93, 0.87, 0.84), snowLine * slope);
        rough = mix(0.84, 0.50, snowLine * slope);
        specAmt = mix(0.08, 0.26, snowLine * slope);
    } else if (k == 85) {
        base = mix(vec3(0.045, 0.125, 0.075), vec3(0.125, 0.225, 0.115), sat(a * 0.65 + n.y * 0.45)) + grit * 0.028;
        rough = 0.86;
        specAmt = 0.06;
    } else if (k == 86) {
        float furrow = sin(p.x * 38.0 + p.z * 38.0 + p.y * 2.5) * 0.026;
        base = vec3(0.18, 0.12, 0.08) * (0.85 + 0.28 * a) + furrow;
        rough = 0.90;
        specAmt = 0.05;
    } else if (k == 87) {
        base = vec3(0.75, 0.52, 0.39) * (0.94 + 0.08 * grit);
        rough = 0.58;
        specAmt = 0.18;
        wrap = 0.22;
    } else if (k == 88) {
        float weave = 0.022 * sin(p.x * 115.0) * sin(p.y * 115.0);
        base = vec3(0.22, 0.27, 0.16) * (0.88 + 0.20 * a) + weave;
        rough = 0.94;
        specAmt = 0.03;
    } else if (k == 89) {
        float h1 = smoothstep(0.65, 0.85, abs(sin(p.y * 28.0)));
        float v1 = smoothstep(0.65, 0.85, abs(sin((p.x + p.z * 0.6) * 26.0)));
        vec3 darkRed = vec3(0.32, 0.095, 0.075);
        vec3 brightRed = vec3(0.56, 0.18, 0.11);
        vec3 creamCheck = vec3(0.68, 0.44, 0.26);
        base = mix(darkRed, brightRed, 0.5 * (h1 + v1));
        base = mix(base, creamCheck, h1 * v1 * 0.35);
        base *= (0.94 + 0.12 * grit);
        rough = 0.96;
        specAmt = 0.02;
    } else if (k == 90) {
        float twill = 0.015 * sin((p.x + p.y) * 95.0);
        base = vec3(0.40, 0.34, 0.24) * (0.92 + 0.14 * a) + grit * 0.025 + twill;
        rough = 0.80;
        specAmt = 0.10;
    } else if (k == 91) {
        base = vec3(0.14, 0.17, 0.19) * (0.90 + 0.16 * a);
        rough = 0.56;
        specAmt = 0.24;
    } else if (k == 92) {
        base = vec3(0.10, 0.09, 0.085);
        rough = 0.36;
        specAmt = 0.38;
    } else if (k == 93) {
        base = vec3(0.22, 0.145, 0.095) * (0.92 + 0.16 * grit);
        rough = 0.72;
        specAmt = 0.16;
    } else if (k == 97) {
        base = vec3(0.04, 0.04, 0.05);
        rough = 0.05;
        specAmt = 1.8;
    } else if (k == 98) {
        base = vec3(0.84, 0.64, 0.22);
        rough = 0.24;
        specAmt = 1.35;
        reflAmt = 0.42 * fres;
    } else if (k == 100) {
        base = vec3(0.70, 0.74, 0.79);
        rough = 0.22;
        specAmt = 1.40;
        reflAmt = 0.48 * fres;
    } else if (k == 101) {
        base = vec3(0.76, 0.15, 0.11);
        rough = 0.28;
        specAmt = 0.72;
        reflAmt = 0.22 * fres;
    } else if (k == 106) {
        base = vec3(0.13, 0.14, 0.16);
        rough = 0.34;
        specAmt = 0.90;
    } else if (k == 107) {
        base = vec3(1.0, 0.84, 0.34);
        rough = 0.2;
        specAmt = 0.0;
        emissive = 1.45;
    } else if (k == 109) {
        base = vec3(0.14, 0.085, 0.055);
        rough = 0.42;
        specAmt = 0.35;
    } else if (k == 110) {
        base = mix(vec3(0.075, 0.06, 0.05), vec3(0.16, 0.118, 0.09), a) + grit * 0.03;
        rough = 0.94;
        specAmt = 0.04;
    } else if (k == 111) {
        base = vec3(1.0, 0.38, 0.04);
        rough = 0.25;
        specAmt = 0.0;
        emissive = 0.95;
    } else if (k == 116) {
        base = vec3(0.88, 0.14, 0.02);
        rough = 0.3;
        specAmt = 0.0;
        emissive = 0.72;
    } else if (k == 117) {
        base = mix(vec3(0.08, 0.19, 0.07), vec3(0.24, 0.30, 0.11), sat(a * 0.6 + n.y * 0.5));
        rough = 0.88;
        specAmt = 0.05;
    } else if (k == 118) {
        float seam = step(0.95, fract(p.z * 2.4)) * 0.16 + step(0.95, fract(p.x * 2.4)) * 0.08;
        base = vec3(0.84, 0.86, 0.90) * (0.94 + 0.08 * grit) - seam;
        rough = 0.26;
        specAmt = 1.12;
        reflAmt = 0.38 * fres;
    } else if (k == 119) {
        base = vec3(0.96, 0.72, 0.12);
        rough = 0.30;
        specAmt = 0.68;
    } else if (k == 120) {
        base = vec3(0.68, 0.90, 1.0);
        rough = 0.1;
        specAmt = 0.0;
        emissive = 1.95;
    } else if (k == 112) {
        base = vec3(0.32, 0.68, 1.0);
        rough = 0.1;
        specAmt = 0.0;
        emissive = 1.75;
    } else if (k == 113) {
        base = vec3(1.0, 0.72, 0.32);
        rough = 0.2;
        specAmt = 0.2;
        emissive = 1.15;
    } else if (k == 114) {
        base = vec3(0.76, 0.40, 0.14) * (0.92 + 0.14 * a);
        rough = 0.86;
        specAmt = 0.06;
    } else if (k == 115) {
        base = vec3(1.0, 0.56, 0.12);
        rough = 0.1;
        specAmt = 0.0;
        emissive = 1.65;
    }
__EXTRA_CASES__

    float diffTerm = wrap > 0.0 ? max(0.0, (dot(n, L) + wrap) / (1.0 + wrap)) : ndl;
    float shininess = mix(110.0, 10.0, rough * rough);
    vec3 diffuse = base * (hemi * 0.98 + camFill + sunCol * diffTerm * 1.08);
    vec3 spec = sunCol * pow(ndh, shininess) * specAmt;
    vec3 refl = reflAmt > 0.0 ? sky(reflect(-V, n)) * reflAmt : vec3(0.0);
    vec3 rimLight = vec3(1.05, 0.68, 0.38) * rim * (k >= 87 && k <= 97 ? 0.30 : 0.10);
    vec3 extraLight = vec3(0.0);
__EXTRA_LIGHTS__

    col = diffuse + spec + refl + rimLight + extraLight + base * emissive;
}
