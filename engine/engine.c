// ERG-7: a small renderer for wind-grown dunes, a ringed planet, a rover and blowing sand.
#include "vec.h"
#ifndef NX
#define NX 4096
#define NZ 1024
#define C0 0.25f
#endif
#define LX (NX * C0)
#define LZ (NZ * C0)
#define LM 7
static float *av[LM + 1], *mxh[LM + 1], *sx_[LM + 1], *sz_[LM + 1];
static float HMAX;
static float *Ssun[LM + 1], *Dsun[LM + 1], *PS, *PY, *PW, *SA;
static uint8_t *hor;
static float *stk;
#define ND 8
static int W = 880, H = 440, SPP = 4, DAY = 0, FRAMES = 240;
static float FOV = 58, CAMH = 4.6f, YAW = -1.0f, PITCH = 2.0f, X0 = 420, RDIST = 36, RX = 5.0f, SEC = 12, CX = 0,
             PAZ = 17.5f, PEL = 5.2f, PR = 11.8f, SAZ = 50, SEL = 5, EXPO = 1.0f;
static v3 SUN;
static float wx = -0.894f, wz = -0.447f;
static int ROVER = 1, MAST = 1, SAND = 1;
static float ZOFF = 0;
static int FREE = 0, FLAT = 1;
static float AX = 0, AY = 60, AZ_ = 0, FOGK = 1;
IL int wi(int i, int n) { return i & (n - 1); }
static float samp(const float *a, int n, int m, float u, float v) {
  int i = (int)floorf(u), j = (int)floorf(v);
  float fx = u - i, fz = v - j;
  int i0 = wi(i, n), i1 = wi(i + 1, n), j0 = wi(j, m) * n, j1 = wi(j + 1, m) * n;
  return (a[j0 + i0] * (1 - fx) + a[j0 + i1] * fx) * (1 - fz) + (a[j1 + i0] * (1 - fx) + a[j1 + i1] * fx) * fz;
}
IL float lvs(float *const *P, int l, float x, float z) {
  float cs = C0 * (1 << l), o = .5f - .5f / (1 << l);
  return samp(P[l], NX >> l, NZ >> l, x / cs - o, z / cs - o);
}
IL float ht(float x, float z) { return samp(av[0], NX, NZ, x / C0, z / C0); }
IL float tx512(int k, float x, float z) { return samp(stk + k * 512 * 512, 512, 512, x * 8.f, z * 8.f); }

static v3 fogc[361]; // horizon colour by azimuth
static void skygrad(v3 d, v3 *out) {
  float el = asinf(clampf(d.y, -1, 1));
  if (el < 0) el = 0;
  float hl = sqrtf(d.x * d.x + d.z * d.z) + 1e-6f;
  float sh = sqrtf(SUN.x * SUN.x + SUN.z * SUN.z);
  float ca = (d.x * SUN.x + d.z * SUN.z) / (hl * sh);
  float s = powf(.5f + .5f * ca, 2.4f);
  v3 c;
  if (!DAY) {
    v3 a = mix3(V(.115f, .050f, .062f), V(1.05f, .33f, .100f), s),
       b = mix3(V(.036f, .022f, .047f), V(.235f, .075f, .062f), s),
       e = mix3(V(.0105f, .0095f, .0270f), V(.034f, .0175f, .040f), s), z = V(.0030f, .0036f, .0110f);
    c = z;
    c = mix3(c, e, expf(-el / .30f));
    c = mix3(c, b, expf(-el / .115f));
    c = mix3(c, a, expf(-el / .040f));
    float g = fmaxf(dot(d, SUN), 0);
    c = add(c, mul(V(1.0f, .40f, .14f), .30f * powf(g, 7) + 1.3f * powf(g, 60) + 9 * powf(g, 900)));
  } else {
    v3 a = mix3(V(.74f, .70f, .61f), V(1.12f, .95f, .70f), s), b = mix3(V(.30f, .47f, .61f), V(.66f, .73f, .74f), s),
       z = V(.060f, .175f, .36f);
    c = z;
    c = mix3(c, b, expf(-el / .42f));
    c = mix3(c, a, expf(-el / .085f));
    float g = fmaxf(dot(d, SUN), 0);
    c = add(c, mul(V(1.0f, .92f, .74f), .22f * powf(g, 5) + .8f * powf(g, 40) + 30 * powf(g, 3000)));
  }
  *out = c;
}
// ---- planet
static v3 PC, PA, PL, PT, PB;
static float PD;              // centre direction, axis, light, tangents, distance (radius 1)
static float ringd(float r) { // optical density of the rings
  if (r < 1.26f || r > 2.36f) return 0;
  float d = 0;
  float fine = .62f + .5f * fbm1(r * 46, 4), ultra = .8f + .4f * noise1(r * 260);
  d += .16f * sstep(1.26f, 1.34f, r) * (1 - sstep(1.44f, 1.47f, r));
  d += .92f * sstep(1.47f, 1.50f, r) * (1 - sstep(1.86f, 1.875f, r)) * (.75f + .35f * noise1(r * 17));
  d += .05f * sstep(1.875f, 1.88f, r) * (1 - sstep(1.965f, 1.97f, r));
  d += .62f * sstep(1.965f, 1.985f, r) * (1 - sstep(2.235f, 2.245f, r)) *
       (1 - .85f * (sstep(2.12f, 2.125f, r) * (1 - sstep(2.14f, 2.145f, r))));
  d += .24f * sstep(2.30f, 2.31f, r) * (1 - sstep(2.345f, 2.355f, r));
  return sat(d * fine * ultra);
}
static v3 pal(float t) { // cloud bands
  static const float P[8][3] = {{.86f, .66f, .44f}, {.60f, .33f, .19f}, {.93f, .78f, .58f}, {.44f, .24f, .20f},
                                {.80f, .55f, .34f}, {.98f, .88f, .72f}, {.55f, .31f, .24f}, {.72f, .47f, .30f}};
  t = (t - floorf(t)) * 8;
  int i = (int)t;
  float f = t - i;
  f = f * f * (3 - 2 * f);
  int j = (i + 1) & 7;
  i &= 7;
  return V(mixf(P[i][0], P[j][0], f), mixf(P[i][1], P[j][1], f), mixf(P[i][2], P[j][2], f));
}
static v3 planet_col(v3 n) {
  float x = dot(n, PT), y = dot(n, PA), z = dot(n, PB);
  float w1 = fbm3(x * 2.2f + 3, y * 7, z * 2.2f, 4) - .5f, w2 = fbm3(x * 7 + 9, y * 30, z * 7, 4) - .5f;
  // one long storm
  float lon = atan2f(x, z), dl = lon - (-0.55f), sy = (y + .30f) / .075f, sxx = dl / .26f;
  float sr = sxx * sxx + sy * sy;
  float st = expf(-sr * 1.2f);
  float la = y + .030f * w1 + .016f * w2 + st * .05f * sinf(3 * sqrtf(sr) + 4 * w1);
  float b = fbm1(la * 9.5f + 31.7f, 3) * 2.3f + la * 1.1f;
  v3 c = pal(b);
  float fine = fbm3(x * 4, la * 95, z * 4, 4);
  c = mul(c, .74f + .52f * fine);
  c = mix3(c, V(.97f, .80f, .60f), .55f * st * (1 - .5f * st));
  float pole = sstep(.62f, .95f, fabsf(y));
  return mix3(c, V(.42f, .33f, .36f), .6f * pole);
}
static float star_at(v3 d, float px) { // sum of nearby stars, radius in radians
  float s = 0;
  float az = atan2f(d.x, d.z), el = asinf(d.y);
  float cs = .0125f;
  int ia = (int)floorf(az / cs), ie = (int)floorf(el / cs);
  for (int j = -1; j <= 1; j++)
    for (int i = -1; i <= 1; i++) {
      uint32_t h = hash3(ia + i, ie + j, 3);
      if (h01(h) > .40f) continue;
      float ux = (ia + i + h01(h * 31 + 7)) * cs, uy = (ie + j + h01(h * 57 + 11)) * cs;
      float dx = (az - ux) * cosf(el), dy = el - uy;
      float m = h01(h * 91 + 3);
      float I = .022f + 1.15f * powf(m, 14);
      float r = px * (.62f + .5f * powf(m, 10));
      s += I * expf(-(dx * dx + dy * dy) / (r * r));
    }
  return s;
}
static v3 sky_full(v3 d, float px) {
  v3 c;
  skygrad(d, &c);
  float el = asinf(clampf(d.y, -1, 1));
  float air = expf(-.030f / (fmaxf(d.y, 0) + .035f)); // haze near the horizon
  v3 c_ns = c;
  if (!DAY) {
    float mw = fbm3(d.x * 5 + 2, d.y * 5, d.z * 5, 5);
    float s = star_at(d, px) * sstep(.03f, .30f, el) * (1.1f + 0 * mw);
    c = add(c, mul(V(.95f, .88f, .80f), s));
  }
  v3 pc = V(0, 0, 0);
  float pa = 0;
  // ball
  float b = dot(d, PC) * PD;
  float disc = b * b - (PD * PD - 1);
  float tb = 1e9f;
  v3 n = V(0, 0, 0);
  if (disc > 0 && b > 0) {
    tb = b - sqrtf(disc);
    n = sub(mul(d, tb), mul(PC, PD));
  }
  // rings: plane through the centre, normal PA
  float dn = dot(d, PA), tr = dot(mul(PC, PD), PA) / (fabsf(dn) > 1e-6f ? dn : 1e-6f);
  float rd = 0, rr = 0;
  v3 rp = V(0, 0, 0);
  if (tr > 0) {
    rp = sub(mul(d, tr), mul(PC, PD));
    rr = len(rp);
    rd = ringd(rr);
  }
  v3 rc = V(0, 0, 0);
  if (rd > 0) {
    float pd = dot(rp, PL);
    float per = len(sub(rp, mul(PL, pd)));
    float shd = pd < 0 ? sstep(.985f, 1.03f, per) : 1;
    float l = (DAY ? 1.0f : .40f) * (.50f + .70f * sat(rd)) * shd + .012f;
    rc = mul(mix3(V(.90f, .58f, .36f), V(1.0f, .80f, .58f), noise1(rr * 9)), l);
  }
  if (tb < 1e8f) {
    float nl = dot(n, PL), mu = fmaxf(-dot(n, d), 0);
    v3 a = planet_col(n);
    float lit = sstep(-.10f, .42f, nl) * (.25f + .95f * powf(sat(nl + .05f), .75f));
    // shadow of the rings on the clouds
    float dpl = dot(PL, PA);
    float ts = -dot(n, PA) / (fabsf(dpl) > 1e-5f ? dpl : 1e-5f);
    if (ts > 0) {
      v3 q = add(n, mul(PL, ts));
      lit *= 1 - .82f * ringd(len(q));
    }
    float limb = .42f + .58f * powf(mu, .55f);
    pc = mul(a, lit * limb * (DAY ? 1.0f : .66f));
    pc = add(pc, mul(a, DAY ? .0f : .010f)); // faint night side
    float rim = powf(1 - mu, 3.2f);
    pc = add(pc, mul(V(1.0f, .62f, .36f), rim * .55f * sstep(-.25f, .45f, nl)));
    float edge = sqrtf(fmaxf(disc, 0));
    pa = sat(edge / (1.6f * px * PD * sqrtf(fmaxf(edge, .0005f)) + 1e-6f));
    pa = pa > 1 ? 1 : pa;
    pa = 1;
  } else { // thin glow just outside the ball
    float cd = sqrtf(fmaxf(PD * PD - b * b, 0));
    float g = expf(-(cd - 1) * 46);
    v3 cl = sub(mul(d, b), mul(PC, PD));
    float nl = dot(norm(cl), PL);
    if (b > 0) c = add(c, mul(V(1.0f, .55f, .30f), .20f * g * sstep(-.2f, .6f, nl) * air));
  }
  int front = rd > 0 && (tb > 1e8f || tr < tb);
  v3 obj = c;
  float cover = 0;
  if (tb < 1e8f) {
    obj = pc;
    cover = 1;
    c = c_ns;
  }
  if (rd > 0 && (front)) {
    float al = rd * .94f;
    v3 under = cover > 0 ? obj : c;
    obj = add(mul(under, 1 - al), mul(rc, al));
    if (cover == 0) { // ring seen against the sky: keep the haze in front of it
      float vis = (DAY ? .42f : 1.0f) * air;
      return add(mul(c, 1 - al * vis), mul(add(mul(rc, .92f), mul(c, DAY ? .6f : .25f)), al * vis));
    }
  }
  if (cover > 0) {
    float vis = (DAY ? .60f : .985f) * air;
    float night = DAY ? 0 : .16f;
    return add(mul(c_ns, (1 - vis) + night * vis * .9f), mul(obj, vis));
  }
  return c;
}
static float *plate;
static int PLW, PLH;
static v3 F0, R0, U0;
static float PTX, PTY;
IL v3 plate_at(v3 d) {
  float k = 1.f / dot(d, F0);
  float u = (dot(d, R0) * k / PTX * .5f + .5f) * PLW - .5f, v = (.5f - dot(d, U0) * k / PTY * .5f) * PLH - .5f;
  u = clampf(u, 0, PLW - 1.01f);
  v = clampf(v, 0, PLH - 1.01f);
  int i = (int)u, j = (int)v;
  float fx = u - i, fy = v - j;
  const float *a = plate + 3 * (j * (size_t)PLW + i), *b = a + 3 * PLW;
  v3 r;
  r.x = (a[0] * (1 - fx) + a[3] * fx) * (1 - fy) + (b[0] * (1 - fx) + b[3] * fx) * fy;
  r.y = (a[1] * (1 - fx) + a[4] * fx) * (1 - fy) + (b[1] * (1 - fx) + b[4] * fx) * fy;
  r.z = (a[2] * (1 - fx) + a[5] * fx) * (1 - fy) + (b[2] * (1 - fx) + b[5] * fx) * fy;
  return r;
}
// ---- terrain set-up
static float *route; // smoothed route height per z cell
static void load(const char *p) {
  float *h = malloc(4UL * NX * NZ);
  FILE *f = fopen(p, "rb");
  if (!f || fread(h, 4, (size_t)NX * NZ, f) != (size_t)NX * NZ) {
    fprintf(stderr, "terrain?\n");
    exit(1);
  }
  fclose(f);
  // keep the dunes low along the route
  float base[NZ], b2[NZ];
  for (int z = 0; z < NZ; z++) {
    double s = 0;
    int n = 0;
    for (int x = -120; x <= 120; x++) {
      s += h[(size_t)z * NX + wi((int)(X0 / C0) + x, NX)];
      n++;
    }
    base[z] = s / n;
  }
  for (int k = 0; k < 3; k++) {
    for (int z = 0; z < NZ; z++) {
      double s = 0;
      for (int j = -64; j <= 64; j++) s += base[wi(z + j, NZ)];
      b2[z] = s / 129;
    }
    memcpy(base, b2, sizeof base);
  }
#pragma omp parallel for
  for (int z = 0; z < NZ; z++)
    for (int x = 0; x < NX; x++) {
      float dx = fabsf(x * C0 - X0);
      if (dx > LX / 2) dx = LX - dx;
      float m = !FLAT ? 1 : .30f + 1.0f * sstep(6, 46, dx);
      size_t i = (size_t)z * NX + x;
      h[i] = base[z] + (h[i] - base[z]) * m;
    }
  av[0] = h;
  route = malloc(4 * NZ);
  for (int z = 0; z < NZ; z++) {
    double s = 0;
    for (int x = -20; x <= 20; x++) s += h[(size_t)z * NX + wi((int)(X0 / C0) + x, NX)];
    base[z] = s / 41;
  }
  for (int k = 0; k < 3; k++) {
    for (int z = 0; z < NZ; z++) {
      double s = 0;
      for (int j = -44; j <= 44; j++) s += base[wi(z + j, NZ)];
      b2[z] = s / 89;
    }
    memcpy(base, b2, sizeof base);
  }
  memcpy(route, base, 4 * NZ);
  mxh[0] = malloc(4UL * NX * NZ);
  sx_[0] = malloc(4UL * NX * NZ);
  sz_[0] = malloc(4UL * NX * NZ);
  HMAX = 0;
  for (int z = 0; z < NZ; z++)
    for (int x = 0; x < NX; x++) {
      size_t i = (size_t)z * NX + x;
      int x1 = wi(x + 1, NX), z1 = wi(z + 1, NZ), xm = wi(x - 1, NX), zm = wi(z - 1, NZ);
      float a = h[i], b = h[(size_t)z * NX + x1], c = h[(size_t)z1 * NX + x], d = h[(size_t)z1 * NX + x1];
      float m = fmaxf(fmaxf(a, b), fmaxf(c, d));
      mxh[0][i] = m;
      if (m > HMAX) HMAX = m;
      sx_[0][i] = (b - h[(size_t)z * NX + xm]) / (2 * C0);
      sz_[0][i] = (c - h[(size_t)zm * NX + x]) / (2 * C0);
    }
  for (int l = 1; l <= LM; l++) {
    int n = NX >> l, m = NZ >> l;
    av[l] = malloc(4UL * n * m);
    mxh[l] = malloc(4UL * n * m);
    sx_[l] = malloc(4UL * n * m);
    sz_[l] = malloc(4UL * n * m);
    for (int z = 0; z < m; z++)
      for (int x = 0; x < n; x++) {
        size_t a = (size_t)(2 * z) * (2 * n) + 2 * x, b = a + 1, c = a + 2 * n, d = c + 1, i = (size_t)z * n + x;
#define A4(P) (.25f * (P[l - 1][a] + P[l - 1][b] + P[l - 1][c] + P[l - 1][d]))
        av[l][i] = A4(av);
        sx_[l][i] = A4(sx_);
        sz_[l][i] = A4(sz_);
        mxh[l][i] = fmaxf(fmaxf(mxh[l - 1][a], mxh[l - 1][b]), fmaxf(mxh[l - 1][c], mxh[l - 1][d]));
      }
  }
}
IL float sunw(float dd) { return .015f + dd * (DAY ? .0060f : .0105f); }
static void light_maps(void) {
  Ssun[0] = malloc(4UL * NX * NZ);
  Dsun[0] = malloc(4UL * NX * NZ);
  hor = malloc((size_t)NX * NZ * ND);
  float sh = sqrtf(SUN.x * SUN.x + SUN.z * SUN.z), ax = SUN.x / sh, az = SUN.z / sh, te = SUN.y / sh;
#pragma omp parallel for schedule(dynamic, 8)
  for (int z = 0; z < NZ; z++)
    for (int x = 0; x < NX; x++) {
      size_t i = (size_t)z * NX + x;
      float px = x * C0, pz = z * C0;
      float best = -1e9f, bd = 1;
      float smax = (HMAX - av[0][i]) / te + 1;
      for (float s = .30f; s < smax; s *= 1.045f, s += .12f) {
        float q = ht(px + ax * s, pz + az * s) - s * te;
        if (q > best) {
          best = q;
          bd = s;
        }
      }
      Ssun[0][i] = best - av[0][i];
      Dsun[0][i] = bd;
      for (int k = 0; k < ND; k++) {
        float a = (k + .5f) * 2 * (float)M_PI / ND, ux = sinf(a), uz = cosf(a), mt = 0;
        for (float s = .6f; s < 70; s *= 1.42f) {
          float q = (ht(px + ux * s, pz + uz * s) - av[0][i]) / s;
          if (q > mt) mt = q;
        }
        hor[i * ND + k] = (uint8_t)(255 * sat(mt / 1.2f));
      }
    }
  for (int l = 1; l <= LM; l++) {
    int n = NX >> l, m = NZ >> l;
    Ssun[l] = malloc(4UL * n * m);
    Dsun[l] = malloc(4UL * n * m);
    for (int z = 0; z < m; z++)
      for (int x = 0; x < n; x++) {
        size_t a = (size_t)(2 * z) * (2 * n) + 2 * x, b = a + 1, c = a + 2 * n, d = c + 1, i = (size_t)z * n + x;
        Ssun[l][i] = A4(Ssun);
        Dsun[l][i] = A4(Dsun);
      }
  }
  {
    int n = NX / 4, m = NZ / 4;
    SA = malloc(8UL * n * m);
    for (int i = 0; i < n * m; i++) {
      SA[2 * i] = Ssun[2][i] + av[2][i];
      SA[2 * i + 1] = sunw(Dsun[2][i]) + .05f;
    }
  }
  // plumes: sand blown off the crests, drifting downwind
  int n = NX / 2, m = NZ / 2;
  PS = calloc((size_t)n * m, 4);
  PY = calloc((size_t)n * m, 4);
  PW = calloc((size_t)n * m, 4);
  float *cr = calloc((size_t)n * m, 4);
#pragma omp parallel for
  for (int z = 0; z < m; z++)
    for (int x = 0; x < n; x++) {
      float px = x * 2 * C0, pz = z * 2 * C0;
      float up = ht(px - wx * 2.0f, pz - wz * 2.0f), dn = ht(px + wx * 2.0f, pz + wz * 2.0f), c = ht(px, pz);
      float drop = (c - dn) / 2.0f, rise = (c - up) / 2.0f;
      cr[(size_t)z * n + x] = sstep(.34f, .60f, drop) * sstep(-.12f, .04f, rise);
    }
#pragma omp parallel for
  for (int z = 0; z < m; z++)
    for (int x = 0; x < n; x++) {
      float px = x * 2 * C0, pz = z * 2 * C0, b = 0, by = 0, bs = 0;
      for (int k = 0; k < 56; k++) {
        float s = k * .5f;
        float qx = px - wx * s, qz = pz - wz * s;
        float c = samp(cr, n, m, qx / (2 * C0), qz / (2 * C0)) * expf(-s / 10.f);
        if (c > b) {
          b = c;
          by = ht(qx, qz);
          bs = s;
        }
      }
      size_t i = (size_t)z * n + x;
      PS[i] = b;
      PY[i] = by + .10f - .045f * bs;
      PW[i] = .16f + .055f * bs;
    }
  free(cr);
}
static float trace(v3 o, v3 d, float tmax, float pix, int *lv) {
  float t = 0;
  *lv = 0;
  if (o.y > HMAX) {
    if (d.y >= 0) return 1e9f;
    t = (HMAX - o.y) / d.y;
  }
  int l = 3;
  float ix = fabsf(d.x) > 1e-7f ? 1 / d.x : 1e12f, iz = fabsf(d.z) > 1e-7f ? 1 / d.z : 1e12f;
  for (int it = 0; it < 700 && t < tmax; it++) {
    float cs = C0 * (1 << l), px = o.x + d.x * t, pz = o.z + d.z * t, py = o.y + d.y * t;
    if (d.y > 0 && py > HMAX) return 1e9f;
    int i = (int)floorf(px / cs), j = (int)floorf(pz / cs);
    float tx = ((d.x > 0 ? i + 1 : i) * cs - o.x) * ix, tz = ((d.z > 0 ? j + 1 : j) * cs - o.z) * iz;
    float te = fminf(tx > t ? tx : 1e9f, tz > t ? tz : 1e9f) + cs * 2e-3f + t * 1e-6f;
    float ye = o.y + d.y * te;
    float m = mxh[l][(size_t)wi(j, NZ >> l) * (NX >> l) + wi(i, NX >> l)];
    if (fminf(py, ye) > m) {
      t = te;
      if (l < LM) l++;
      continue;
    }
    float fp = pix * t * .7f / C0;
    int lod = fp > 1 ? (int)log2f(fp) : 0;
    if (lod > 4) lod = 4;
    if (l > lod) {
      l--;
      continue;
    }
    float a = py - lvs(av, l, px, pz), b = ye - lvs(av, l, o.x + d.x * te, o.z + d.z * te);
    if (a <= 0) {
      *lv = l;
      return t;
    }
    if (b <= 0) {
      float ta = t, tb = te, tm = t;
      for (int k = 0; k < 5; k++) {
        tm = ta + (tb - ta) * sat(a / (a - b));
        float q = o.y + d.y * tm - lvs(av, l, o.x + d.x * tm, o.z + d.z * tm);
        if (q > 0) {
          ta = tm;
          a = q;
        } else {
          tb = tm;
          b = q;
        }
      }
      *lv = l;
      return tm;
    }
    t = te;
  }
  return 1e9f;
}
IL void samp2(const float *a, int n, int m, float u, float v, float *r0, float *r1) {
  int i = (int)floorf(u), j = (int)floorf(v);
  float fx = u - i, fz = v - j;
  size_t j0 = (size_t)wi(j, m) * n, j1 = (size_t)wi(j + 1, m) * n;
  int i0 = wi(i, n), i1 = wi(i + 1, n);
  const float *p = a + 2 * (j0 + i0), *q = a + 2 * (j0 + i1), *s = a + 2 * (j1 + i0), *t = a + 2 * (j1 + i1);
  float A = (1 - fx) * (1 - fz), B = fx * (1 - fz), C = (1 - fx) * fz, D = fx * fz;
  *r0 = p[0] * A + q[0] * B + s[0] * C + t[0] * D;
  *r1 = p[1] * A + q[1] * B + s[1] * C + t[1] * D;
}
IL float sunvis(v3 p) {
  float s, w;
  samp2(SA, NX / 4, NZ / 4, p.x / (4 * C0) - .375f, p.z / (4 * C0) - .375f, &s, &w);
  return sstep(-w, w, p.y - s + .01f);
}
IL float sungnd(v3 p, int lv) {
  float s = lvs(Ssun, lv, p.x, p.z), w = sunw(lvs(Dsun, lv, p.x, p.z)) + .05f * lv;
  return sstep(-w, w, -s + .01f);
}
static v3 SKYD[ND], SKYZ, SUNC, ALB;
static float SN[ND], CS[ND];
static float FOGB;
#include "screen.h"
#include "rover.h"
IL v3 foglook(v3 d) {
  float az = atan2f(d.x, d.z) * 57.29578f + 180;
  int i = (int)clampf(az, 0, 359);
  return mix3(fogc[i], fogc[i + 1], az - i);
}
IL float p2(float x) { return x * x; }
static v3 ground(v3 p, v3 d, float t, int lv, float tm, float pix, const Rov *rv) {
  float gx = lvs(sx_, lv, p.x, p.z), gz = lvs(sz_, lv, p.x, p.z);
  float sl = sqrtf(gx * gx + gz * gz);
  v3 n = norm(V(-gx, 1, -gz));
  float nv = fmaxf(-dot(n, d), .02f);
  float foot = t * pix / sqrtf(nv);
  float soft = tx512(2, p.x, p.z), soft2 = tx512(2, p.x * .25f, p.z * .25f);
  v3 alb = mul(ALB, .90f + .12f * soft + .10f * soft2);
  float slip = sstep(.40f, .54f, sl);
  // wind ripples, wavelength about 0.45 m
  float ra = (1 - slip) * (1 - sstep(.06f, .22f, foot));
  double ph = 2 * M_PI * (p.x * (2776.0 / 1024) + p.z * (346.0 / 256));
  ph += 13.0 * soft + 9.0 * soft2;
  float cph = 0;
  if (ra > .01f) {
    cph = cosf((float)fmod(ph, 2 * M_PI));
    float sp = sinf((float)fmod(ph, 2 * M_PI));
    float amp = (.07f + .13f * soft2 * soft) * ra;
    float dh = amp * (cph + .35f * sp * sp - .17f);
    gx += -dh * wx;
    gz += -dh * wz;
    alb = mul(alb, 1 + .10f * ra * sp);
  }
  // sand grain and slip-face streaks
  float gr = (1 - sstep(.02f, .10f, foot)) * (tx512(3, p.x * 3, p.z * 3) - .5f);
  gx += .10f * gr;
  gz += .08f * gr;
  float av_ = (1 - sstep(.10f, .5f, foot)) * slip * (tx512(1, p.z * 1.1f + p.y, p.x * .4f) - .5f);
  alb = mul(alb, 1 + .16f * av_);
  gx += .10f * av_;
  float occ = 1;
  if (ROVER) occ = tracks(p, rv, foot, &gx, &gz, &alb);
  n = norm(V(-gx, 1, -gz));
  float nl = dot(n, SUN);
  float vis = sungnd(p, lv);
  if (ROVER && vis > 0) vis *= rover_shadow(p, rv);
  if (SLAB && vis > 0) vis *= slab_shadow(p);
  v3 c = V(0, 0, 0);
  if (nl > 0 && vis > 0) { // rough diffuse plus a soft forward sheen
    float s2 = .42f, A = 1 - .5f * s2 / (s2 + .33f), B = .45f * s2 / (s2 + .09f);
    v3 v = mul(d, -1);
    float cv = dot(n, v);
    v3 pv = sub(v, mul(n, cv)), pl = sub(SUN, mul(n, nl));
    float cd = dot(pv, pl) / (len(pv) * len(pl) + 1e-5f);
    float sa = sqrtf(fmaxf(1 - nl * nl, 0)), sb = sqrtf(fmaxf(1 - cv * cv, 0));
    float al = fminf(sa, sb) / fmaxf(fmaxf(nl, cv), .18f) * fmaxf(sa, sb);
    float df = nl * (A + B * fmaxf(cd, 0) * al);
    v3 h = norm(add(v, SUN));
    float nh = fmaxf(dot(n, h), 0);
    float fr = p2(p2(1 - fmaxf(dot(v, h), 0)));
    float n14 = p2(nh) * p2(p2(nh)) * p2(p2(p2(nh)));
    float sp =
        (n14 * .10f + p2(p2(n14)) * .10f * (1 - sstep(.05f, .4f, foot))) * (.25f + 1.6f * fr) * sstep(0, .12f, nl);
    c = add(c, mulv(SUNC, mul(add(mul(alb, df), mul(V(1, .86f, .70f), sp)), vis)));
  }
  // sky light, blocked by the dunes around
  size_t hi = ((size_t)wi((int)floorf(p.z / C0 + .5f), NZ) * NX + wi((int)floorf(p.x / C0 + .5f), NX)) * ND;
  v3 am = V(0, 0, 0);
  float open = 0;
  for (int k = 0; k < ND; k++) {
    float tn = hor[hi + k] / 255.f * 1.2f;
    float sh2 = tn * tn / (1 + tn * tn);
    float vz = 1 - sh2;
    open += vz / ND;
    float q = .40f * n.y + .916f * (SN[k] * n.x + CS[k] * n.z);
    q = q > 0 ? q : 0;
    am = add(am, mul(SKYD[k], q * (1 - sstep(.12f, .62f, tn)) / ND));
  }
  am = add(am, mul(SKYZ, (.35f + .65f * n.y) * open));
  am = add(am, mul(mulv(SUNC, ALB), (DAY ? .045f : .022f) * (1 - .6f * n.y) * open));
  c = add(c, mulv(alb, mul(am, occ)));
  c = add(c, mulv(alb, rover_lights(p, n, rv, tm)));
  if (SLAB) c = add(c, mulv(alb, slab_light(p, n)));
  // glancing sheen of the sky
  float fr = p2(p2(1 - nv)) * (1 - nv) * .22f * open;
  v3 rd = sub(d, mul(n, 2 * dot(d, n)));
  v3 sk = foglook(rd);
  c = add(c, mul(sk, fr * (DAY ? .35f : .62f)));
  // sand snakes racing over the ground
  if (SAND) {
    float ox = 128 * tm, oz = 64 * tm;
    float a = tx512(0, p.x + ox, p.z + oz), b = tx512(1, p.x + ox, p.z + oz);
    float s = sstep(.72f, .99f, a * .62f + b * .38f) * (1 - .7f * slip) * (1 - sstep(.10f, .42f, foot));
    v3 dc = add(mul(SUNC, (DAY ? .20f : .105f) * vis), mul(SKYZ, .45f));
    c = mix3(c, mulv(dc, V(1, .84f, .66f)), (DAY ? .30f : .34f) * s);
  }
  return c;
}
static v3 fog(v3 c, v3 d, float t, float y) {
  float hf = expf(-fmaxf(y - 8, 0) / 60.f);
  float tau = FOGB * t * hf;
  tau += FOGB * .9f * fmaxf(t - 500, 0);
  float a = 1 - expf(-tau);
  return mix3(c, foglook(d), a);
}
static v3 airdust(v3 o, v3 d, float te, float jit, float tm, float pix, float *Tr,
                  const Rov *rv) { // sunlit dust between the camera and the ground
  v3 L = V(0, 0, 0);
  float T = 1;
  float t1 = fminf(te, 420);
  const int N = 17;
  float a = 3, k = powf(t1 / a, 1.f / N);
  if (t1 <= a) {
    *Tr = 1;
    return L;
  }
  float cs = dot(d, SUN);
  float g = .62f;
  float phs = .35f + (1 - g * g) / powf(1 + g * g - 2 * g * cs, 1.5f) * .28f;
  float ox = 128 * tm, oz = 64 * tm;
  float t = a * powf(k, jit - 1);
  float prev = a;
  (void)pix;
  for (int i = 0; i < N; i++) {
    t *= k;
    if (t < a) continue;
    float ds = t - prev;
    prev = t;
    if (t > te) break;
    v3 p = add(o, mul(d, t));
    if (p.y > HMAX + 3) continue;
    float u = p.x / (2 * C0), v = p.z / (2 * C0);
    float s = samp(PS, NX / 2, NZ / 2, u, v);
    float den = 0;
    float gy = lvs(av, 3, p.x, p.z), al = p.y - gy;
    den += (DAY ? .00035f : .00085f) * expf(-fmaxf(al, 0) / 3.2f);
    if (s > .02f && t < 150) {
      float yc = samp(PY, NX / 2, NZ / 2, u, v), w = samp(PW, NX / 2, NZ / 2, u, v);
      float q = (p.y - yc) / w;
      float e = expf(-q * q);
      if (e > .01f) {
        float n = tx512(0, p.x + ox, p.z + oz) * .6f + tx512(1, p.x + ox, p.z + oz) * .4f;
        den += .30f * s * e * sstep(.30f, .95f, n) * (1 - sstep(55, 140, t));
      }
    }
    if (den < 1e-6f) continue;
    float vis = sunvis(p);
    float od = den * ds;
    float ab = 1 - expf(-od);
    v3 s1 = add(mul(SUNC, phs * vis * (DAY ? .10f : .062f)), mul(add(SKYZ, mul(SKYD[1], .4f)), .5f));
    s1 = mulv(s1, V(1, .82f, .62f));
    L = add(L, mul(s1, T * ab));
    T *= 1 - ab * .85f;
    if (T < .03f) break;
  }
  *Tr = T;
  return L;
}
IL int bad(float x) {
  uint32_t u;
  memcpy(&u, &x, 4);
  return (u & 0x7f800000u) == 0x7f800000u;
}
static inline float aces(float x) {
  x = fmaxf(x, 0);
  return sat((x * (2.51f * x + .03f)) / (x * (2.43f * x + .59f) + .14f));
}
static inline float srgb(float x) { return x <= .0031308f ? 12.92f * x : 1.055f * powf(x, 1 / 2.4f) - .055f; }
int main(int argc, char **argv) {
  const char *ter = "b.f32", *out = "out.rgb48", *probe = "";
  int f0 = 0, f1 = 1;
  float shut = .5f;
  for (int i = 1; i < argc; i++) {
    char *e = strchr(argv[i], '=');
    if (!e) continue;
    *e = 0;
    char *k = argv[i], *v = e + 1;
#define K(n, x, c)                                                                                                   \
  if (!strcmp(k, n)) x = c(v);
    K("w", W, atoi)
    K("h", H, atoi) K("spp", SPP, atoi) K("day", DAY, atoi) K("frames", FRAMES, atoi) K("f0", f0, atoi)
        K("f1", f1, atoi) K("fov", FOV, atof) K("camh", CAMH, atof) K("yaw", YAW, atof) K("pitch", PITCH, atof)
            K("x0", X0, atof) K("rdist", RDIST, atof) K("rx", RX, atof) K("sec", SEC, atof) K("cx", CX, atof)
                K("paz", PAZ, atof) K("pel", PEL, atof) K("pr", PR, atof) K("saz", SAZ, atof) K("sel", SEL, atof)
                    K("expo", EXPO, atof) K("rover", ROVER, atoi) K("mast", MAST, atoi) K("sand", SAND, atoi)
                        K("shut", shut, atof) K("zoff", ZOFF, atof) K("free", FREE, atoi) K("flat", FLAT, atoi)
                            K("ax", AX, atof) K("ay", AY, atof) K("az", AZ_, atof) K("fogk", FOGK, atof)
                                K("slab", SLAB, atoi) K("kit", KIT, atoi) K("sw", SW, atof) K("spx", SPX, atof)
                                    K("spz", SPZ, atof) K("syaw", SYAW, atof) K("stilt", STILT, atof)
                                        K("sink", SINK, atof) K("srad", SRAD, atof) K("sth", STH, atof)
                                            K("sbz", SBZ, atof) K("sgain", SGAIN, atof) K("rvx", RVX, atof)
                                                K("rvz", RVZ, atof) K("cz", CZ, atof)
                                                    K("cam", CXA, atof) if (!strcmp(k, "tex")) strncpy(TEXF, v, 255);
    K("ter", ter, ) K("out", out, ) K("probe", probe, )
  }
  float D = (float)M_PI / 180;
  SUN = V(sinf(SAZ * D) * cosf(SEL * D), sinf(SEL * D), cosf(SAZ * D) * cosf(SEL * D));
  if (!DAY) {
    SUNC = V(7.2f, 2.70f, .96f);
    ALB = V(.56f, .365f, .245f);
    FOGB = .00095f;
  } else {
    SUNC = V(5.0f, 4.05f, 2.80f);
    ALB = V(.63f, .425f, .245f);
    FOGB = .00070f;
  }
  FOGB *= FOGK;
  // planet frame
  PC = V(sinf(PAZ * D) * cosf(PEL * D), sinf(PEL * D), cosf(PAZ * D) * cosf(PEL * D));
  PD = 1 / sinf(PR * D);
  {
    v3 r = norm(cross(V(0, 1, 0), PC)), u = cross(PC, r);
    float roll = -17 * D, tip = -8.6f * D;
    v3 ax = add(mul(u, cosf(roll)), mul(r, sinf(roll)));
    PA = norm(add(mul(ax, cosf(tip)), mul(PC, -sinf(tip))));
    PT = norm(cross(PA, PC));
    PB = cross(PT, PA);
    PL = norm(add(add(mul(r, .90f), mul(u, .22f)), mul(PC, DAY ? -.62f : -.20f)));
  }
  for (int i = 0; i <= 360; i++) {
    float a = (i - 180) * D;
    v3 c;
    skygrad(norm(V(sinf(a), .030f, cosf(a))), &c);
    fogc[i] = mul(c, DAY ? .92f : .86f);
  }
  {
    stk = malloc(4UL * 4 * 512 * 512);
    FILE *f = fopen("streaks.f32", "rb");
    if (!f || fread(stk, 4, 4 * 512 * 512, f) != 4 * 512 * 512) {
      fprintf(stderr, "streaks?\n");
      return 1;
    }
    fclose(f);
  }
  load(ter);
  light_maps();
  if (SLAB) slab_init(EXPO * (DAY ? .745f : 1.0f));
  for (int k = 0; k < ND; k++) {
    float a = (k + .5f) * 2 * (float)M_PI / ND;
    SN[k] = sinf(a);
    CS[k] = cosf(a);
    v3 c0, c1;
    skygrad(norm(V(sinf(a), .16f, cosf(a))), &c0);
    skygrad(norm(V(sinf(a), .7f, cosf(a))), &c1);
    SKYD[k] = mul(add(mul(c0, .8f), mul(c1, .35f)), DAY ? .62f : .95f);
    if (!DAY) SKYD[k] = add(mulv(SKYD[k], V(.80f, .95f, 1.25f)), V(.010f, .009f, .021f));
  }
  {
    v3 z;
    skygrad(V(0, 1, 0), &z);
    SKYZ = mul(z, DAY ? 1.15f : 2.6f);
    if (!DAY) SKYZ = add(SKYZ, V(.022f, .019f, .046f));
  }
  float th = tanf(FOV * .5f * D), tv = th * H / W, pix = 2 * th / W;
  {
    float y = YAW * D, p = PITCH * D;
    F0 = V(sinf(y) * cosf(p), sinf(p), cosf(y) * cosf(p));
    R0 = norm(cross(V(0, 1, 0), F0));
    U0 = cross(F0, R0);
    PTX = th * 1.10f;
    PTY = tv * 1.14f;
    PLW = (int)(W * 1.10f * 1.5f);
    PLH = (int)(H * 1.14f * 1.5f);
    plate = malloc(12UL * PLW * PLH);
#pragma omp parallel for schedule(dynamic, 4)
    for (int j = 0; j < PLH; j++)
      for (int i = 0; i < PLW; i++) {
        v3 s = V(0, 0, 0);
        for (int q = 0; q < 4; q++) {
          float u = ((i + .25f + .5f * (q & 1)) / PLW * 2 - 1) * PTX,
                v = (1 - (j + .25f + .5f * (q >> 1)) / PLH * 2) * PTY;
          v3 d = norm(add(F0, add(mul(R0, u), mul(U0, v))));
          s = add(s, d.y > -.02f ? sky_full(d, pix) : V(0, 0, 0));
        }
        float *o = plate + 3 * ((size_t)j * PLW + i);
        o[0] = s.x * .25f;
        o[1] = s.y * .25f;
        o[2] = s.z * .25f;
      }
  }
  {
    int nb = 0;
    for (int j = 0; j < PLH; j++)
      for (int i = 0; i < PLW; i++) {
        float *o = plate + 3 * ((size_t)j * PLW + i);
        if (bad(o[0]) | bad(o[1]) | bad(o[2])) {
          nb++;
          const float *q = (i > 0) ? o - 3 : (j > 0 ? o - 3 * PLW : o);
          for (int k = 0; k < 3; k++) o[k] = bad(q[k]) ? 0 : q[k];
        }
      }
    if (nb) fprintf(stderr, "sky: repaired %d\n", nb);
  }
  if (*probe) {
    Cam cm;
    Rov rv;
    setup(0, &cm, &rv);
    for (const char *q = probe; *q;) {
      float z = strtof(q, (char **)&q);
      if (*q == ',') q++;
      float x = rpath(z);
      v3 e = sub(V(x, lvs(av, 2, x, z), z), cm.o);
      float zc = dot(e, cm.f);
      printf("%.1f %.4f %.4f\n", z, dot(e, cm.r) / zc / th * .5f + .5f, .5f - dot(e, cm.u) / zc / tv * .5f);
    }
    return 0;
  }
  float *img = malloc(12UL * W * H);
  uint16_t *o16 = malloc(6UL * W * H);
  FILE *fo = !strcmp(out, "-") ? stdout : fopen(out, "wb");
  enum { NT = 32 };
  static float TMS[NT];
  static Cam CMS[NT];
  static Rov RVS[NT];
  for (int fr = f0; fr < f1; fr++) {
    double w0 = omp_get_wtime();
    for (int q = 0; q < NT; q++) {
      TMS[q] = (fr + shut * ((q + .5f) / NT - .5f)) / FRAMES;
      setup(TMS[q], &CMS[q], &RVS[q]);
    }
    prep(CMS[0].o.z);
    dust_prep(&CMS[NT / 2], &RVS[NT / 2], W, H, th, tv);
#pragma omp parallel for schedule(dynamic, 2)
    for (int j = 0; j < H; j++)
      for (int i = 0; i < W; i++) {
        v3 acc = V(0, 0, 0), aL = V(0, 0, 0);
        float aT = 1;
        int nb = 0;
        for (int s = 0; s < SPP; s++) {
          uint32_t h = hash3(i, j, s * 7 + 1);
          float r1 = (s + h01(h)) / SPP, r2 = h01(hash2(h, s * 13 + 5)),
                r3 = (((s * 5 + 2) % SPP) + h01(hash2(h, 99 + s))) / SPP;
          int q_ = (int)(r3 * NT);
          if (q_ > NT - 1) q_ = NT - 1;
          float tm = TMS[q_];
          float ju = r2, jv = r1;
          const Cam cm = CMS[q_];
          const Rov rv = RVS[q_];
          v3 d = norm(add(cm.f, add(mul(cm.r, ((i + ju) / W * 2 - 1) * th), mul(cm.u, (1 - (j + jv) / H * 2) * tv))));
          int lv;
          float t = trace(cm.o, d, 2600, pix, &lv);
          v3 c;
          float th_ = t;
          v3 rc;
          float rt = ROVER ? rover_hit(cm.o, d, fminf(t, 200), &rv, tm, pix, &rc) : 1e9f;
          v3 sc = V(0, 0, 0);
          float st = SLAB ? slab_hit(cm.o, d, fminf(t, rt), &sc) : 1e9f;
          float ma = 0;
          v3 mc = V(0, 0, 0);
          float mt =
              MAST ? mast_hit(cm.o, d, fminf(t, fminf(rt, st)), pix, h01(hash2(h, s + 777)), tm, &mc, &ma) : 1e9f;
          if (t < 1e8f) {
            v3 p = add(cm.o, mul(d, t));
            c = ground(p, d, t, lv, tm, pix, &rv);
            c = fog(c, d, t, p.y);
          } else
            c = plate_at(d);
          if (st < 1e8f) {
            c = fog(sc, d, st * .6f, cm.o.y);
            th_ = st;
            rt = 1e9f;
          } else if (rt < t) {
            c = fog(rc, d, rt, cm.o.y);
            th_ = rt;
          }
          if (mt < 1e8f) {
            c = fog(mc, d, mt, cm.o.y);
            th_ = mt;
          }
          if (ROVER) c = wheel_dust(c, cm.o, d, th_, (j / TS) * tw_ + i / TS);
          if (SAND) {
            if (!(s & 1) || SPP < 4) aL = airdust(cm.o, d, th_, h01(hash2(h, s + 313)), tm, pix, &aT, &rv);
            c = add(mul(c, aT), aL);
          }
          c = add(c, glows(cm.o, d, th_, tm, &rv, pix));
          if (bad(c.x) | bad(c.y) | bad(c.z)) {
            nb++;
            continue;
          }
          // soft clamp per sample keeps bright specks calm
          float m = fmaxf(c.x, fmaxf(c.y, c.z));
          if (m > 6) c = mul(c, 6 / m);
          acc = add(acc, c);
        }
        float iv = 1.f / (SPP - nb > 0 ? SPP - nb : 1);
        float *o = img + 3 * ((size_t)j * W + i);
        o[0] = acc.x * iv;
        o[1] = acc.y * iv;
        o[2] = acc.z * iv;
      }
    // bloom at quarter size
    int bw = W / 4, bh = H / 4;
    float *bl = calloc(3UL * bw * bh, 4), *b2 = calloc(3UL * bw * bh, 4);
    for (int j = 0; j < bh * 4; j++)
      for (int i = 0; i < bw * 4; i++) {
        float *q = img + 3 * ((size_t)j * W + i);
        float l = .3f * q[0] + .6f * q[1] + .1f * q[2];
        float g = fmaxf(l - (DAY ? 1.2f : .62f), 0) / (l + 1e-4f) / 16;
        for (int k = 0; k < 3; k++) bl[3 * ((j / 4) * bw + i / 4) + k] += q[k] * g;
      }
    for (int pss = 0; pss < 3; pss++) {
      int R = (int)(W * (pss == 0 ? .004f : pss == 1 ? .007f : .010f));
      if (R < 1) R = 1;
      for (int j = 0; j < bh; j++)
        for (int k = 0; k < 3; k++) {
          float a = 0;
          for (int i = -R; i <= R; i++) a += bl[3 * (j * bw + (int)clampf(i, 0, bw - 1)) + k];
          for (int i = 0; i < bw; i++) {
            b2[3 * (j * bw + i) + k] = a / (2 * R + 1);
            a += bl[3 * (j * bw + (i + R + 1 < bw ? i + R + 1 : bw - 1)) + k] -
                 bl[3 * (j * bw + (i - R > 0 ? i - R : 0)) + k];
          }
        }
      for (int i = 0; i < bw; i++)
        for (int k = 0; k < 3; k++) {
          float a = 0;
          for (int j = -R; j <= R; j++) a += b2[3 * ((int)clampf(j, 0, bh - 1) * bw + i) + k];
          for (int j = 0; j < bh; j++) {
            bl[3 * (j * bw + i) + k] = a / (2 * R + 1);
            a += b2[3 * ((j + R + 1 < bh ? j + R + 1 : bh - 1) * bw + i) + k] -
                 b2[3 * ((j - R > 0 ? j - R : 0) * bw + i) + k];
          }
        }
    }
#pragma omp parallel for
    for (int j = 0; j < H; j++)
      for (int i = 0; i < W; i++) {
        float *p = img + 3 * ((size_t)j * W + i);
        float u = clampf((i + .5f) / 4 - .5f, 0, bw - 1.01f), v = clampf((j + .5f) / 4 - .5f, 0, bh - 1.01f);
        int a = (int)u, b = (int)v;
        float fx = u - a, fy = v - b;
        float c[3];
        float dx = (i + .5f) / W * 2 - 1, dy = (j + .5f) / H * 2 - 1;
        float vg = 1 - (DAY ? .10f : .20f) * powf(dx * dx * .75f + dy * dy * .6f, 1.4f);
        for (int k = 0; k < 3; k++) {
          float *q = bl + 3 * (b * bw + a) + k;
          float g = (q[0] * (1 - fx) + q[3] * fx) * (1 - fy) + (q[3 * bw] * (1 - fx) + q[3 * bw + 3] * fx) * fy;
          c[k] = (p[k] + g * .55f) * vg * EXPO * (DAY ? .745f : 1.0f);
        }
        float l = .2126f * c[0] + .7152f * c[1] + .0722f * c[2];
        for (int k = 0; k < 3; k++) {
          float x = mixf(l, c[k], DAY ? 1.06f : 1.04f);
          x = srgb(aces(x));
          o16[3 * ((size_t)j * W + i) + k] = (uint16_t)(clampf(x, 0, 1) * 65535 + .5f);
        }
      }
    free(bl);
    free(b2);
    fwrite(o16, 6, (size_t)W * H, fo);
    fflush(fo);
    fprintf(stderr, "frame %d %.2fs\n", fr, omp_get_wtime() - w0);
  }
  if (fo != stdout) fclose(fo);
  return 0;
}
