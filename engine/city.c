// A city at night, worked out one ray of light at a time.
//
// Every picture is made twice in one go: once with the power on and once with
// the power off. The page fades between the two, block by block.
//
//   ./city town=hero.bin w=1760 h=990 spp=32 out=hero ...
//
// town.py writes the .bin files. The numbers after "key=" are listed in KEYS.
#include "vec.h"

typedef struct {
  float x0, x1, z0, z1, y0, y1;
  int style;
  uint32_t seed;
  int part;  // which part of the grid it hangs on
  int tex;
  float gain, p0, p1;
} Box;

enum { OFFICE = 1, CORRIDOR, BALCONY, RIBBON, GLASS, HOTEL, BLANK, ROOFBOX, RAIL, LAMP, SHOP, FLOOR, PAINT, NEON, SHUTTER, TILE, SIGN = 20, CUTSIGN, LATTICE, SCREEN };
#define PARTS 32

static Box *B;
static int NB;
typedef struct {
  float c, w;  // where the middle of a street is, and how wide it is
} Street;
static Street *XS, *ZS;
static int NXS, NZS;

// ground: light from street lamps and shop windows (power on), kept as a map
static int MW, MH;
static float MX0, MZ0, MRES;
static v3 *LAMPS, *HAZE;
static uint8_t *PMAP, *KIND;  // part of the grid, and kind of ground: 0 yard, 1 street, 2 water, 3 park

typedef struct {
  int w, h;
  uint8_t *p;
  v3 mean;
} Tex;
static Tex *T;
static int NT;
static float LUT[256];

// ---------------------------------------------------------------- settings

static float CX = 0, CY = 140, CZ = 0, YAW = 20, PITCH = 6.5f, HFOV = 55, ROLL = 0;
static float AMB = 1, MOON = 1, FOG = 1, HAZEK = 1, GLOW = 1, WET = 0, EXPO = 1, SHX = 0, SHY = 0, LENS = 0, FOCUS = 100, DAY = 0, INNER = .30f, SEED = 0,
             MAZ = -58, MEL = 34, FOGH = 90, WINK = 1, RAINR = 1, NEAR = .5f, LAMPX = 0, LAMPY = 0, LAMPZ = 0, LAMPI = 0, LAMPR = 1, LAMPG = .62f, LAMPB = .28f, FROM = 0, UPTO = 99, MATTE = 0, SKIP = -1, SKR = .80f, SKG = .88f, SKB = .97f, AIR_ = .80f, AIG = .875f, AIB = .945f, SUR = 1.0f, SUG = .93f, SUB_ = .84f, HOR = 0;
static int W = 880, H = 495, SPP = 16;
static char TOWN[256] = "town.bin", OUT[256] = "out";
#define K(n) {#n, &n}
static struct {
  const char *n;
  float *v;
} KEYS[] = {K(CX), K(CY), K(CZ), K(YAW), K(PITCH), K(HFOV), K(ROLL), K(AMB), K(MOON), K(FOG), K(HAZEK), K(GLOW), K(WET), K(EXPO), K(SHX), K(SHY), K(LENS), K(FOCUS), K(DAY), K(INNER), K(SEED), K(MAZ), K(MEL), K(FOGH), K(WINK), K(RAINR), K(NEAR),
            K(LAMPX), K(LAMPY), K(LAMPZ), K(LAMPI), K(LAMPR), K(LAMPG), K(LAMPB), K(FROM), K(UPTO), K(MATTE), K(SKIP), K(SKR), K(SKG), K(SKB), {"AIR", &AIR_}, K(AIG), K(AIB), K(SUR), K(SUG), {"SUB", &SUB_}, K(HOR)};

IL float h2f(uint32_t a, uint32_t b) { return h01(hash2((int)a, (int)b)); }
IL float lum(v3 c) { return .2126f * c.x + .7152f * c.y + .0722f * c.z; }
IL float frac(float x) { return x - floorf(x); }

typedef struct {
  uint64_t s;
} Rng;
IL float rnd(Rng *r) {
  r->s = r->s * 6364136223846793005ull + 1442695040888963407ull;
  uint32_t x = (uint32_t)(((r->s >> 18) ^ r->s) >> 27), k = (uint32_t)(r->s >> 59);
  return ((x >> k | x << ((32 - k) & 31)) >> 8) / 16777216.f;
}

// ---------------------------------------------------------------- the grid that makes it fast

#define CELL 16.f
static int GN, GM, *CS, *CI;
static float GX, GZ, *CTOP, TOP = 0;

static void grid(void) {
  float x0 = 1e9f, x1 = -1e9f, z0 = 1e9f, z1 = -1e9f;
  for (int i = 0; i < NB; i++) {
    x0 = fminf(x0, B[i].x0), x1 = fmaxf(x1, B[i].x1), z0 = fminf(z0, B[i].z0), z1 = fmaxf(z1, B[i].z1), TOP = fmaxf(TOP, B[i].y1);
  }
  GX = x0 - 1, GZ = z0 - 1;
  GN = (int)((x1 - GX) / CELL) + 2, GM = (int)((z1 - GZ) / CELL) + 2;
  size_t n = (size_t)GN * GM;
  CS = calloc(n + 1, 4), CTOP = calloc(n, 4);
  for (int pass = 0; pass < 2; pass++) {
    for (int i = 0; i < NB; i++) {
      int a0 = (int)((B[i].x0 - GX) / CELL), a1 = (int)((B[i].x1 - GX) / CELL), b0 = (int)((B[i].z0 - GZ) / CELL), b1 = (int)((B[i].z1 - GZ) / CELL);
      for (int b = b0; b <= b1; b++)
        for (int a = a0; a <= a1; a++) {
          size_t c = (size_t)b * GN + a;
          if (pass) CI[CS[c] + (int)CTOP[c]] = i, CTOP[c] += 1;
          else CS[c + 1]++;
        }
    }
    if (!pass) {
      for (size_t c = 0; c < n; c++) CS[c + 1] += CS[c];
      CI = malloc(4UL * (CS[n] + 1));
    }
  }
  for (size_t c = 0; c < n; c++) {
    float m = 0;
    for (int k = CS[c]; k < CS[c + 1]; k++) m = fmaxf(m, B[CI[k]].y1);
    CTOP[c] = m;
  }
}

typedef struct {
  float t;
  int id, face;  // 0 -x, 1 +x, 2 -z, 3 +z, 4 top, 5 bottom
} Hit;

IL void face_uv(const Box *b, int face, v3 p, float *u, float *v, float *w) {
  if (face < 2) *u = face == 0 ? b->z1 - p.z : p.z - b->z0, *w = b->z1 - b->z0;
  else *u = face == 2 || b->style == CUTSIGN ? p.x - b->x0 : b->x1 - p.x, *w = b->x1 - b->x0;
  *v = p.y - b->y0;
}

static const uint8_t *texel(const Box *b, float u, float v, float w) {
  const Tex *t = &T[b->tex];
  int x = (int)(clampf(u / w, 0, .9999f) * t->w), y = (int)(clampf(1 - v / (b->y1 - b->y0), 0, .9999f) * t->h);
  return t->p + 4 * ((size_t)y * t->w + x);
}

// steel with holes in it: masts, cranes, the frame behind a roof sign
static int solid(const Box *b, int face, v3 p) {
  float u, v, w;
  if (face > 3) return 0;
  face_uv(b, face, p, &u, &v, &w);
  if (b->style == CUTSIGN) return texel(b, u, v, w)[3] > 127;
  float s = b->p0 > 0 ? b->p0 : w, k = b->p1 > 0 ? b->p1 : .12f * s, hgt = b->y1 - b->y0;
  if (u < k * 1.3f || u > w - k * 1.3f || v < k || v > hgt - k) return 1;
  float a = frac(u / s) * s, c = frac(v / s) * s;
  return a < k || c < k || fabsf(a - c) < k * .9f || fabsf(a + c - s) < k * .9f;
}

static _Thread_local int FIRST;  // set while a ray comes straight from the camera: it does not see the part called SKIP
static int trace(v3 o, v3 d, float tmax, Hit *h) {
  float ix = 1 / d.x, iy = 1 / d.y, iz = 1 / d.z, t0 = 1e-3f, t1 = tmax;
  float a = (GX - o.x) * ix, b = (GX + GN * CELL - o.x) * ix;
  t0 = fmaxf(t0, fminf(a, b)), t1 = fminf(t1, fmaxf(a, b));
  a = (GZ - o.z) * iz, b = (GZ + GM * CELL - o.z) * iz;
  t0 = fmaxf(t0, fminf(a, b)), t1 = fminf(t1, fmaxf(a, b));
  a = (-20 - o.y) * iy, b = (TOP + .01f - o.y) * iy;
  t0 = fmaxf(t0, fminf(a, b)), t1 = fminf(t1, fmaxf(a, b));
  if (t0 >= t1) return 0;
  float px = (o.x + d.x * (t0 + 1e-4f) - GX) / CELL, pz = (o.z + d.z * (t0 + 1e-4f) - GZ) / CELL;
  int cx = (int)clampf(px, 0, GN - 1), cz = (int)clampf(pz, 0, GM - 1), sx = d.x > 0 ? 1 : -1, sz = d.z > 0 ? 1 : -1;
  float nx = (GX + (cx + (sx > 0)) * CELL - o.x) * ix, nz = (GZ + (cz + (sz > 0)) * CELL - o.z) * iz, dx = CELL * fabsf(ix), dz = CELL * fabsf(iz);
  float best = tmax, tc = t0;
  int got = 0;
  for (;;) {
    float te = fminf(nx, nz);
    size_t c = (size_t)cz * GN + cx;
    float ya = o.y + d.y * tc, yb = o.y + d.y * fminf(te, t1);
    if (fminf(ya, yb) < CTOP[c]) {
      for (int k = CS[c]; k < CS[c + 1]; k++) {
        const Box *q = &B[CI[k]];
        if (FIRST && q->part == SKIP) continue;
        float x0 = (q->x0 - o.x) * ix, x1 = (q->x1 - o.x) * ix, y0 = (q->y0 - o.y) * iy, y1 = (q->y1 - o.y) * iy, z0 = (q->z0 - o.z) * iz, z1 = (q->z1 - o.z) * iz;
        float xn = fminf(x0, x1), xf = fmaxf(x0, x1), yn = fminf(y0, y1), yf = fmaxf(y0, y1), zn = fminf(z0, z1), zf = fmaxf(z0, z1);
        float n = fmaxf(xn, fmaxf(yn, zn)), f = fminf(xf, fminf(yf, zf));
        if (n > f || f < 1e-3f || n >= best) continue;
        if (n < 1e-3f && q->style != LATTICE && q->style != CUTSIGN) continue;  // the camera is inside: look out
        int face = n == xn ? (d.x > 0 ? 0 : 1) : n == zn ? (d.z > 0 ? 2 : 3) : (d.y > 0 ? 5 : 4);
        if (q->style == LATTICE || q->style == CUTSIGN) {
          int ok = n > 1e-3f && solid(q, face, add(o, mul(d, n)));
          if (!ok) {
            face = f == xf ? (d.x > 0 ? 1 : 0) : f == zf ? (d.z > 0 ? 3 : 2) : (d.y > 0 ? 4 : 5);
            if (f >= best || !solid(q, face, add(o, mul(d, f)))) continue;
            n = f;
          }
        }
        best = n, got = 1, h->t = n, h->id = CI[k], h->face = face;
      }
    }
    if (best <= te || te >= t1) break;
    tc = te;
    if (nx < nz) {
      cx += sx, nx += dx;
      if (cx < 0 || cx >= GN) break;
    } else {
      cz += sz, nz += dz;
      if (cz < 0 || cz >= GM) break;
    }
  }
  return got;
}

// ---------------------------------------------------------------- light

typedef struct {
  v3 off, on;  // what reaches the eye with the power off, and what the power adds
  float w[PARTS];
  v3 lamp;     // what one hand lamp adds
} Acc;

static v3 MD;  // toward the moon
static _Thread_local int SOLID;

static v3 sky(v3 d) {
  float e = clampf(d.y, 0, 1);
  if (DAY > 0) return mul(mix3(V(AIR_, AIG, AIB), V(SKR * .7f, SKG * .8f, SKB * .95f), powf(e, .55f)), .95f * AMB);
  v3 c = mix3(V(.034f, .066f, .105f), V(.0065f, .0125f, .030f), powf(e, .42f));
  float m = fmaxf(0, dot(d, MD));
  return mul(add(c, mul(V(.05f, .075f, .11f), powf(m, 24) * MOON)), AMB);
}

IL v3 mapv(const v3 *m, float x, float z) {
  float a = (x - MX0) / MRES - .5f, b = (z - MZ0) / MRES - .5f;
  int i = (int)floorf(a), j = (int)floorf(b);
  if (i < 0 || j < 0 || i >= MW - 1 || j >= MH - 1) return V(0, 0, 0);
  a -= i, b -= j;
  const v3 *q = m + (size_t)j * MW + i;
  return mix3(mix3(q[0], q[1], a), mix3(q[MW], q[MW + 1], a), b);
}
IL int mapi(const uint8_t *m, float x, float z) {
  int i = (int)((x - MX0) / MRES), j = (int)((z - MZ0) / MRES);
  return i < 0 || j < 0 || i >= MW || j >= MH ? 0 : m[(size_t)j * MW + i];
}

IL void lit(Acc *a, int part, v3 c, v3 thr) {
  c = mulv(c, thr);
  a->on = add(a->on, c);
  a->w[part] += lum(c);
}

// colours of the light behind a window
static v3 tint(float r, float warm) {
  if (r < warm * .62f) return V(1.0f, .60f, .27f);
  if (r < warm) return V(1.0f, .74f, .44f);
  r = (r - warm) / (1 - warm + 1e-4f);
  if (r < .42f) return V(1.0f, .93f, .80f);
  if (r < .74f) return V(.72f, .93f, 1.0f);
  if (r < .90f) return V(.52f, .95f, .88f);
  if (r < .96f) return V(.55f, .66f, 1.0f);
  return V(1.0f, .45f, .62f);
}

// looking through a window into a room
static v3 room(uint32_t s, float u, float v, float w, float h, float deep, v3 q, int office) {
  float tx = q.x > 0 ? (w - u) / q.x : -u / q.x, ty = q.y > 0 ? (h - v) / q.y : -v / q.y, tz = deep / q.z, t = fminf(tx, fminf(ty, tz));
  float zf = office ? 1.1f + 1.6f * h2f(s, 5) : .9f + 1.5f * h2f(s, 6), tf = zf / q.z;
  if (tf < t) {  // desks, shelves, sometimes a person
    float x = u + q.x * tf, y = v + q.y * tf;
    int c = (int)floorf(x / .85f);
    float top = office ? .72f + .5f * (h2f(s, 40 + c) > .45f) : h2f(s, 60 + c) > .6f ? .4f + 1.3f * h2f(s, 80 + c) : .25f;
    if (y < top) {
      float glow = office && y > .8f && h2f(s, 90 + c) > .55f ? .5f : 0;
      return add(V(.055f, .06f, .07f), mul(V(.35f, .6f, .8f), glow));
    }
    if (h2f(s, 7) > .80f) {
      float px = w * (.2f + .6f * h2f(s, 8)), dx = (x - px) / .24f, dy = (y - 1.52f) / .13f;
      if ((x - px) * (x - px) * 60 + dy * dy < 1 || (fabsf(dx) < 1 - .35f * sat((y - 1.1f) * 3) && y < 1.40f)) return V(.05f, .05f, .06f);
    }
  }
  float x = u + q.x * t, y = v + q.y * t, z = q.z * t, fall = .55f + .45f * sat(1.2f - z / deep);
  if (t == ty && q.y > 0) {
    if (office) {
      float a = frac(x / 2.4f + .3f), b = frac(z / 2.2f + .2f);
      if (a < .52f && b < .17f) return V(5.2f, 5.2f, 5.2f);
      return V(.80f, .82f, .84f);
    }
    float a = x - w * .5f, b = z - deep * .4f;
    return a * a + b * b < .10f ? V(5, 5, 5) : V(.72f, .70f, .66f);
  }
  if (t == ty) return V(.22f, .21f, .20f);
  v3 wall = office ? V(.55f, .57f, .60f) : mix3(V(.62f, .56f, .48f), V(.48f, .52f, .56f), h2f(s, 9));
  if (t == tz) {
    int c = (int)floorf(x / 1.1f);
    float r = h2f(s, 20 + c);
    if (r > .72f && y < 2.05f) wall = mul(wall, .45f);
    else if (r > .52f && y > 1.1f && y < 1.9f) wall = mulv(wall, V(.55f + .7f * h2f(s, 31 + c), .6f + .5f * h2f(s, 33 + c), .6f + .6f * h2f(s, 35 + c)));
  }
  return mul(wall, fall * (.75f + .5f * sat(y / h)));
}

typedef struct {
  v3 alb, emit;
  float glass;  // how much of it is a mirror
  int fixed;    // light that does not come from the grid
} Skin;

static Skin facade(const Box *b, int face, v3 p, v3 d, float px) {
  Skin s = {V(.2f, .2f, .2f), V(0, 0, 0), 0, 0};
  float u, v, w, hgt = b->y1 - b->y0;
  face_uv(b, face, p, &u, &v, &w);
  uint32_t sd = b->seed;
  float r0 = h2f(sd, 1), r1 = h2f(sd, 2), r2 = h2f(sd, 3);
  v3 tone[6] = {V(.30f, .31f, .33f), V(.42f, .41f, .39f), V(.17f, .18f, .20f), V(.33f, .27f, .23f), V(.24f, .28f, .31f), V(.50f, .50f, .49f)};
  s.alb = mul(tone[(int)(r0 * 5.99f)], .8f + .3f * r1);
  if (b->style == SIGN || b->style == SCREEN) {
    int show = b->p0 > 0 ? ((int)b->p0 >> face) & 1 : 1;
    if (!show) {
      s.alb = V(.06f, .06f, .07f);
      return s;
    }
    const uint8_t *q = texel(b, u, v, w);
    s.emit = mul(V(LUT[q[0]], LUT[q[1]], LUT[q[2]]), b->gain);
    s.alb = mul(V(LUT[q[0]], LUT[q[1]], LUT[q[2]]), .35f);
    if (b->style == SCREEN) s.alb = V(.02f, .02f, .025f);
    return s;
  }
  if (b->style == CUTSIGN) {
    const uint8_t *q = texel(b, u, v, w);
    float tube = (LUT[q[0]] + LUT[q[1]] + LUT[q[2]]) / 3;
    s.alb = add(V(.10f, .11f, .13f), mul(V(1, 1, 1), sstep(.35f, .8f, tube) * .95f));
    if (face == 2) s.emit = mul(V(LUT[q[0]], LUT[q[1]], LUT[q[2]]), b->gain);
    return s;
  }
  if (b->style == LATTICE) {
    s.alb = V(.20f, .21f, .23f);
    if (b->gain > 1) s.emit = mul(mix3(V(.45f, .85f, 1), V(1, .97f, .9f), sat(p.y / 330)), (b->gain - 1) * (.35f + .65f * sat(p.y / 330)));
    return s;
  }
  if (b->style == LAMP) {
    s.emit = mul(tint(b->p0, .5f), b->gain);
    s.alb = V(.3f, .3f, .3f);
    return s;
  }
  if (b->style == PAINT || b->style == NEON || b->style == SHUTTER || b->style == TILE) {  // gain, p0, p1 are its red, green and blue
    v3 k = V(b->gain, b->p0, b->p1);
    s.alb = mul(k, .82f + .30f * fbm3(u * 2.3f + sd % 17, v * 1.7f, sd % 41, 3));
    if (b->style == NEON) s.alb = V(.25f, .25f, .26f), s.emit = k;
    if (b->style == SHUTTER) s.alb = mul(s.alb, frac(v / .085f) < .32f ? .62f : 1);
    if (b->style == TILE && (frac(u / .3f) < .03f || frac(v / .1f) < .07f)) s.alb = mul(s.alb, .7f);
    return s;
  }
  if (b->style == FLOOR) {  // concrete seen from close by
    float st = fbm3(u * 1.7f, v * .5f + 7, sd % 91, 4), dr = fbm3(u * 6.f, v * .22f, sd % 53, 3);
    s.alb = mul(V(.21f, .215f, .22f), .55f + .55f * st + .25f * dr);
    if (v > hgt - .035f) s.alb = mul(s.alb, 1.5f);
    return s;
  }
  if (b->style == BLANK || b->style == ROOFBOX || b->style == RAIL) {
    if (b->style == ROOFBOX) {
      s.alb = mul(s.alb, .75f);
      if (r2 > .5f && frac(v / .28f) < .35f && v > .3f && v < hgt - .25f && u > .25f && u < w - .25f) s.alb = mul(s.alb, .55f);
    }
    if (b->style == RAIL) s.alb = V(.30f, .31f, .32f);
    if (b->style == BLANK && frac(u / 5.5f + r1) < .05f) s.alb = mul(s.alb, .7f);
    return s;
  }
  // panels, floors and stains, so no wall is one flat colour
  s.alb = mul(s.alb, .90f + .16f * h2f(sd ^ 77, (uint32_t)((int)(v / 3.1f) * 31 + (int)(u / 4.2f))));
  if (v > hgt - .9f) {
    s.alb = mul(s.alb, 1.25f);
    return s;
  }
  float warm = b->p0 > 0 ? b->p0 : .55f, busy = b->p1 > 0 ? b->p1 : .5f;
  uint32_t fs = hash2((int)sd, face + 11);
  v3 q = face < 2 ? V(face == 0 ? -d.z : d.z, d.y, fabsf(d.x)) : V(face == 2 ? d.x : -d.x, d.y, fabsf(d.z));
  if (q.z < 1e-3f) q.z = 1e-3f;

  float ground = b->y0 < 2 ? 4.4f : 0;
  if (v < ground) {  // shops at street level
    float bay = 4.2f + 3 * r2;
    int c = (int)floorf(u / bay);
    float a = frac(u / bay) * bay, on = h2f(fs, 500 + c);
    if (a > .25f && a < bay - .25f && v < 3.5f && v > .15f) {
      if (on < .60f) {
        v3 k = tint(h2f(fs, 600 + c), .55f);
        if (px < INNER) k = mulv(k, mul(room(hash2(fs, c), a - .25f, v, bay - .5f, 3.5f, 6, q, 0), 1.8f));
        s.emit = mul(k, (1.5f + 1.7f * h2f(fs, 700 + c)));
        s.alb = V(.05f, .05f, .06f);
      } else s.alb = mul(V(.30f, .31f, .33f), frac(v / .13f) < .3f ? .75f : 1);
    } else if (v > 3.55f && v < 4.25f && on < .66f) s.emit = mul(tint(h2f(fs, 800 + c), .4f), .85f);
    return s;
  }
  v -= ground;

  float fh = 3.3f, bay = 2.4f, x0 = .35f, x1 = 2.0f, y0 = .95f, y1 = 2.6f, on = .3f, bright = 1, deep = 4.5f;
  int office = 0, unit = 1;
  switch (b->style) {
    case CORRIDOR: {
      fh = 2.9f, bay = 5.4f + 1.2f * r1;
      int fl = (int)floorf(v / fh), c = (int)floorf(u / bay);
      float a = frac(u / bay) * bay - bay * .5f, y = v - fl * fh;
      if (y < 1.12f) {
        s.alb = mul(s.alb, y > 1.0f ? 1.35f : 1.12f);
        return s;
      }
      if (y > 2.66f) return s;
      int lampon = h2f(fs, fl * 131 + c + 3000) < .95f;
      v3 k = tint(r2 < .5f ? .2f : .7f, .5f);
      if (r2 > .8f) k = V(.78f, .95f, 1);
      float near = 1 / (1 + a * a * 1.1f);
      s.alb = V(.10f, .11f, .12f);
      if (lampon) {
        if (fabsf(a) < .38f && y > 2.34f && y < 2.58f) s.emit = mul(k, 5.5f);
        else s.emit = mul(k, (fabsf(a - 1.15f) < .42f && y < 2.2f ? .16f : .52f) * near);
      }
      return s;
    }
    case BALCONY: {
      fh = 2.9f, bay = 5.8f + r1;
      int fl = (int)floorf(v / fh), c = (int)floorf(u / bay);
      float a = frac(u / bay) * bay, y = v - fl * fh;
      if (a < .14f) return s;
      int right = a > bay * .56f;
      float on2 = h2f(fs, fl * 257 + c * 2 + right + 4000);
      v3 k = tint(h2f(fs, fl * 263 + c * 2 + right + 5000), warm);
      int lights = on2 < busy;
      if (y < 1.06f) {
        s.alb = mul(s.alb, y > .95f ? 1.4f : 1.1f);
        if (lights && y > .95f) s.emit = mul(k, .12f);
        return s;
      }
      if (y > 2.62f) return s;
      float e0 = right ? bay * .60f : .5f, e1 = right ? bay - .3f : bay * .54f;
      if (a < e0 || a > e1 || y > 2.42f) {
        if (lights) s.emit = mul(k, .05f);
        return s;
      }
      s.alb = V(.045f, .055f, .07f), s.glass = .5f;
      if (lights) {
        float shut = h2f(fs, fl * 271 + c * 2 + right + 6000);
        if (px < INNER && shut > .55f) s.emit = mul(mulv(k, room(hash2(fs, fl * 977 + c * 2 + right), a - e0, y - .4f, e1 - e0, 2.1f, 4.2f, q, 0)), 1.5f);
        else s.emit = mul(k, (.62f + .16f * sinf(a * 21 + shut * 9) + .22f * sat((y - 1.1f) / 1.3f)) * (.55f + .6f * shut));
        if (fabsf(a - .5f * (e0 + e1)) < .05f) s.emit = mul(s.emit, .15f);
        s.glass = .1f;
      }
      return s;
    }
    case RIBBON: fh = 3.9f, bay = 1.6f, x0 = .05f, x1 = 1.55f, y0 = .95f, y1 = 3.1f, office = 1, unit = 5 + (int)(4 * r1), deep = 9; break;
    case GLASS: fh = 4.1f, bay = 1.5f, x0 = .04f, x1 = 1.46f, y0 = .28f, y1 = 3.85f, office = 1, unit = 6 + (int)(5 * r1), deep = 10; break;
    case HOTEL: fh = 3.1f, bay = 3.3f + .8f * r1, x0 = .75f, x1 = bay - .75f, y0 = .85f, y1 = 2.45f, deep = 5; break;
    default: fh = 3.4f, bay = 2.3f + 1.6f * r1, x0 = .32f, x1 = bay - .32f, y0 = .9f, y1 = 2.65f, office = r2 > .4f, unit = 1 + (int)(3 * r2), deep = 6; break;
  }
  int fl = (int)floorf(v / fh), c = (int)floorf(u / bay);
  float a = frac(u / bay) * bay, y = v - fl * fh;
  int g = c >= 0 ? c / unit : 0;
  if (a < x0 || a > x1 || y < y0 || y > y1) {
    if (b->style == GLASS) s.alb = V(.06f, .07f, .08f), s.glass = .25f;
    return s;
  }
  float rf = h2f(fs, fl + 1000), rg = h2f(fs, fl * 131 + g + 2000);
  if (office) on = rf < busy ? .88f : .10f + .25f * busy;
  else on = busy * (.55f + .9f * rf * (1 - .4f * rf));
  s.alb = V(.03f, .04f, .055f), s.glass = b->style == GLASS ? 1 : .55f;
  if (rg < on) {
    v3 k = office ? tint(h2f(fs, (int)(fl / 3) + 7000), warm * .55f) : tint(h2f(fs, fl * 137 + g + 7000), warm);
    bright = .65f + .75f * h2f(fs, fl * 139 + g + 8000);
    if (px < INNER) {
      float rw = unit * bay, ru = u - g * rw;
      s.emit = mul(mulv(k, room(hash2(fs, fl * 977 + g), clampf(ru, .01f, rw - .01f), y - .1f, rw, fh - .35f, deep, q, office)), 1.55f * bright);
    } else {
      float up = sat((y - y0) / (y1 - y0));
      s.emit = mul(k, bright * (.55f + .55f * up * up));
    }
    s.glass = .08f;
  }
  return s;
}

// asphalt, lane lines and crossings
static Skin ground(v3 p, float px, int *street) {
  Skin s = {V(.09f, .095f, .10f), V(0, 0, 0), 0, 0};
  int xi = -1, zi = -1;
  for (int a = 0, b = NXS - 1; a <= b;) {
    int m = (a + b) / 2;
    float d = p.x - XS[m].c;
    if (fabsf(d) <= XS[m].w / 2) { xi = m; break; }
    if (d < 0) b = m - 1; else a = m + 1;
  }
  for (int a = 0, b = NZS - 1; a <= b;) {
    int m = (a + b) / 2;
    float d = p.z - ZS[m].c;
    if (fabsf(d) <= ZS[m].w / 2) { zi = m; break; }
    if (d < 0) b = m - 1; else a = m + 1;
  }
  *street = xi >= 0 || zi >= 0;
  if (!*street) {
    s.alb = V(.12f, .12f, .12f);
    return s;
  }
  if (xi >= 0 && zi >= 0) return s;
  float across, along, w, edge = 1e9f;
  if (xi >= 0) {
    across = p.x - XS[xi].c, along = p.z, w = XS[xi].w;
    for (int k = 0; k < NZS; k++) edge = fminf(edge, fabsf(p.z - ZS[k].c) - ZS[k].w / 2);
  } else {
    across = p.z - ZS[zi].c, along = p.x, w = ZS[zi].w;
    for (int k = 0; k < NXS; k++) edge = fminf(edge, fabsf(p.x - XS[k].c) - XS[k].w / 2);
  }
  float walk = w > 20 ? 4 : w > 11 ? 2.4f : .9f, half = w / 2 - walk, m = fabsf(across);
  if (m > half) {
    s.alb = V(.24f, .235f, .225f);
    if (m < half + .25f) s.alb = V(.34f, .34f, .33f);
    if (px < .2f && (frac(across / .6f) < .06f || frac(along / .6f) < .06f)) s.alb = mul(s.alb, .8f);
    return s;
  }
  float paint = 0;
  if (w > 11 && edge > 1.2f && edge < 5.2f) paint = frac(across / 1.0f) < .5f;
  else if (w > 11 && edge > 6.2f && edge < 6.7f) paint = across > 0;
  else if (w > 11 && edge > 8) {
    if (w > 20 && m < .22f) paint = m > .07f;
    else if (w <= 20 && m < .08f) paint = 1;
    float lane = frac(m / 3.3f) * 3.3f;
    if (w > 20 && m > 1.5f && m < half - 1 && lane < .15f) paint = frac(along / 9) < .5f;
    if (m > half - .55f && m < half - .4f) paint = 1;
  }
  if (paint > 0) s.alb = V(.46f, .47f, .47f);
  return s;
}

static void shade(v3 o, v3 d, Rng *r, float pix, int depth, v3 thr, Acc *a, float *tout, float *idout);

static float shadow(v3 p, v3 n, v3 d, float far) {
  Hit h;
  return !trace(add(p, mul(n, .03f)), d, far, &h);
}

static struct {
  v3 p, c;
  float r;
  int part;
} BULB[24];
static int NBULB;
static char BULBF[256] = "";
static struct {
  v3 a, b;
  float r;
} CAST[16];
static int NCAST;
static char CASTF[256] = "";
static void casters(void) {
  FILE *g = *BULBF ? fopen(BULBF, "r") : 0;
  if (g) {
    v3 p, k;
    float rr;
    int pt;
    while (NBULB < 24 && fscanf(g, "%f %f %f %f %f %f %f %d", &p.x, &p.y, &p.z, &k.x, &k.y, &k.z, &rr, &pt) == 8) BULB[NBULB].p = p, BULB[NBULB].c = k, BULB[NBULB].r = rr, BULB[NBULB++].part = pt;
    fclose(g);
  }
  FILE *f = *CASTF ? fopen(CASTF, "r") : 0;
  if (!f) return;
  v3 a, b;
  float r;
  while (NCAST < 16 && fscanf(f, "%f %f %f %f %f %f %f", &a.x, &a.y, &a.z, &b.x, &b.y, &b.z, &r) == 7) CAST[NCAST].a = a, CAST[NCAST].b = b, CAST[NCAST++].r = r;
  fclose(f);
}
static int blocked(v3 o, v3 d, float far) {  // does the ray pass through him?
  for (int i = 0; i < NCAST; i++) {
    v3 ba = sub(CAST[i].b, CAST[i].a), oa = sub(o, CAST[i].a);
    float bb = dot(ba, ba), bd = dot(ba, d), bo = dot(ba, oa), dn = bb - bd * bd;
    float t = clampf((bo * bd - bb * dot(oa, d)) / fmaxf(dn, 1e-5f), 0, far), s = sat((bo + bd * t) / bb);
    t = clampf(dot(sub(mul(ba, s), oa), d), 0, far);
    if (len(sub(add(oa, mul(d, t)), mul(ba, s))) < CAST[i].r) return 1;
  }
  return 0;
}

static void surface(v3 p, v3 n, Skin s, int part, int wet, v3 d, Rng *r, float pix, float t, int depth, v3 thr, Acc *a, int kind) {
  // power off: the sky, and the moon
  float open = sat((p.y + 6) / 46), up = .5f + .5f * n.y;
  float ao = kind == 1 ? .42f + .3f * up : .30f + .70f * open;
  if (n.y > .5f && p.y > 3) ao = 1;
  v3 amb = DAY > 0 ? mul(V(SKR, SKG, SKB), (.30f + .70f * up) * ao * AMB) : mul(V(.020f, .034f, .056f), (.45f + .75f * up) * ao * AMB);
  v3 light = amb;
  float m = dot(n, MD);
  if (MOON > 0 && m > 0 && depth < 2) {
    v3 j = norm(add(MD, V((rnd(r) - .5f) * .03f, (rnd(r) - .5f) * .03f, (rnd(r) - .5f) * .03f)));
    if (shadow(p, n, j, 600)) light = add(light, mul(DAY > 0 ? V(SUR, SUG, SUB_) : V(.105f, .155f, .235f), m * MOON));
  }
  a->off = add(a->off, mulv(mulv(s.alb, light), thr));
  // one small hand lamp
  if (LAMPI > 0) {
    v3 L = sub(V(LAMPX + (rnd(r) - .5f) * .05f, LAMPY + (rnd(r) - .5f) * .10f, LAMPZ + (rnd(r) - .5f) * .05f), p);
    float d2 = dot(L, L), dl = sqrtf(d2);
    L = mul(L, 1 / dl);
    float c = dot(n, L);
    if (c > 0 && shadow(p, n, L, dl - .06f) && !blocked(add(p, mul(n, .01f)), L, dl - .08f)) a->lamp = add(a->lamp, mulv(mulv(s.alb, V(LAMPR, LAMPG, LAMPB)), mul(thr, LAMPI * c / (d2 + .02f))));
  }
  // power on: street lamps and shop windows reach the walls from below
  v3 e;
  if (n.y > .5f) e = p.y < 1 ? mapv(LAMPS, p.x, p.z) : mul(mapv(HAZE, p.x, p.z), .30f * expf(-p.y / 120));
  else {
    v3 q = add(p, mul(n, 3.2f));
    e = add(mul(mapv(LAMPS, q.x, q.z), .75f * expf(-p.y / 7.5f)), mul(mapv(HAZE, q.x, q.z), .55f * expf(-p.y / 38)));
  }
  lit(a, part, mul(mulv(s.alb, e), GLOW), thr);
  if (NBULB) {  // one of the bulbs, chosen by chance; many samples make them all count
    int k = (int)(rnd(r) * NBULB) % NBULB;
    v3 L = sub(add(BULB[k].p, mul(V(rnd(r) - .5f, rnd(r) - .5f, rnd(r) - .5f), 2 * BULB[k].r)), p);
    float d2 = dot(L, L), dl = sqrtf(d2);
    L = mul(L, 1 / dl);
    float cs = dot(n, L);
    if (cs > 0 && shadow(p, n, L, dl - BULB[k].r - .04f) && !blocked(add(p, mul(n, .01f)), L, dl - .08f)) lit(a, BULB[k].part, mulv(mulv(s.alb, BULB[k].c), V(1, 1, 1)), mul(thr, NBULB * cs / (d2 + .03f)));
  }
  if (s.emit.x + s.emit.y + s.emit.z > 0) lit(a, part, mul(s.emit, WINK), thr);
  // mirrors: glass, water, wet asphalt
  float mir = 0;
  v3 rn = n;
  float c = -dot(n, d);
  if (s.glass > 0) mir = s.glass * (.05f + .95f * powf(1 - sat(c), 5));
  else if (wet) {
    float puddle = kind == 2 ? 1 : kind == 4 ? sstep(.47f, .56f, fbm3(p.x * .55f, p.z * .75f, 3.1f, 4)) : sstep(.36f, .62f, fbm3(p.x * .22f, p.z * .22f, 3.1f, 4)), rough = kind == 2 ? .010f : mixf(.055f, .006f, puddle);
    float k = kind == 2 ? .05f : mixf(.028f, .05f, puddle);
    mir = (k + (.92f - k) * powf(1 - sat(c), kind == 2 ? 4.4f : 4.6f)) * (kind == 2 ? 1 : WET * mixf(.62f, 1, puddle));
    float g1 = rnd(r), g2 = rnd(r) * 6.2832f;
    g1 = rough * sqrtf(-2 * logf(g1 + 1e-6f));
    rn = V(g1 * cosf(g2), 1, g1 * sinf(g2));
    if (kind == 2) {
      float f = sat(60 / (t + 1));
      rn.x += (fbm3(p.x * .35f, p.z * .35f, 1.7f, 3) - .5f) * .05f * (.4f + f), rn.z += (fbm3(p.x * .3f + 40, p.z * .3f, 5.7f, 3) - .5f) * .09f * (.4f + f);
    }
    rn = norm(rn);
  }
  if (mir > .012f && depth < 2) {
    v3 rd = sub(d, mul(rn, 2 * dot(d, rn)));
    if (dot(rd, n) < .002f) rd = norm(add(rd, mul(n, .01f - dot(rd, n))));
    float tt, ii;
    shade(add(p, mul(n, .02f)), rd, r, pix * 2, depth + 1, mul(thr, mir), a, &tt, &ii);
  }
}

static void shade(v3 o, v3 d, Rng *r, float pix, int depth, v3 thr, Acc *a, float *tout, float *idout) {
  if (fabsf(d.x) < 1e-6f) d.x = 1e-6f;
  if (fabsf(d.y) < 1e-6f) d.y = 1e-6f;
  if (fabsf(d.z) < 1e-6f) d.z = 1e-6f;
  float tg = d.y < 0 && o.y > 0 ? -o.y / d.y : 1e9f, far = fminf(tg, 9000);
  Hit h;
  FIRST = !depth;
  int got = trace(o, d, far, &h);
  FIRST = 0;
  if (!depth) SOLID = got && B[h.id].part >= MATTE;
  float t = got ? h.t : far;
  *tout = got || tg < 9000 ? t : 1e6f;
  // haze between the eye and the wall
  float dens = FOG / 3000, g = d.y / FOGH, base = dens * expf(-fmaxf(o.y, 0) / FOGH);
  float tau = fabsf(g) < 1e-5f ? base * t : base * (1 - expf(-clampf(g * t, -60, 60))) / g, tr = expf(-clampf(tau, 0, 60));
  if (depth < 2) {
    int n = depth ? 2 : 6;
    float j = rnd(r), tmax = fminf(t, 6500);
    for (int i = 0; i < n; i++) {
      float q0 = (float)i / n, q1 = (i + 1.f) / n, s0 = tmax * q0 * q0, s1 = tmax * q1 * q1, s = mixf(s0, s1, j);
      v3 p = add(o, mul(d, s));
      float y = fmaxf(p.y, 0), ds = dens * expf(-y / FOGH) * (s1 - s0);
      float ta = fabsf(g) < 1e-5f ? base * s : base * (1 - expf(-clampf(g * s, -60, 60))) / g, k = ds * expf(-clampf(ta, 0, 60));
      v3 off = DAY > 0 ? V(AIR_, AIG, AIB) : V(.016f, .030f, .050f);
      if (HOR > 0) off = mix3(off, V(SKR, SKG, SKB), sat(y / HOR));  // warm air stays low
      a->off = add(a->off, mulv(mul(off, k * AMB * 1.15f), thr));
      if (y < 260) lit(a, mapi(PMAP, p.x, p.z), mul(mapv(HAZE, p.x, p.z), k * HAZEK * expf(-y / 55)), thr);
    }
  }
  thr = mul(thr, tr);
  if (!got && tg >= 9000) {
    *idout = 0;
    if (depth) a->off = add(a->off, mulv(sky(d), thr));
    return;
  }
  v3 p = add(o, mul(d, t));
  if (got) {
    const Box *b = &B[h.id];
    static const float NX[] = {-1, 1, 0, 0, 0, 0}, NY[] = {0, 0, 0, 0, 1, -1}, NZ[] = {0, 0, -1, 1, 0, 0};
    v3 n = V(NX[h.face], NY[h.face], NZ[h.face]);
    *idout = h01(hash2(h.id * 7 + h.face, 99));
    Skin s;
    int wet = 0, kind = 0;
    if (h.face > 3) {
      float q = h2f(b->seed, 21);
      s = (Skin){mul(mix3(V(.17f, .19f, .20f), V(.30f, .29f, .27f), q), .8f + .35f * fbm3(p.x * .13f, p.z * .13f, b->seed % 97, 3)), V(0, 0, 0), 0, 0};
      float ex = fminf(fminf(p.x - b->x0, b->x1 - p.x), fminf(p.z - b->z0, b->z1 - p.z));
      if (b->style < ROOFBOX && ex < .45f) s.alb = mul(s.alb, 1.5f);
      if (b->style == PAINT || b->style == NEON || b->style == SHUTTER || b->style == TILE) {
        v3 k = V(b->gain, b->p0, b->p1);
        s.alb = b->style == NEON ? V(.25f, .25f, .26f) : mul(k, .85f + .25f * fbm3(p.x * 2, p.z * 2, 4, 3));
        if (b->style == NEON) s.emit = k;
        if (b->style == TILE && (frac(p.x / .6f) < .018f || frac(p.z / .6f) < .018f)) s.alb = mul(s.alb, .6f);
      }
      if (b->style == SIGN || b->style == SCREEN) s.alb = V(.06f, .06f, .07f);
      if (b->style == FLOOR) {
        float n1 = fbm3(p.x * 1.1f, p.z * 1.1f, 2.2f, 5), n2 = fbm3(p.x * 5, p.z * 5, 8.8f, 3);
        s.alb = mul(V(.20f, .205f, .21f), .62f + .42f * n1 + .22f * n2);
        float jx = fabsf(frac(p.x / 2.4f + .2f) - .5f) * 2.4f, jz = fabsf(frac(p.z / 2.4f + .35f) - .5f) * 2.4f;
        if (b->x1 - b->x0 > 50 && (jx < .012f || jz < .012f)) s.alb = mul(s.alb, .45f);
        if (ex < .03f) s.alb = mul(s.alb, 1.35f);
      }
      if (b->style == RAIL) {
        s.alb = V(.16f, .16f, .17f);
        float ac = b->x1 - b->x0 > b->z1 - b->z0 ? p.z - b->z0 : p.x - b->x0;
        if (frac(ac / 2.1f) < .08f) s.alb = V(.4f, .42f, .45f);
      }
      if (b->style == LATTICE || b->style == LAMP) s.alb = V(.2f, .2f, .2f);
      wet = WET > 0 && h.face == 4, kind = 3;
      if (b->style == FLOOR && b->y0 > 50) kind = 4;
    } else s = facade(b, h.face, p, d, t * pix);
    surface(p, n, s, b->part, wet, d, r, pix, t, depth, thr, a, kind);
    return;
  }
  int street, k = mapi(KIND, p.x, p.z);
  *idout = .5f;
  Skin s = ground(p, t * pix, &street);
  if (k == 2) s = (Skin){V(.012f, .02f, .026f), V(0, 0, 0), 0, 0};
  if (k == 3) s.alb = V(.05f, .07f, .05f);
  surface(p, V(0, 1, 0), s, mapi(PMAP, p.x, p.z), k == 2 || WET > 0, d, r, pix, t, depth, thr, a, k == 2 ? 2 : 1);
}

// ---------------------------------------------------------------- files and camera

static void load(void) {
  FILE *f = fopen(TOWN, "rb");
  int n[8];
  if (!f || fread(n, 4, 8, f) != 8) {
    fprintf(stderr, "no town: %s\n", TOWN);
    exit(1);
  }
  NB = n[0], NXS = n[1], NZS = n[2], MW = n[3], MH = n[4], NT = n[5];
  float m[3];
  size_t ok = fread(m, 4, 3, f);
  MX0 = m[0], MZ0 = m[1], MRES = m[2];
  B = malloc(sizeof(Box) * NB), XS = malloc(8UL * NXS), ZS = malloc(8UL * NZS);
  size_t c = (size_t)MW * MH;
  LAMPS = malloc(12 * c), HAZE = malloc(12 * c), PMAP = malloc(c), KIND = malloc(c), T = calloc(NT + 1, sizeof(Tex));
  ok += fread(B, sizeof(Box), NB, f) + fread(XS, 8, NXS, f) + fread(ZS, 8, NZS, f) + fread(LAMPS, 12, c, f) + fread(HAZE, 12, c, f) + fread(PMAP, 1, c, f) + fread(KIND, 1, c, f);
  for (int i = 0; i < NT; i++) {
    int q[2];
    ok += fread(q, 4, 2, f);
    T[i].w = q[0], T[i].h = q[1], T[i].p = malloc(4UL * q[0] * q[1]);
    ok += fread(T[i].p, 4, (size_t)q[0] * q[1], f);
  }
  fclose(f);
  if (!ok) exit(1);
  for (int i = 0; i < 256; i++) {
    float s = i / 255.f;
    LUT[i] = s <= .04045f ? s / 12.92f : powf((s + .055f) / 1.055f, 2.4f);
  }
}

static v3 RT, UP, FW;
static float FOC;
static void camera(void) {
  float y = YAW * (float)M_PI / 180, p = PITCH * (float)M_PI / 180, q = ROLL * (float)M_PI / 180;
  FW = V(sinf(y) * cosf(p), -sinf(p), cosf(y) * cosf(p));
  v3 r = V(cosf(y), 0, -sinf(y)), u = cross(FW, r);
  RT = add(mul(r, cosf(q)), mul(u, sinf(q))), UP = sub(mul(u, cosf(q)), mul(r, sinf(q)));
  FOC = W / 2.f / tanf(HFOV * (float)M_PI / 360);
  float a = MAZ * (float)M_PI / 180 + y, e = MEL * (float)M_PI / 180;
  MD = V(sinf(a) * cosf(e), sinf(e), cosf(a) * cosf(e));
}

int main(int n, char **v) {
  int probe = 0;
  for (int i = 1; i < n; i++) {
    char *e = strchr(v[i], '=');
    if (!e) continue;
    *e = 0;
    if (!strcmp(v[i], "town")) strncpy(TOWN, e + 1, 255);
    else if (!strcmp(v[i], "out")) strncpy(OUT, e + 1, 255);
    else if (!strcmp(v[i], "cast")) strncpy(CASTF, e + 1, 255);
    else if (!strcmp(v[i], "bulbs")) strncpy(BULBF, e + 1, 255);
    else if (!strcmp(v[i], "w")) W = atoi(e + 1);
    else if (!strcmp(v[i], "h")) H = atoi(e + 1);
    else if (!strcmp(v[i], "spp")) SPP = atoi(e + 1);
    else if (!strcmp(v[i], "probe")) probe = 1;
    else {
      int ok = 0;
      for (size_t k = 0; k < sizeof KEYS / sizeof *KEYS; k++)
        if (!strcasecmp(KEYS[k].n, v[i])) *KEYS[k].v = atof(e + 1), ok = 1;
      if (!ok) fprintf(stderr, "unknown setting %s\n", v[i]);
    }
  }
  camera();
  load();
  casters();
  int kept = 0;
  for (int i = 0; i < NB; i++)
    if (B[i].part >= FROM && B[i].part <= UPTO) B[kept++] = B[i];
  NB = kept;
  grid();
  if (probe) {  // points of the city as points of the picture: x y z in, x y depth seen out
    v3 p;
    while (scanf("%f %f %f", &p.x, &p.y, &p.z) == 3) {
      v3 q = sub(p, V(CX, CY, CZ));
      float z = dot(q, FW), l = len(q);
      Hit h;
      v3 d = mul(q, 1 / l);
      if (fabsf(d.x) < 1e-6f) d.x = 1e-6f;
      if (fabsf(d.y) < 1e-6f) d.y = 1e-6f;
      if (fabsf(d.z) < 1e-6f) d.z = 1e-6f;
      int hid = z > 0 && trace(V(CX, CY, CZ), d, l - .5f, &h);
      printf("%.2f %.2f %.2f %d\n", W / 2.f + (dot(q, RT) / z + SHX) * FOC, H / 2.f - (dot(q, UP) / z + SHY) * FOC, z, z > 0 && !hid);
    }
    return 0;
  }
  int lw = (W + 3) / 4, lh = (H + 3) / 4;
  float *img = calloc((size_t)W * H * 12, 4), *part = calloc((size_t)lw * lh * PARTS, 4);
  int side = (int)ceilf(sqrtf(SPP));
  float pix = 1 / FOC;
#pragma omp parallel for schedule(dynamic, 1)
  for (int jj = 0; jj < lh; jj++)  // rows of 4, so two workers never touch the same small pixel
    for (int j = jj * 4; j < jj * 4 + 4 && j < H; j++)
      for (int i = 0; i < W; i++) {
        Rng r = {((uint64_t)hash2(i, j) << 32) ^ hash2(j + 77 + (int)SEED * 131, i) ^ 0x9e3779b97f4a7c15ull};
        rnd(&r);
        float *o = img + 12 * ((size_t)j * W + i), *pw = part + PARTS * ((size_t)jj * lw + i / 4), seen = 0, ids = 0, id2 = 0, dep = 0;
        for (int s = 0; s < SPP; s++) {
          Acc a;
          memset(&a, 0, sizeof a);
          float jx = (s % side + rnd(&r)) / side, jy = (s / side + rnd(&r)) / ((SPP + side - 1) / side);
          // a slightly soft pixel, like film
          jx = .5f + (jx - .5f) * 1.25f, jy = .5f + (jy - .5f) * 1.25f;
          v3 d = add(FW, add(mul(RT, (i + jx - W / 2.f) / FOC - SHX), mul(UP, (H / 2.f - j - jy) / FOC - SHY)));
          v3 e = V(CX, CY, CZ);
          if (LENS > 0) {
            float q = 6.2832f * rnd(&r), k = LENS * sqrtf(rnd(&r));
            v3 f = add(e, mul(d, FOCUS));
            e = add(e, add(mul(RT, k * cosf(q)), mul(UP, k * sinf(q))));
            d = sub(f, e);
          }
          d = norm(d);
          float t, id;
          shade(add(e, mul(d, NEAR)), d, &r, pix, 0, V(1, 1, 1), &a, &t, &id);
          // one very bright sample must not become a white dot
          if (MATTE > 0 && !SOLID) memset(&a, 0, sizeof a), t = 1e6f, id = 0;
          float l = lum(a.on), cap = l > 9 ? 9 / l : 1;
          a.on = mul(a.on, cap);
          o[0] += a.off.x, o[1] += a.off.y, o[2] += a.off.z, o[3] += a.on.x, o[4] += a.on.y, o[5] += a.on.z;
          o[6] += a.lamp.x, o[7] += a.lamp.y, o[8] += a.lamp.z;
          seen += t < 1e5f, ids += id, id2 += id * id, dep += fminf(t, 9000);
          for (int k = 0; k < PARTS; k++) pw[k] += a.w[k];
        }
        for (int k = 0; k < 9; k++) o[k] *= EXPO / SPP;
        o[9] = seen / SPP, o[10] = ids / SPP, o[11] = dep / SPP;
      }
  char fn[300];
  snprintf(fn, 300, "%s.f32", OUT);
  FILE *f = fopen(fn, "wb");
  int hd[4] = {W, H, lw, lh};
  fwrite(hd, 4, 4, f);
  fwrite(img, 48, (size_t)W * H, f);
  fwrite(part, 4 * PARTS, (size_t)lw * lh, f);
  fclose(f);
  return 0;
}
