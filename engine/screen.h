// A giant screen standing in the sand, showing a real app screenshot, lighting the ground around it.
static int SLAB = 0;
static float SW = 16, SHT = 10, SPX = 0, SPZ = 40, SYAW = 0, STILT = 5, SINK = .5f, SRAD = .5f, STH = .5f, SBZ = .28f,
             SGAIN = 1, RVX = 0, RVZ = 30, CZ = 0, CXA = 0;
static char TEXF[256];
static unsigned char *TX;
static int TW, TH_;
static v3 So, Sr, Su, Sf;
#define EX 14
#define EY 9
static v3 EM[EX * EY], EP[EX * EY];
static float EA;
IL float lin(float s) { return s <= .04045f ? s / 12.92f : powf((s + .055f) / 1.055f, 2.4f); }
IL float unaces(float y) {
  y = clampf(y, 0, .985f);
  float a = 2.51f - 2.43f * y, b = .03f - .59f * y, c = -.14f * y;
  return (-b + sqrtf(b * b - 4 * a * c)) / (2 * a);
}
static v3 LUT[256];
static void slab_init(float gain) {
  FILE *f = fopen(TEXF, "rb");
  int hd[2];
  if (!f || fread(hd, 4, 2, f) != 2) {
    fprintf(stderr, "tex?\n");
    exit(1);
  }
  TW = hd[0];
  TH_ = hd[1];
  TX = malloc(3UL * TW * TH_);
  if (fread(TX, 1, 3UL * TW * TH_, f) != 3UL * TW * TH_) exit(1);
  fclose(f);
  for (int i = 0; i < 256; i++) LUT[i].x = unaces(lin(i / 255.f)) / gain;
  SHT = SW * TH_ / TW;
  float y = SYAW * (float)M_PI / 180, k = STILT * (float)M_PI / 180;
  float px = X0 + SPX, pz = SPZ;
  float g = 1e9f;
  for (int i = -4; i <= 4; i++) {
    float q = ht(px + cosf(y) * i * SW / 8, pz - sinf(y) * i * SW / 8);
    if (q < g) g = q;
  }
  Sr = V(cosf(y), 0, -sinf(y));
  v3 n = V(-sinf(y), 0, -cosf(y));
  Sf = norm(add(mul(n, cosf(k)), V(0, sinf(k), 0)));
  Su = cross(Sf, Sr);
  if (Su.y < 0) Su = mul(Su, -1);
  So = add(V(px, g - SINK, pz), mul(Su, SHT / 2 + SBZ));
  EA = SW * SHT / (EX * EY);
  for (int j = 0; j < EY; j++)
    for (int i = 0; i < EX; i++) {
      v3 s = V(0, 0, 0);
      int n2 = 0;
      for (int v = j * TH_ / EY; v < (j + 1) * TH_ / EY; v += 3)
        for (int u = i * TW / EX; u < (i + 1) * TW / EX; u += 3) {
          unsigned char *q = TX + 3 * ((size_t)v * TW + u);
          s = add(s, V(lin(q[0] / 255.f), lin(q[1] / 255.f), lin(q[2] / 255.f)));
          n2++;
        }
      EM[j * EX + i] = mul(s, 1.f / n2);
      EP[j * EX + i] = add(So, add(mul(Sr, ((i + .5f) / EX - .5f) * SW), mul(Su, (.5f - (j + .5f) / EY) * SHT)));
    }
}
IL float slsdf(v3 p) {
  float a = fabsf(p.x) - (SW / 2 + SBZ) + SRAD, b = fabsf(p.y) - (SHT / 2 + SBZ) + SRAD;
  float A = fmaxf(a, 0), B = fmaxf(b, 0);
  float r = sqrtf(A * A + B * B) + fminf(fmaxf(a, b), 0) - SRAD;
  float z = fabsf(p.z) - STH / 2;
  float e = .05f;
  float X = fmaxf(r + e, 0), Z = fmaxf(z + e, 0);
  return sqrtf(X * X + Z * Z) + fminf(fmaxf(r + e, z + e), 0) - e;
}
IL v3 sL(v3 p) {
  v3 q = sub(p, So);
  return V(dot(q, Sr), dot(q, Su), dot(q, Sf));
}
IL v3 sLd(v3 q) { return V(dot(q, Sr), dot(q, Su), dot(q, Sf)); }
static float slab_shadow(v3 p) {
  if (!SLAB) return 1;
  v3 o = sL(p), d = sLd(SUN);
  float R = .5f * sqrtf(SW * SW + SHT * SHT) + 1;
  float tb = -dot(o, d);
  if (tb < -R) return 1;
  float d2 = dot(o, o) - tb * tb;
  if (d2 > R * R) return 1;
  float t = fmaxf(tb - R, .05f), e = tb + R, r = 1;
  for (int i = 0; i < 60 && t < e; i++) {
    float q = slsdf(add(o, mul(d, t)));
    r = fminf(r, .5f + q * 42 / t);
    if (r <= 0) return 0;
    t += clampf(q, .05f, 2.f);
  }
  return sat(r);
}
static v3 slab_light(v3 p, v3 n) {
  v3 c = V(0, 0, 0);
  if (!SLAB) return c;
  v3 q = sub(p, So);
  if (dot(q, q) > 4900 || dot(q, Sf) < -.2f) return c;
  for (int i = 0; i < EX * EY; i++) {
    v3 l = sub(EP[i], p);
    float d2 = dot(l, l) + .4f;
    float id = 1 / sqrtf(d2);
    float cn = dot(n, l) * id, cl = -dot(l, Sf) * id;
    if (cl <= 0) continue;
    cn = fmaxf(cn, 0) * .85f + .15f;
    c = add(c, mul(EM[i], cn * cl / d2));
  }
  return mul(c, EA * SGAIN / (float)M_PI);
}
static float slab_hit(v3 o, v3 d, float tmax, v3 *out) {
  v3 lo = sL(o), ld = sLd(d);
  float R = .5f * sqrtf(SW * SW + SHT * SHT) + 1;
  float tb = -dot(lo, ld);
  float d2 = dot(lo, lo) - tb * tb;
  if (tb < 0 || d2 > R * R) return 1e9f;
  float t = fmaxf(tb - R, .1f), e = fminf(tb + R, tmax);
  int hit = 0;
  for (int i = 0; i < 90 && t < e; i++) {
    float q = slsdf(add(lo, mul(ld, t)));
    if (q < .002f * t * .05f + .0015f) {
      hit = 1;
      break;
    }
    t += q;
  }
  if (!hit) return 1e9f;
  v3 p = add(lo, mul(ld, t));
  const float h = .006f;
  float a = slsdf(add(p, V(h, -h, -h))), b = slsdf(add(p, V(-h, -h, h))), c1 = slsdf(add(p, V(-h, h, -h))),
        d1 = slsdf(add(p, V(h, h, h)));
  v3 nl = norm(V(a - b - c1 + d1, -a - b + c1 + d1, -a + b - c1 + d1));
  v3 n = add(mul(Sr, nl.x), add(mul(Su, nl.y), mul(Sf, nl.z)));
  v3 pw = add(o, mul(d, t));
  float cv = fmaxf(-dot(n, d), 0);
  float fr = .035f + .6f * powf(1 - cv, 5);
  v3 rd = sub(d, mul(n, 2 * dot(d, n)));
  if (rd.y < 0) rd.y *= -.4f;
  v3 sk;
  skygrad(norm(rd), &sk);
  v3 col;
  float ndl = fmaxf(dot(n, SUN), 0), vis = ndl > 0 ? sunvis(pw) : 0;
  v3 am = add(mul(SKYZ, .5f + .5f * n.y), mul(SKYD[(int)(2 + 4 * (nl.x > 0)) % ND], .35f));
  float u = p.x / SW + .5f, v = .5f - p.y / SHT;
  float ca = fabsf(p.x) - SW / 2 + SRAD * .7f, cb = fabsf(p.y) - SHT / 2 + SRAD * .7f;
  int inside = u > 0 && u < 1 && v > 0 && v < 1 && !(ca > 0 && cb > 0 && ca * ca + cb * cb > SRAD * SRAD * .49f);
  if (nl.z > .85f && inside) {
    float x = u * TW - .5f, y = v * TH_ - .5f;
    x = clampf(x, 0, TW - 1.01f);
    y = clampf(y, 0, TH_ - 1.01f);
    int i = (int)x, j = (int)y;
    float fx = x - i, fy = y - j;
    float w[4] = {(1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy};
    const unsigned char *q[4];
    q[0] = TX + 3 * ((size_t)j * TW + i);
    q[1] = q[0] + 3;
    q[2] = q[0] + 3 * TW;
    q[3] = q[2] + 3;
    float s[3] = {0, 0, 0};
    for (int k = 0; k < 4; k++)
      for (int m = 0; m < 3; m++) s[m] += w[k] * LUT[q[k][m]].x;
    col = V(s[0], s[1], s[2]);
    col = add(col, mul(sk, fr * (DAY ? .10f : .35f)));
    if (DAY) col = add(col, V(.012f, .011f, .010f));
  } else {
    v3 al = nl.z > .85f ? V(.018f, .016f, .016f) : V(.30f, .27f, .24f);
    float du = sat(1 - (p.y + SHT / 2 + SBZ) / 2.2f);
    al = mix3(al, mul(ALB, .8f), du * du * .6f);
    col = mulv(al, add(mul(SUNC, ndl * vis), am));
    v3 hv = norm(sub(SUN, d));
    float sp = powf(fmaxf(dot(n, hv), 0), 90) * .9f * vis;
    col = add(col, add(mul(SUNC, sp * .5f), mul(sk, fr)));
  }
  *out = col;
  return t;
}
