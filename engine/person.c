// The one with the lamp.
//
// The body is a handful of rounded shapes. The coat is a sheet of 6,000 points
// held together by threads and pushed by the wind. The hair is a few dozen
// locks. What comes out is not a picture yet: for every point of the frame it
// says how far away the surface is, which way it faces and what it is made of.
// person.py paints that flat, like a drawing.
//
//   ./person pose.txt w=640 h=1080 frames=24 out=stand
#include "vec.h"

enum { AIR, COAT, LINING, HAIR, SKIN, TROUSER, BOOT, STRAP, METAL, GLASS, SHIRT, SCARF };

// ---------------------------------------------------------------- pose

static v3 HEAD, NECK, CHEST, WAIST, HIPL, HIPR, KNEEL, KNEER, ANKL, ANKR, TOEL, TOER, SHL, SHR, ELL, ELR, HAL, HAR, LAMPC, CAM, LOOK, WIND, FACE, BAG;
static float COATLEN = .60f, FLARE = .235f, FPS = 12, SCALE = 1, HAIRWIND = 1, GUST = 1, LAMPON = 1, HOOD = 0, SETTLE = 3, SEED = 1, SLIT = .22f, HASBAG = 1, HASSCARF = 1, SCARFLEN = .80f, HEADK = 1.07f, BELT = 1, FOV = 18, SITY = -9, WALK = 0;
static int W = 640, H = 1080, FRAMES = 1;
#define J(n) {#n, &n}
static struct {
  const char *n;
  v3 *v;
} JOINTS[] = {J(HEAD), J(NECK), J(CHEST), J(WAIST), J(HIPL), J(HIPR), J(KNEEL), J(KNEER), J(ANKL), J(ANKR), J(TOEL), J(TOER), J(SHL), J(SHR), J(ELL), J(ELR), J(HAL), J(HAR), J(LAMPC), J(CAM), J(LOOK), J(WIND), J(FACE), J(BAG)};
static struct {
  const char *n;
  float *v;
} NUMS[] = {J(COATLEN), J(FLARE), J(FPS), J(HAIRWIND), J(GUST), J(LAMPON), J(HOOD), J(SETTLE), J(SEED), J(SLIT), J(HASBAG), J(HASSCARF), J(SCARFLEN), J(HEADK), J(BELT), J(FOV), J(SITY), J(WALK)};

// ---------------------------------------------------------------- shapes

IL float cap(v3 p, v3 a, v3 b, float ra, float rb) {
  v3 pa = sub(p, a), ba = sub(b, a);
  float t = sat(dot(pa, ba) / dot(ba, ba));
  return len(sub(pa, mul(ba, t))) - mixf(ra, rb, t);
}
IL float ell(v3 p, v3 r) {
  float k0 = len(V(p.x / r.x, p.y / r.y, p.z / r.z)), k1 = len(V(p.x / (r.x * r.x), p.y / (r.y * r.y), p.z / (r.z * r.z)));
  return k0 * (k0 - 1) / (k1 + 1e-6f);
}
IL float smin(float a, float b, float k) {
  float h = fmaxf(k - fabsf(a - b), 0) / k;
  return fminf(a, b) - h * h * k * .25f;
}
IL float box3(v3 p, v3 b, float r) {
  v3 q = V(fabsf(p.x) - b.x + r, fabsf(p.y) - b.y + r, fabsf(p.z) - b.z + r);
  v3 m = V(fmaxf(q.x, 0), fmaxf(q.y, 0), fmaxf(q.z, 0));
  return len(m) + fminf(fmaxf(q.x, fmaxf(q.y, q.z)), 0) - r;
}

typedef struct {
  v3 o, x, y, z;
} Frame;
IL v3 into(const Frame *f, v3 p) {
  p = sub(p, f->o);
  return V(dot(p, f->x), dot(p, f->y), dot(p, f->z));
}
static Frame TR, HD;  // chest and head

#define LOCKS 74
#define SEG 5
typedef struct {
  v3 p[SEG + 1];
  float r[SEG + 1];
  v3 mid;
  float rad;
} Lock;
static Lock LK[LOCKS];
static int NLK;

// Locks of hair: a root on the skull, a tip somewhere down and out, and the wind.
static void comb(float t) {
  NLK = 0;
  static const float set[][6] = {
      // around (0 = back of the head, + = right), height, length, thickness, how far it lifts, how much the wind takes it
      {0, 78, .105f, .034f, .55f, .5f}, {-35, 74, .115f, .034f, .60f, .6f}, {38, 72, .110f, .034f, .55f, .5f}, {-75, 66, .120f, .033f, .60f, .8f}, {80, 62, .110f, .032f, .50f, .5f}, {150, 66, .12f, .034f, .5f, .6f}, {-140, 66, .12f, .034f, .5f, .8f},
      {-12, 58, .125f, .036f, .34f, .6f}, {16, 55, .125f, .036f, .32f, .5f}, {-44, 52, .130f, .035f, .42f, .8f}, {46, 50, .125f, .035f, .38f, .6f}, {-78, 46, .130f, .033f, .52f, 1.0f}, {82, 44, .115f, .032f, .44f, .6f}, {-108, 46, .13f, .032f, .5f, 1}, {112, 44, .12f, .03f, .4f, .6f},
      {-2, 34, .125f, .036f, .22f, .7f}, {-27, 33, .128f, .035f, .28f, .8f}, {26, 32, .125f, .035f, .26f, .6f}, {-55, 28, .130f, .034f, .40f, 1.0f}, {54, 28, .120f, .033f, .34f, .7f}, {-82, 24, .125f, .030f, .50f, 1.2f}, {84, 22, .105f, .029f, .40f, .7f}, {-104, 20, .12f, .027f, .5f, 1.3f}, {106, 20, .10f, .026f, .38f, .7f},
      {-14, 10, .112f, .032f, .20f, .8f}, {12, 9, .110f, .032f, .18f, .7f}, {-38, 8, .118f, .031f, .30f, 1.0f}, {38, 7, .108f, .031f, .24f, .8f}, {-62, 4, .118f, .028f, .44f, 1.2f}, {62, 3, .100f, .028f, .32f, .8f}, {-84, 0, .110f, .024f, .5f, 1.4f}, {84, -1, .088f, .023f, .34f, .8f},
      {-4, -14, .085f, .026f, .16f, .9f}, {-24, -14, .090f, .026f, .24f, 1.0f}, {20, -15, .082f, .026f, .18f, .8f}, {-46, -15, .092f, .024f, .36f, 1.2f}, {42, -16, .078f, .024f, .24f, .8f}, {-66, -16, .085f, .020f, .44f, 1.4f},
      {-10, -32, .058f, .018f, .16f, 1.0f}, {8, -32, .056f, .018f, .14f, .9f}, {-28, -30, .062f, .018f, .26f, 1.1f}, {26, -31, .054f, .017f, .18f, .9f},
      {-20, 86, .085f, .017f, 1.05f, 1.1f}, {30, 80, .075f, .016f, .95f, .9f}, {-60, 72, .090f, .016f, .95f, 1.3f}, {5, 70, .07f, .014f, .8f, 1},
  };
  v3 w = V(dot(WIND, HD.x), dot(WIND, HD.y), dot(WIND, HD.z));
  w = mul(w, .030f * HAIRWIND);
  int n = sizeof set / sizeof *set;
  for (int i = 0; i < n && i < LOCKS; i++) {
    float a = set[i][0] * (float)M_PI / 180, e = set[i][1] * (float)M_PI / 180, L = set[i][2] * 1.05f, r0 = set[i][3] * .88f, lift = set[i][4], flex = set[i][5];
    v3 nrm = V(sinf(a) * cosf(e), sinf(e), -cosf(a) * cosf(e));
    v3 root = V(nrm.x * .074f, nrm.y * .098f + .004f, nrm.z * .090f);
    v3 down = V(0, -1, 0);
    down = norm(sub(down, mul(nrm, dot(down, nrm) * .85f)));
    if (set[i][1] > 60) down = norm(add(mul(down, .55f), V(.45f * sinf(a) + (h01(hash2(i, 5)) - .5f) * .7f, 0, -.5f * cosf(a))));
    float ph = h01(hash2(i, 3)) * 6.28f, f1 = 1 + (int)(h01(hash2(i, 4)) * 1.99f);
    // whole turns per loop, so the last frame meets the first
    float loop = FRAMES > 1 ? 6.28318f * t / (FRAMES / FPS) : 0;
    float sway = (.62f + .38f * sinf(loop * f1 + ph)) * flex, flick = .30f * sinf(loop * (f1 + 2) + ph * 1.7f) * flex;
    v3 blow = mul(w, sway);
    blow.y += .30f * flick * len(w);
    v3 c = add(root, add(mul(nrm, L * (.30f + .34f * lift)), mul(down, L * .34f)));
    v3 tip = add(root, add(mul(nrm, L * (.06f + .52f * lift)), add(mul(down, L * .92f), mul(blow, L * 7.0f))));
    tip = add(tip, V((h01(hash2(i, 7)) - .5f) * .022f, (h01(hash2(i, 8)) - .5f) * .02f, 0));
    c = add(c, mul(blow, L * 1.5f));
    Lock *k = &LK[NLK++];
    v3 lo = V(9, 9, 9), hi = V(-9, -9, -9);
    for (int s = 0; s <= SEG; s++) {
      float q = (float)s / SEG;
      v3 p = add(mul(root, (1 - q) * (1 - q)), add(mul(c, 2 * q * (1 - q)), mul(tip, q * q)));
      p = mul(p, HEADK);
      p = add(HD.o, add(mul(HD.x, p.x), add(mul(HD.y, p.y), mul(HD.z, p.z))));
      k->p[s] = p, k->r[s] = HEADK * r0 * powf(1 - q * .985f, .80f) * (s ? 1 : .8f);
      lo = V(fminf(lo.x, p.x), fminf(lo.y, p.y), fminf(lo.z, p.z)), hi = V(fmaxf(hi.x, p.x), fmaxf(hi.y, p.y), fmaxf(hi.z, p.z));
    }
    k->mid = mul(add(lo, hi), .5f), k->rad = len(sub(hi, lo)) * .5f + r0;
  }
}

IL float torso(v3 q) {  // in the chest's own frame: x right, y up, z where he faces
  float a = ell(sub(q, V(0, .035f, .004f)), V(.158f, .205f, .108f)), b = ell(sub(q, V(0, -.20f, 0)), V(.122f, .19f, .092f));
  float d = smin(a, b, .10f);
  d = smin(d, cap(q, V(-.135f, .128f, 0), V(.135f, .128f, 0), .058f, .058f), .07f);
  d = smin(d, cap(q, V(-.07f, .165f, 0), V(.07f, .165f, 0), .046f, .046f), .06f);
  return d;
}

IL float wrinkle(v3 p, float k) {
  float n = fbm3(p.x * 9 + 3, p.y * 5.5f, p.z * 9, 3) - .5f;
  return k * n;
}

static float CLOTHY = 0;

static float map(v3 p, int *m) {
  float best = 1e9f;
  *m = AIR;
#define PUT(e, mat) { float d_ = (e); if (d_ < best) best = d_, *m = mat; }
  v3 q = into(&TR, p);
  float body = 1e9f;
  if (len(q) < .75f) {
    // folds across the back, pulled from the shoulders toward the waist
    float pull = sinf(q.x * 46 + q.y * 30 + 1.3f) * .5f + sinf(q.x * -52 + q.y * 24) * .5f;
    float t0 = torso(q);
    float t = t0 - .012f - .0035f * pull * sat(1 - fabsf(q.y + .06f) * 5) + wrinkle(p, .014f);
    float tb = t;
    // arms belong to the coat
    v3 *a[2][3] = {{&SHL, &ELL, &HAL}, {&SHR, &ELR, &HAR}};
    for (int s = 0; s < 2; s++) {
      v3 sh = *a[s][0], el = *a[s][1], ha = *a[s][2];
      v3 wr = add(ha, mul(norm(sub(el, ha)), .055f));
      float u = cap(p, sh, el, .060f, .050f), f = cap(p, el, wr, .051f, .045f);
      float arm = smin(u, f, .03f);
      float along = dot(sub(p, el), norm(sub(ha, el)));
      arm += .0045f * sinf(along * 95) * expf(-along * along * 90) + wrinkle(add(p, V(5, 0, 0)), .016f);
      t = smin(t, arm, .035f);
      float cuff = cap(p, add(wr, mul(norm(sub(el, ha)), .02f)), wr, .049f, .050f);
      t = fminf(t, cuff);
      PUT(smin(cap(p, wr, add(ha, mul(norm(sub(ha, el)), .012f)), .026f, .030f), cap(p, ha, add(ha, V(0, -.045f, .012f)), .026f, .018f), .02f), SKIN);
    }
    body = t0;
    PUT(t, COAT);
    if (HASBAG > 0) {
      v3 sn = norm(V(.62f, .78f, 0));
      float band = fmaxf(fabsf(dot(q, sn) - .012f) - .017f, tb - .008f);
      if (q.y > -.30f) PUT(band * .8f, STRAP);
    }
    if (BELT > 0) PUT(fmaxf(fabsf(q.y + .245f) - .021f, tb - .009f) * .8f, STRAP);
  } else PUT(len(q) - .70f, AIR);
  // collar, standing up against the wind
  v3 cn = into(&TR, p);
  cn.y -= .175f;
  if (fabsf(cn.y) < .2f && fabsf(cn.x) < .25f) {
    float yy = clampf(cn.y, 0, .098f), rr = .083f + yy * .20f + .012f * sinf(atan2f(cn.x, -cn.z) * 3);
    float rad = sqrtf(cn.x * cn.x + (cn.z - .004f) * (cn.z - .004f) * 1.12f);
    float tall = .092f + .016f * cosf(atan2f(cn.x, -cn.z));
    float d = fmaxf(fabsf(rad - rr) - .0065f, fmaxf(cn.y - tall, -cn.y - .03f));
    PUT(d * .75f, COAT);
  }
  PUT(cap(p, NECK, HEAD, .047f, .046f), SKIN);
  v3 h = into(&HD, p);
  if (len(h) < .38f) {
    h = mul(h, 1 / HEADK);
    PUT(ell(h, V(.076f, .103f, .092f)) * HEADK, HAIR);
    float face = ell(sub(h, V(0, -.030f, .030f)), V(.060f, .076f, .066f));  // jaw and cheeks
    face = smin(face, ell(sub(h, V(0, -.086f, .066f)), V(.026f, .020f, .024f)), .025f);
    face = smin(face, cap(h, V(0, .002f, .088f), V(0, -.030f, .106f), .007f, .011f), .014f);
    face = smin(face, ell(sub(h, V(0, -.056f, .090f)), V(.022f, .012f, .012f)), .010f);
    PUT(face * HEADK, SKIN);
    float ear = fminf(ell(sub(h, V(-.077f, -.018f, .006f)), V(.012f, .027f, .018f)), ell(sub(h, V(.077f, -.018f, .006f)), V(.012f, .027f, .018f)));
    PUT(ear * HEADK, SKIN);
    float hair = 1e9f;
    for (int i = 0; i < NLK; i++) {
      Lock *k = &LK[i];
      float far = len(sub(p, k->mid)) - k->rad;
      if (far > hair + .02f || far > best + .03f) continue;
      float d = 1e9f;
      for (int s = 0; s < SEG; s++) d = fminf(d, cap(p, k->p[s], k->p[s + 1], k->r[s], k->r[s + 1]));
      hair = smin(hair, d, .0035f);
    }
    PUT(hair, HAIR);
  } else PUT(len(h) - .30f, AIR);
  if (HASSCARF > 0 && fabsf(cn.x) < .3f && fabsf(cn.y) < .3f) {
    float a = atan2f(cn.x, -cn.z), rad = sqrtf(cn.x * cn.x + (cn.z - .006f) * (cn.z - .006f) * 1.1f);
    float soft = .0035f * sinf(a * 3 + cn.y * 46) + .0014f * sinf(a * 8 - cn.y * 60);
    float y1 = cn.y - .036f - .020f * sinf(a + .6f), y2 = cn.y - .076f + .022f * sinf(a - .5f);
    float r1 = sqrtf((rad - .098f) * (rad - .098f) + y1 * y1 * .62f) - .030f - soft, r2 = sqrtf((rad - .088f) * (rad - .088f) + y2 * y2 * .70f) - .027f + soft;
    PUT(smin(r1, r2, .006f) * .85f, SCARF);
    v3 kn = sub(cn, V(-.082f, .035f, -.060f));
    PUT(ell(kn, V(.034f, .040f, .034f)) - .003f, SCARF);
  }
  // legs
  if (p.y < 1.15f || SITY > 0) {
    v3 *L[2][4] = {{&HIPL, &KNEEL, &ANKL, &TOEL}, {&HIPR, &KNEER, &ANKR, &TOER}};
    for (int s = 0; s < 2; s++) {
      v3 a = *L[s][0], b = *L[s][1], c = *L[s][2], t = *L[s][3];
      float leg = smin(cap(p, a, b, .078f, .056f), cap(p, b, c, .056f, .044f), .02f);
      float al = dot(sub(p, b), norm(sub(c, b)));
      leg += .004f * sinf(al * 80) * expf(-al * al * 60) + .005f * sinf((al - .3f) * 90) * sat((al - .22f) * 6) + wrinkle(p, .010f);
      PUT(leg, TROUSER);
      v3 up = norm(sub(b, c));
      float boot = cap(p, add(c, mul(up, .15f)), add(c, V(0, -.02f, 0)), .067f, .058f);
      v3 heel = add(c, V(0, -.052f, 0));
      v3 fd = norm(V(t.x - c.x, 0, t.z - c.z));
      boot = smin(boot, cap(p, add(heel, mul(fd, -.022f)), add(heel, mul(fd, .15f)), .046f, .038f), .035f);
      boot = fmaxf(boot, heel.y - .034f - p.y);
      PUT(boot, BOOT);
      float sole = fmaxf(cap(p, add(heel, mul(fd, -.026f)), add(heel, mul(fd, .155f)), .051f, .044f), fabsf(p.y - (heel.y - .026f)) - .010f);
      PUT(sole, STRAP);
    }
    v3 mid = mul(add(HIPL, HIPR), .5f);
    PUT(cap(p, add(mid, V(-.05f, .03f, 0)), add(mid, V(.05f, .03f, 0)), .10f, .10f), TROUSER);
  }
  if (HASBAG > 0) {
    v3 b = sub(p, BAG);
    float c = cosf(.12f), s = sinf(.12f);
    b = V(b.x * c - b.y * s, b.x * s + b.y * c, b.z);
    PUT(box3(b, V(.105f, .078f, .038f), .018f), STRAP);
    PUT(box3(sub(b, V(0, .018f, -.030f)), V(.108f, .058f, .014f), .01f), STRAP);
    PUT(box3(sub(b, V(.0f, -.022f, -.046f)), V(.012f, .014f, .004f), .002f), METAL);
  }
  // the lamp: a cage, a glass, a handle
  if (LAMPC.y > -5) {
    v3 l = sub(p, LAMPC);
    if (len(l) < .3f) {
      float r = sqrtf(l.x * l.x + l.z * l.z);
      float glass = fmaxf(r - .036f, fabsf(l.y) - .050f), base = fmaxf(r - .046f, fabsf(l.y + .066f) - .016f), lid = fmaxf(r - .044f + .5f * fmaxf(l.y - .06f, 0), fabsf(l.y - .068f) - .016f);
      PUT(glass, GLASS);
      PUT(fminf(base, lid), METAL);
      float a = atan2f(l.z, l.x), k = roundf(a / 1.5708f) * 1.5708f;
      PUT(fmaxf(sqrtf((l.x - .042f * cosf(k)) * (l.x - .042f * cosf(k)) + (l.z - .042f * sinf(k)) * (l.z - .042f * sinf(k))) - .0035f, fabsf(l.y) - .06f), METAL);
      float hx = l.x, hy = l.y - .084f;
      float arc = hy > 0 ? fabsf(sqrtf(hx * hx + hy * hy * .55f) - .042f) : fabsf(fabsf(hx) - .042f) + fmaxf(-hy - .02f, 0);
      PUT(sqrtf(arc * arc + l.z * l.z) - .0038f, METAL);
    } else PUT(len(l) - .25f, AIR);
  }
  (void)body;
  return best;
}

// ---------------------------------------------------------------- cloth: the coat below the belt, and the end of the scarf

#define NU 112
#define NV 60
#define MU 11
#define MV 64
typedef struct {
  int nu, nv, slit, mid;  // the slit up the back runs between columns mid and mid + 1
  float rv, drag, *rh;
  v3 *p, *q, *n;
} Sheet;
static v3 P1[3][NU * NV], P2[3][MU * MV];
static float RH1[NV], RH2[MV];
static Sheet SH[2] = {{NU, NV, 0, NU / 2 - 1, 0, 3.4f, RH1, P1[0], P1[1], P1[2]}, {MU, MV, 9999, -9, 0, 3.0f, RH2, P2[0], P2[1], P2[2]}};
#define ID(s, i, j) ((j) * (s)->nu + (i))

static float bodyd(v3 p) {  // a simple body for the cloth to rest on
  float d = 1e9f;
  v3 *L[2][3] = {{&HIPL, &KNEEL, &ANKL}, {&HIPR, &KNEER, &ANKR}};
  for (int s = 0; s < 2; s++) d = fminf(d, fminf(cap(p, *L[s][0], *L[s][1], .083f, .062f), cap(p, *L[s][1], *L[s][2], .062f, .056f)));
  v3 mid = mul(add(HIPL, HIPR), .5f);
  d = smin(d, cap(p, add(mid, V(-.05f, .04f, 0)), add(mid, V(.05f, .04f, 0)), .108f, .108f), .05f);
  if (HASBAG > 0) d = fminf(d, box3(sub(p, BAG), V(.10f, .075f, .036f), .02f));
  v3 q = into(&TR, p);
  if (len(q) < .5f) d = fminf(d, torso(q) - .02f);
  d = fminf(d, len(sub(p, HEAD)) - .125f);
  d = fminf(d, fminf(cap(p, SHL, ELL, .066f, .055f), cap(p, ELL, HAL, .055f, .05f)));
  return d;
}

static void hang(void) {
  Frame f = TR;
  Sheet *s = &SH[0];
  s->slit = (int)(NV * SLIT);
  for (int j = 0; j < NV; j++) {
    float y = (float)j / (NV - 1) * COATLEN;
    for (int i = 0; i < NU; i++) {
      float a = ((i + .5f) / NU - .5f) * 2 * (float)M_PI * .93f, k = 1 + .10f * sinf(a * 9 + 1) * sat(y * 6);
      float rx = (.139f + FLARE * y) * k, rz = (.107f + FLARE * y) * k;
      v3 q = V(sinf(a) * rx, -.245f - y, -cosf(a) * rz);
      s->p[ID(s, i, j)] = s->q[ID(s, i, j)] = add(f.o, add(mul(f.x, q.x), add(mul(f.y, q.y), mul(f.z, q.z))));
    }
    s->rh[j] = 2 * (float)M_PI * .93f * (.124f + FLARE * y) / NU * 1.06f;
  }
  s->rv = COATLEN / (NV - 1);
  s = &SH[1];
  s->rv = SCARFLEN / (MV - 1);
  for (int j = 0; j < MV; j++) {
    s->rh[j] = .148f / (MU - 1) * (.42f + .58f * sat(j / 9.f));
    for (int i = 0; i < MU; i++) {
      v3 q = V(-.095f - j * s->rv * .9f, .175f + .050f + (i - (MU - 1) / 2.f) * s->rh[j] * .8f - j * s->rv * .25f, -.075f - .012f * sinf(i * 1.9f));
      s->p[ID(s, i, j)] = s->q[ID(s, i, j)] = add(f.o, add(mul(f.x, q.x), add(mul(f.y, q.y), mul(f.z, q.z))));
    }
  }
}

static float gust(float t, v3 p) { return .72f + .55f * GUST * (fbm3(p.x * 1.2f + t * 2.3f, p.y * 1.1f, t * 1.15f + SEED * 9, 3) - .32f) * 2; }

static void normals(Sheet *s) {
#pragma omp parallel for
  for (int j = 0; j < s->nv; j++)
    for (int i = 0; i < s->nu; i++) {
      v3 a = s->p[ID(s, i ? i - 1 : 0, j)], b = s->p[ID(s, i < s->nu - 1 ? i + 1 : i, j)], c = s->p[ID(s, i, j ? j - 1 : 0)], d = s->p[ID(s, i, j < s->nv - 1 ? j + 1 : j)];
      v3 n = cross(sub(b, a), sub(d, c));
      float l = len(n);
      s->n[ID(s, i, j)] = l > 1e-9f ? mul(n, 1 / l) : V(0, 0, -1);
    }
}

IL void tie(v3 *P, int a, int b, float rest, float k, int fixa) {
  v3 d = sub(P[b], P[a]);
  float l = len(d);
  if (l < 1e-9f) return;
  v3 c = mul(d, k * (l - rest) / (l * (fixa ? 1 : 2)));
  if (!fixa) P[a] = add(P[a], c);
  P[b] = sub(P[b], c);
}

static void step(Sheet *s, float dt, float t) {
  normals(s);
  v3 *P = s->p, *Q = s->q;
  int nu = s->nu, nv = s->nv;
#pragma omp parallel for
  for (int k = nu; k < nu * nv; k++) {
    v3 v = mul(sub(P[k], Q[k]), 1 / dt);
    v3 air = mul(WIND, gust(t, P[k]));
    float fl = s == &SH[1] ? 3.4f : 1.3f;  // the air also rolls up and down
    air.y += fl * GUST * 2 * (fbm3(P[k].x * 2.1f + t * 5.2f, P[k].y * 1.5f + 9, t * 1.7f + SEED * 5, 2) - .5f);
    air.z += fl * GUST * 2 * (fbm3(P[k].x * 1.8f + t * 4.7f + 31, P[k].y * 1.5f, t * 1.4f + SEED * 3, 2) - .5f);
    v3 w = sub(air, v);
    v3 a = add(V(0, -9.81f, 0), mul(s->n[k], s->drag * dot(w, s->n[k])));
    if (s == &SH[1]) a = add(a, add(mul(w, 2.6f), V(0, 4.6f, 0)));  // wool is light
    v = mul(add(v, mul(a, dt)), .9965f);
    float q = len(v);
    if (q > 7) v = mul(v, 7 / q);
    Q[k] = P[k];
    P[k] = add(P[k], mul(v, dt));
  }
#define CUT(i, n, j) ((i) <= s->mid && (i) + (n) > s->mid && (j) > s->slit)
  for (int it = 0; it < 16; it++) {
    for (int j = 1; j < nv; j++)
      for (int i = 0; i < nu; i++) tie(P, ID(s, i, j - 1), ID(s, i, j), s->rv, 1, j == 1);
    for (int j = 1; j < nv; j++)
      for (int i = 0; i + 1 < nu; i++)
        if (!CUT(i, 1, j)) tie(P, ID(s, i, j), ID(s, i + 1, j), s->rh[j], .95f, 0);
    for (int j = 1; j < nv; j++)
      for (int i = 0; i + 1 < nu; i++)
        if (!CUT(i, 1, j)) {
          float g = sqrtf(s->rv * s->rv + s->rh[j] * s->rh[j]);
          tie(P, ID(s, i, j - 1), ID(s, i + 1, j), g, .35f, j == 1), tie(P, ID(s, i + 1, j - 1), ID(s, i, j), g, .35f, j == 1);
        }
    for (int j = 1; j < nv; j++)  // stiff cloth does not crumple
      for (int i = 0; i + 4 < nu; i++)
        if (!CUT(i, 4, j)) {
          float r = 4 * s->rh[j] * (s == SH ? .80f : .93f);
          if (len(sub(P[ID(s, i + 4, j)], P[ID(s, i, j)])) < r) tie(P, ID(s, i, j), ID(s, i + 4, j), r, .22f, 0);
        }
    for (int j = 5; j < nv; j++)
      for (int i = 0; i < nu; i++)
        if (len(sub(P[ID(s, i, j)], P[ID(s, i, j - 4)])) < 4 * s->rv * .90f) tie(P, ID(s, i, j - 4), ID(s, i, j), 4 * s->rv * .90f, .25f, j - 4 == 0);
    if (it % 3 == 0) {
#pragma omp parallel for
      for (int k = nu; k < nu * nv; k++) {
        float d = bodyd(P[k]) - .010f;
        if (d < 0) {
          float e = .004f, c = d + .010f;
          v3 g = V(bodyd(add(P[k], V(e, 0, 0))) - c + 1e-7f, bodyd(add(P[k], V(0, e, 0))) - c, bodyd(add(P[k], V(0, 0, e))) - c);
          P[k] = sub(P[k], mul(norm(g), d));
        }
        if (SITY > -5 && P[k].y < SITY + .012f) P[k].y = SITY + .012f;
      }
    }
  }
}

// ---------------------------------------------------------------- frame

typedef struct {
  float z;
  v3 n;
  float m, s;
} Px;

static v3 Rt, Up, Fw;
static float Foc;

static void raster(Px *g, int w, int h, const Sheet *s, int front, int behind) {
  const v3 *X = s->p, *M = s->n;
  for (int j = 0; j + 1 < s->nv; j++)
    for (int i = 0; i + 1 < s->nu; i++) {
      if (i == s->mid && j >= s->slit) continue;
      int q[4] = {ID(s, i, j), ID(s, i + 1, j), ID(s, i, j + 1), ID(s, i + 1, j + 1)};
      for (int t = 0; t < 2; t++) {
        int k[3] = {q[t ? 1 : 0], q[t ? 3 : 1], q[2]};
        float sx[3], sy[3], sz[3];
        for (int c = 0; c < 3; c++) {
          v3 r = sub(X[k[c]], CAM);
          sz[c] = dot(r, Fw), sx[c] = w / 2.f + dot(r, Rt) / sz[c] * Foc, sy[c] = h / 2.f - dot(r, Up) / sz[c] * Foc;
        }
        float ar = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0]);
        if (fabsf(ar) < 1e-6f) continue;
        int x0 = (int)fmaxf(0, floorf(fminf(sx[0], fminf(sx[1], sx[2])))), x1 = (int)fminf(w - 1, ceilf(fmaxf(sx[0], fmaxf(sx[1], sx[2]))));
        int y0 = (int)fmaxf(0, floorf(fminf(sy[0], fminf(sy[1], sy[2])))), y1 = (int)fminf(h - 1, ceilf(fmaxf(sy[0], fmaxf(sy[1], sy[2]))));
        for (int y = y0; y <= y1; y++)
          for (int x = x0; x <= x1; x++) {
            float px = x + .5f, py = y + .5f;
            float a = ((sx[1] - px) * (sy[2] - py) - (sx[2] - px) * (sy[1] - py)) / ar, b = ((sx[2] - px) * (sy[0] - py) - (sx[0] - px) * (sy[2] - py)) / ar, c = 1 - a - b;
            if (a < -1e-4f || b < -1e-4f || c < -1e-4f) continue;
            float z = a * sz[0] + b * sz[1] + c * sz[2];
            Px *o = g + (size_t)y * w + x;
            if (z >= o->z) continue;
            v3 n = norm(add(mul(M[k[0]], a), add(mul(M[k[1]], b), mul(M[k[2]], c))));
            v3 r = norm(add(Fw, add(mul(Rt, (px - w / 2.f) / Foc), mul(Up, (h / 2.f - py) / Foc))));
            int back = dot(n, r) > 0;
            if (back) n = mul(n, -1);
            float jj = j + (t ? c : 0), edge = s == SH ? s->nv - 1 - jj < 1.6f || i < 2 || i > s->nu - 4 || (abs(i - s->mid) < 2 && j > s->slit) : s->nv - 1 - jj < 5 && ((int)(i * 1.0f) & 1);
            *o = (Px){z, n, back ? behind : front, edge};
          }
      }
    }
}

int main(int argc, char **argv) {
  char out[256] = "person", line[256], key[64];
  LAMPC = V(0, -9, 0), BAG = V(.17f, .96f, -.10f), FACE = V(0, 0, 1);
  CAM = V(0, 1.2f, -6), LOOK = V(0, .9f, 0);
  FILE *f = fopen(argv[1], "r");
  if (!f) return 1;
  while (fgets(line, 256, f)) {
    v3 v;
    int n = sscanf(line, "%63s %f %f %f", key, &v.x, &v.y, &v.z);
    if (n == 4)
      for (size_t k = 0; k < sizeof JOINTS / sizeof *JOINTS; k++)
        if (!strcasecmp(key, JOINTS[k].n)) *JOINTS[k].v = v;
    if (n == 2)
      for (size_t k = 0; k < sizeof NUMS / sizeof *NUMS; k++)
        if (!strcasecmp(key, NUMS[k].n)) *NUMS[k].v = v.x;
  }
  fclose(f);
  for (int i = 2; i < argc; i++) {
    if (!strncmp(argv[i], "w=", 2)) W = atoi(argv[i] + 2);
    if (!strncmp(argv[i], "h=", 2)) H = atoi(argv[i] + 2);
    if (!strncmp(argv[i], "frames=", 7)) FRAMES = atoi(argv[i] + 7);
    if (!strncmp(argv[i], "out=", 4)) strncpy(out, argv[i] + 4, 255);
  }
  TR.o = CHEST, TR.y = norm(sub(NECK, WAIST)), TR.x = sub(SHR, SHL);
  TR.x = norm(sub(TR.x, mul(TR.y, dot(TR.x, TR.y)))), TR.z = cross(TR.x, TR.y);
  HD.o = HEAD, HD.z = norm(FACE), HD.x = norm(cross(V(0, 1, 0), HD.z)), HD.y = cross(HD.z, HD.x);
  Fw = norm(sub(LOOK, CAM)), Rt = norm(cross(V(0, 1, 0), Fw)), Up = cross(Fw, Rt);
  Foc = H / 2.f / tanf(FOV * (float)M_PI / 360);

  // let the cloth fall and settle, then film it; the end is folded into the start so it loops
  hang();
  float dt = 1 / 300.f, t = 0;
  int sheets = HASSCARF > 0 ? 2 : 1, extra = FRAMES > 1 ? FRAMES / 3 : 0, per = (int)roundf(1 / FPS / dt);
  for (int i = 0; i < (int)(SETTLE / dt); i++, t += dt)
    for (int s = 0; s < sheets; s++) step(&SH[s], dt, t);
  v3 *film[2];
  for (int s = 0; s < 2; s++) film[s] = malloc(sizeof(v3) * SH[s].nu * SH[s].nv * (FRAMES + extra));
  for (int k = 0; k < FRAMES + extra; k++) {
    for (int s = 0; s < 2; s++) memcpy(film[s] + (size_t)k * SH[s].nu * SH[s].nv, SH[s].p, sizeof(v3) * SH[s].nu * SH[s].nv);
    if (k + 1 < FRAMES + extra)
      for (int i = 0; i < per; i++, t += dt)
        for (int s = 0; s < sheets; s++) step(&SH[s], dt, t);
  }
  Px *g = malloc(sizeof(Px) * W * H);
  char fn[300];
  snprintf(fn, 300, "%s.gbuf", out);
  f = fopen(fn, "wb");
  int hd[4] = {W, H, FRAMES, (int)(sizeof(Px) / 4)};
  fwrite(hd, 4, 4, f);
  for (int k = 0; k < FRAMES; k++) {
    for (int s = 0; s < 2; s++) {
      Sheet *q = &SH[s];
      int n = q->nu * q->nv;
      memcpy(q->p, film[s] + (size_t)k * n, sizeof(v3) * n);
      if (k < extra) {
        float a = sstep(0, 1, (k + .5f) / extra);
        for (int i = 0; i < n; i++) q->p[i] = mix3(film[s][(size_t)(FRAMES + k) * n + i], q->p[i], a);
      }
      normals(q);
    }
    comb(k / FPS);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; y++)
      for (int x = 0; x < W; x++) {
        Px *o = g + (size_t)y * W + x;
        *o = (Px){1e9f, V(0, 0, 0), AIR, 0};
        v3 d = norm(add(Fw, add(mul(Rt, (x + .5f - W / 2.f) / Foc), mul(Up, (H / 2.f - y - .5f) / Foc))));
        // skip rays that pass well clear of him
        float tt = fmaxf(0, len(sub(LOOK, CAM)) - 1.6f), end = len(sub(LOOK, CAM)) + 1.6f;
        int m = 0;
        for (int i = 0; i < 160 && tt < end; i++) {
          v3 p = add(CAM, mul(d, tt));
          float e = map(p, &m);
          if (e < .0009f && m != AIR) {
            float h = .0011f;
            int mm;
            v3 n = V(map(add(p, V(h, 0, 0)), &mm) - map(sub(p, V(h, 0, 0)), &mm), map(add(p, V(0, h, 0)), &mm) - map(sub(p, V(0, h, 0)), &mm), map(add(p, V(0, 0, h)), &mm) - map(sub(p, V(0, 0, h)), &mm));
            *o = (Px){tt * dot(d, Fw), norm(n), (float)m, 0};
            break;
          }
          tt += fmaxf(e * .78f, .0008f);
        }
      }
    raster(g, W, H, &SH[0], COAT, LINING);
    if (HASSCARF > 0) raster(g, W, H, &SH[1], SCARF, SCARF);
    fwrite(g, sizeof(Px), (size_t)W * H, f);
  }
  fclose(f);
  return 0;
}
