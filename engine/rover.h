// The rover, its tracks, dust and lights, and the relay masts along the route.
typedef struct {
  v3 o, r, u, f;
} Cam;
typedef struct {
  v3 o, r, u, f;
  float z, spin, tm;
} Rov;
#define TP 6.2831853f
#define MH 21.f
#define MX 27.f
#define WR 0.55006f
IL float rpath(float z) { return X0 + RX + 1.7f * sinf(TP * z / LZ + .6f) + .6f * sinf(2 * TP * z / LZ + 2.f); }
static float rte(float z) {
  float u = z / C0;
  int i = (int)floorf(u);
  float f = u - i;
  return mixf(route[wi(i, NZ)], route[wi(i + 1, NZ)], f);
}
IL float blink(float ph) {
  ph -= floorf(ph);
  return sstep(0, .05f, ph) * (1 - sstep(.16f, .34f, ph));
}
static void setup(float tm, Cam *c, Rov *v) {
  float a = TP * tm;
  float zc = LZ * tm + ZOFF;
  if (SLAB || FREE) {
    a = 0;
    zc = ZOFF;
  }
  c->o = V(X0 + CX + .55f * sinf(a + 1.f), rte(zc) + CAMH + .35f * sinf(a + 2.1f), zc);
  float D = (float)M_PI / 180, y = (YAW + .55f * sinf(a + .4f)) * D, p = (PITCH + .28f * sinf(a + 3.f)) * D,
        rl = .55f * sinf(a + 2.f) * D;
  v3 f = V(sinf(y) * cosf(p), sinf(p), cosf(y) * cosf(p)), r = norm(cross(V(0, 1, 0), f)), u = cross(f, r);
  c->f = f;
  c->r = add(mul(r, cosf(rl)), mul(u, sinf(rl)));
  c->u = sub(mul(u, cosf(rl)), mul(r, sinf(rl)));
  if (SLAB) {
    c->o = V(X0 + CXA, ht(X0 + CXA, CZ) + CAMH, CZ);
  }
  if (FREE) c->o = V(X0 + AX, AY, AZ_);
  float zr = (SLAB || FREE) ? RVZ : zc + RDIST + .9f * sinf(a + .3f);
  v->z = zr;
  v->tm = tm;
  float xr = rpath(zr);
  float hx = (rpath(zr + .5f) - rpath(zr - .5f));
  v3 h = norm(V(hx, 0, 1)), s = V(h.z, 0, -h.x);
#define GH(a_, b_) lvs(av, 2, xr + h.x * (a_) + s.x * (b_), zr + h.z * (a_) + s.z * (b_))
  float fl = GH(1.7f, -1), fr = GH(1.7f, 1), bl = GH(-1.7f, -1), br = GH(-1.7f, 1);
  v3 ff = norm(V(h.x, ((fl + fr) - (bl + br)) / 2 / 3.4f, h.z)),
     rr = norm(V(s.x, ((fr + br) - (fl + bl)) / 2 / 2.f, s.z));
  v->f = ff;
  v->u = norm(cross(ff, rr));
  v->r = cross(v->u, ff);
  v->o = V(xr, (fl + fr + bl + br) / 4 - .03f + .02f * sinf(9 * a), zr);
  v->spin = fmodf(zr / WR, TP);
  if (SLAB || FREE) {
    v3 e = c->f;
    y = YAW * D;
    p = PITCH * D;
    e = V(sinf(y) * cosf(p), sinf(p), cosf(y) * cosf(p));
    c->f = e;
    c->r = norm(cross(V(0, 1, 0), e));
    c->u = cross(e, c->r);
  }
}
static int KIT = 0; // close-ups: the dish is up, and seams, straps and spokes are drawn
IL float box(v3 p, float x, float y, float z, float r) {
  float a = fabsf(p.x) - x + r, b = fabsf(p.y) - y + r, c = fabsf(p.z) - z + r;
  float q = fmaxf(a, fmaxf(b, c));
  float A = fmaxf(a, 0), B = fmaxf(b, 0), C = fmaxf(c, 0);
  return sqrtf(A * A + B * B + C * C) + fminf(q, 0) - r;
}
static float rsdf(v3 p, float spin, int *m) { // x is mirrored for the wheels
  float d, q;
  int id = 0;
  float ax = fabsf(p.x);
  d = box(V(p.x, p.y - 1.02f, p.z), .80f, .30f, 2.25f, .13f); // hull
  q = box(V(p.x, p.y - 1.64f, p.z - .60f), .84f, .44f, 1.24f, .15f);
  float cut = .55f * (p.y - 1.52f) + .835f * (p.z - 1.78f);
  q = fmaxf(q, cut);
  if (q < d) {
    d = q;
    id = 1;
  }
  q = box(V(ax - 1.02f, p.y - 1.24f, p.z), .25f, .035f, 2.2f, .02f);
  if (q < d) {
    d = q;
    id = 2;
  }
  float az = p.z > .83f ? p.z - 1.65f : p.z < -.83f ? p.z + 1.65f : p.z;
  {
    float yy = p.y - .55f, R = sqrtf(yy * yy + az * az);
    float an = atan2f(yy, az) - spin;
    float tr = .022f * sstep(-.2f, .2f, sinf(14 * an)) * sstep(.45f, .52f, R);
    float a = R - (.525f + tr) + .07f, b = fabsf(ax - 1.02f) - .21f + .07f;
    q = fminf(fmaxf(a, b), 0) + sqrtf(fmaxf(a, 0) * fmaxf(a, 0) + fmaxf(b, 0) * fmaxf(b, 0)) - .07f;
    if (R < .27f) q += .05f;
    if (q < d) {
      d = q;
      id = R < .27f ? 4 : 3;
    }
  }
  q = box(V(p.x + .32f, p.y - 1.56f, p.z + 1.45f), .42f, .27f, .58f, .07f);
  if (q < d) {
    d = q;
    id = 5;
  }
  q = box(V(p.x - .42f, p.y - 1.50f, p.z + 1.25f), .27f, .21f, .42f, .03f);
  if (q < d) {
    d = q;
    id = 6;
  }
  q = box(V(p.x - .42f, p.y - 1.47f, p.z + 1.98f), .24f, .18f, .20f, .05f);
  if (q < d) {
    d = q;
    id = 2;
  }
  q = box(V(p.x, p.y - 2.12f, p.z - .45f), .72f, .028f, 1.0f, .01f);
  if (q < d) {
    d = q;
    id = 2;
  }
  q = box(V(p.x - .12f, p.y - 2.25f, p.z - .15f), .45f, .12f, .45f, .05f);
  if (q < d) {
    d = q;
    id = 5;
  }
  {
    v3 c = V(p.x + .45f, p.y - 2.16f, p.z - 1.0f);
    q = len(c) - .20f;
    if (q < d) {
      d = q;
      id = 0;
    }
  }
  q = box(V(p.x, p.y - 2.20f, p.z - 1.50f), .50f, .05f, .06f, .02f);
  if (q < d) {
    d = q;
    id = 8;
  }
  q = box(V(ax - .64f, p.y - 1.10f, p.z + 2.27f), .11f, .055f, .03f, .01f);
  if (q < d) {
    d = q;
    id = 7;
  }
  if (KIT) { // a small dish on a post
    const v3 a = {.40f, .62f, .675f}, c = {.16f, 2.58f, .92f};
    v3 e = sub(p, c);
    float h = dot(e, a), g = len(sub(e, mul(a, .56f)));
    q = fmaxf(fabsf(g - .56f) - .014f, h - .125f) * .9f;
    float s = clampf(h, 0, .36f);
    q = fminf(q, len(sub(e, mul(a, s))) - (s > .33f ? .035f : .011f));
    float y = clampf(p.y, 2.12f, 2.56f);
    q = fminf(q, len(V(p.x - c.x, p.y - y, p.z - c.z)) - .032f);
    if (q < d) {
      d = q;
      id = 9;
    }
  }
  *m = id;
  return d;
}
IL float seam(float x, float w) { return 1 - sstep(w * .4f, w, fabsf(x)); }
IL float inside(float x, float a, float b) { return x > a && x < b; }
static v3 kit_paint(v3 al, v3 p, int m, float spin) { // what only shows up close
  float ax = fabsf(p.x), k = 0;
  if (m == 1 && ax > .7f) { // doors and handles
    float in = inside(p.y, 1.31f, 1.985f) * inside(p.z, -.44f, 1.50f);
    k = fmaxf(k, in * fmaxf(seam(p.z + .43f, .016f), fmaxf(seam(p.z - .55f, .016f), seam(p.z - 1.49f, .016f))));
    k = fmaxf(k, inside(p.z, -.44f, 1.50f) * fmaxf(seam(p.y - 1.32f, .016f), seam(p.y - 1.98f, .014f)));
    k = fmaxf(k, inside(p.y, 1.455f, 1.485f) * (inside(p.z, .62f, .76f) + inside(p.z, -.36f, -.22f)));
  }
  if (m == 0 && ax > .6f) { // hull panels and bolts
    float z = fabsf(fmodf(p.z + 7.5f, .75f) - .375f), b = fmodf(p.z + 7.5f, .25f) - .125f;
    k = fmaxf(k, seam(z - .375f, .016f) * inside(p.y, .74f, 1.05f));
    k = fmaxf(k, .8f * (1 - sstep(.010f, .018f, sqrtf(b * b + (p.y - 1.00f) * (p.y - 1.00f)))));
  }
  if (m == 6) { // straps and a lid
    float st = fmaxf(inside(p.z, -1.55f, -1.47f), inside(p.z, -1.03f, -.95f));
    if (st > 0) return V(.10f, .085f, .075f);
    k = fmaxf(k, seam(p.y - 1.605f, .016f));
  }
  if (m == 5 || (m == 2 && p.z < -1.7f && p.y > 1.28f)) k = fmaxf(k, seam(p.y - (m == 5 ? 1.72f : 1.555f), .018f));
  if (m == 4) { // spokes and the hub cap
    float z = p.z > .83f ? p.z - 1.65f : p.z < -.83f ? p.z + 1.65f : p.z, y = p.y - .55f;
    float R = sqrtf(y * y + z * z), a = atan2f(y, z) - spin;
    if (R < .062f) return V(.80f, .28f, .07f);
    k = fmaxf(k, sstep(.02f, .30f, sinf(6 * a)) * sstep(.085f, .10f, R) * (1 - sstep(.205f, .22f, R)));
    k = fmaxf(k, .6f * seam(R - .246f, .014f));
  }
  if (m == 3) { // a worn ring on the tyre wall
    float z = p.z > .83f ? p.z - 1.65f : p.z < -.83f ? p.z + 1.65f : p.z, y = p.y - .55f, R = sqrtf(y * y + z * z);
    al = mul(al, 1 + 1.1f * seam(R - .385f, .022f));
  }
  return mul(al, 1 - .82f * sat(k));
}
IL v3 toL(v3 p, const Rov *v) {
  v3 q = sub(p, v->o);
  return V(dot(q, v->r), dot(q, v->u), dot(q, v->f));
}
IL v3 toLd(v3 q, const Rov *v) { return V(dot(q, v->r), dot(q, v->u), dot(q, v->f)); }
IL v3 toW(v3 q, const Rov *v) { return add(v->o, add(mul(v->r, q.x), add(mul(v->u, q.y), mul(v->f, q.z)))); }
static float rover_shadow(v3 p, const Rov *rv) {
  v3 c = sub(add(rv->o, mul(rv->u, 1.2f)), p);
  float tb = dot(c, SUN);
  if (tb < -3) return 1;
  float d2 = dot(c, c) - tb * tb;
  if (d2 > 9.6f) return 1;
  v3 o = toL(p, rv), d = toLd(SUN, rv);
  float t = fmaxf(tb - 3.3f, .05f), e = tb + 3.3f, r = 1;
  int m;
  for (int i = 0; i < 40 && t < e; i++) {
    float q = rsdf(add(o, mul(d, t)), rv->spin, &m);
    r = fminf(r, q * 55 / t + .5f);
    if (r <= 0) return 0;
    t += clampf(q, .04f, .5f);
  }
  return sat(r);
}
static v3 rover_lights(v3 p, v3 n, const Rov *rv, float tm) {
  v3 c = V(0, 0, 0);
  if (ROVER) {
    v3 q = toL(p, rv);
    if (fabsf(q.x) < 30 && q.z > -14 && q.z < 70) {
      if (!DAY)
        for (int s = -1; s <= 1; s += 2) {
          v3 l = V(s * .62f, 1.05f, 2.35f), e = sub(q, l);
          float d2 = dot(e, e), d1 = sqrtf(d2);
          float cs = (e.z * .992f - e.y * .12f) / d1;
          if (cs > .80f) {
            float sp = sstep(.86f, .985f, cs) * .75f + sstep(.965f, .998f, cs) * 1.9f;
            v3 lw = norm(sub(toW(l, rv), p));
            c = add(c, mul(V(1.f, .80f, .52f), 17.f * sp / (d2 + 5) * (.18f + .82f * fmaxf(dot(n, lw), 0))));
          }
        }
      v3 e = sub(q, V(0, 1.0f, -2.5f));
      if (!DAY && q.z < 0) {
        float d2 = dot(e, e);
        c = add(c, mul(V(1.f, .07f, .025f), .42f / (d2 + .8f)));
      }
    }
  }
  if (MAST && !DAY) {
    int k0 = (int)floorf((p.z - 60) / LZ + .5f);
    v3 l = V(X0 + MX, 0, 60 + k0 * LZ);
    float d2 = (p.x - l.x) * (p.x - l.x) + (p.z - l.z) * (p.z - l.z);
    if (d2 < 1600) c = add(c, mul(V(1.f, .16f, .05f), 38 * blink(tm * 5.7f + k0 * .3f) / (d2 + 330)));
  }
  return c;
}
static float tracks(v3 p, const Rov *rv, float foot, float *gx, float *gz, v3 *alb) {
  float occ = 1;
  v3 q = toL(p, rv);
  if (fabsf(q.x) < 2.2f && fabsf(q.z) < 3.2f) {
    float a = box(V(q.x, 0, q.z), 1.05f, 1, 2.2f, .2f);
    occ = mixf(.22f, 1, sstep(-.5f, .9f, a));
  }
  if (p.z < rv->z + 1.6f && p.z > rv->z - 300) {
    float dx = p.x - rpath(p.z);
    float a = fabsf(dx) - 1.02f;
    float w = .30f;
    if (fabsf(a) < w) {
      float e = a / .21f;
      float in = 1 - sstep(.72f, 1.05f, fabsf(e));
      float rim = expf(-powf((fabsf(e) - 1.12f) / .16f, 2));
      float sg = dx > 0 ? 1.f : -1.f;
      float fd = 1 - sstep(.10f, .42f, foot);
      *gx += sg * (e > 0 ? 1 : -1) *
             (.55f * expf(-powf((fabsf(e) - .92f) / .13f, 2)) - .35f * expf(-powf((fabsf(e) - 1.22f) / .12f, 2))) *
             fd;
      float tz = sinf(fmodf(p.z, .32f) / .32f * TP);
      *gz += .34f * in * tz * (1 - sstep(.03f, .14f, foot));
      *alb = mul(*alb, 1 - .20f * in + .05f * rim);
      occ *= 1 - .18f * in;
    }
  }
  return occ;
}
static float segd(v3 o, v3 d, v3 a, v3 b, float *tt) {
  v3 e = sub(b, a), w = sub(o, a);
  float B = dot(d, e), C = dot(e, e), D_ = dot(d, w), E = dot(e, w);
  float den = C - B * B;
  float s = den > 1e-6f ? (E - B * D_) / den : 0;
  s = sat(s);
  float t = dot(sub(add(a, mul(e, s)), o), d);
  *tt = t;
  return len(sub(add(o, mul(d, t)), add(a, mul(e, s))));
}
static float rover_hit(v3 o, v3 d, float tmax, const Rov *rv, float tm, float pix, v3 *out) {
  v3 c = sub(add(rv->o, mul(rv->u, 1.9f)), o);
  float tb = dot(c, d);
  if (tb < 0 || tb - 4 > tmax) return 1e9f;
  float d2 = dot(c, c) - tb * tb;
  if (d2 > 12.5f) return 1e9f;
  (void)tm;
  v3 lo = toL(o, rv), ld = toLd(d, rv);
  float t = fmaxf(tb - 3.6f, .1f), e = fminf(tb + 3.6f, tmax);
  int m = 0;
  float hit = 0;
  for (int i = 0; i < 70 && t < e; i++) {
    float q = rsdf(add(lo, mul(ld, t)), rv->spin, &m);
    if (q < .0035f) {
      hit = 1;
      break;
    }
    t += q * .85f;
  }
  if (!hit) { // whip antenna
    float ta;
    v3 a = V(.76f, 1.9f, -.75f), b = V(.86f, 3.35f, -1.05f), g = V(.98f, 4.3f, -1.45f);
    float w = .013f, we = fmaxf(w, .5f * pix * tb);
    float q = fminf(segd(lo, ld, a, b, &ta), segd(lo, ld, b, g, &ta));
    uint32_t h = hash3((int)(d.x * 1e6f), (int)(d.y * 1e6f), 7);
    if (q < we && h01(h) < w / we && ta < tmax) {
      *out = DAY ? V(.05f, .045f, .04f) : V(.016f, .012f, .014f);
      return ta;
    }
    return 1e9f;
  }
  v3 p = add(lo, mul(ld, t));
  int mm;
  const float h = .004f;
  float a = rsdf(add(p, V(h, -h, -h)), rv->spin, &mm), b = rsdf(add(p, V(-h, -h, h)), rv->spin, &mm),
        c1 = rsdf(add(p, V(-h, h, -h)), rv->spin, &mm), d1 = rsdf(add(p, V(h, h, h)), rv->spin, &mm);
  v3 nl = norm(V(a - b - c1 + d1, -a - b + c1 + d1, -a + b - c1 + d1));
  v3 n = add(mul(rv->r, nl.x), add(mul(rv->u, nl.y), mul(rv->f, nl.z)));
  v3 pw = toW(p, rv);
  static const v3 MC[10] = {{.70f, .64f, .55f},    {.70f, .64f, .55f}, {.13f, .115f, .105f}, {.050f, .045f, .043f},
                            {.34f, .31f, .29f},    {.33f, .27f, .18f}, {.80f, .28f, .07f},   {.5f, .05f, .02f},
                            {.9f, .7f, .4f},       {.74f, .69f, .61f}};
  v3 al = MC[m];
  if (KIT) al = kit_paint(al, p, m, rv->spin);
  float gl = .04f, ro = 18;
  v3 em = V(0, 0, 0);
  if (m == 1 && p.y > 1.55f && p.y < 1.93f &&
      ((fabsf(p.x) > .80f && p.z < 1.55f && p.z > -.42f && fabsf(p.z - .55f) > .05f) ||
       (p.z < -.58f && fabsf(p.x) < .62f) || p.z > 1.2f)) {
    al = V(.012f, .013f, .017f);
    gl = .10f;
    ro = 240;
    if (!DAY && p.z < -.5f) em = V(.16f, .085f, .032f);
  }
  if (m == 0 && p.y > 1.05f && p.y < 1.15f && fabsf(p.x) > .7f) al = V(.80f, .28f, .07f);
  if (m <= 2 || m >= 5) {
    float du = sat((1.5f - p.y) * .75f) * .65f + .22f * sat(nl.y);
    al = mix3(al, mul(ALB, .95f), du * (gl > .09f ? .35f : 1));
  }
  if (m == 7) em = DAY ? V(.5f, .03f, .01f) : V(5.5f, .34f, .10f);
  if (m == 8) em = DAY ? V(.25f, .2f, .12f) : V(1.5f, 1.0f, .5f);
  float ndl = fmaxf(dot(n, SUN), 0), vis = 0;
  if (ndl > 0) {
    vis = sunvis(pw);
    if (vis > 0) {
      v3 so = add(p, mul(nl, .02f)), sd = toLd(SUN, rv);
      float s = .03f, r = 1;
      for (int i = 0; i < 26 && s < 4; i++) {
        float q = rsdf(add(so, mul(sd, s)), rv->spin, &mm);
        r = fminf(r, q * 40 / s + .4f);
        if (r <= 0) {
          r = 0;
          break;
        }
        s += clampf(q, .03f, .5f);
      }
      vis *= sat(r);
    }
  }
  float ao = sat(.35f + .65f * rsdf(add(p, mul(nl, .22f)), rv->spin, &mm) / .22f);
  v3 am = V(0, 0, 0);
  for (int k = 0; k < ND; k++) {
    float q = .34f * n.y + .94f * (SN[k] * n.x + CS[k] * n.z);
    if (q > 0) am = add(am, mul(SKYD[k], q / ND));
  }
  am = add(am, mul(SKYZ, .5f + .5f * n.y));
  if (!DAY) am = mulv(am, V(.95f, .72f, .55f));
  am = add(am, mul(mulv(SUNC, ALB), .05f * (.5f - .5f * n.y)));
  v3 col = add(mulv(al, add(mul(SUNC, ndl * vis * .85f), mul(am, ao))), em);
  v3 hv = norm(sub(SUN, d));
  float sp = powf(fmaxf(dot(n, hv), 0), ro) * (ro * .03f + .3f) * gl * vis;
  col = add(col, mul(SUNC, sp));
  float fr = gl + (1 - gl) * powf(1 - fmaxf(-dot(n, d), 0), 5) * .6f;
  v3 rd = sub(d, mul(n, 2 * dot(d, n)));
  if (rd.y < 0) rd.y = -rd.y * .3f;
  v3 sk;
  skygrad(norm(rd), &sk);
  *out = add(col, mul(sk, fr * ao * .8f));
  return t;
}

static float mast_hit(v3 o, v3 d, float tmax, float pix, float rn, float tm, v3 *out, float *al) {
  (void)tm;
  (void)al;
  float dd = d.x * d.x + d.z * d.z;
  int k0 = (int)ceilf((o.z - 61.5f - 60) / LZ + .2f);
  float best = 1e9f;
  for (int k = k0; k < k0 + 6; k++) {
    v3 b = V(X0 + MX, 0, 60 + k * LZ);
    float ts = ((b.x - o.x) * d.x + (b.z - o.z) * d.z) / dd;
    if (ts < 1 || ts > tmax + 4 || ts > 1400) continue;
    float ex = o.x + d.x * ts - b.x, ez = o.z + d.z * ts - b.z;
    float w = 1.5f + pix * ts;
    if (ex * ex + ez * ez > w * w) continue;
    float gy = lvs(av, 2, b.x, b.z) - .4f;
    float y = o.y + d.y * ts;
    if (y < gy - 2 || y > gy + MH + 3) continue;
    float wd = .045f;
    float we = fmaxf(wd, .55f * pix * ts);
    if (rn > wd / we) continue;
    float bs = 1e9f;
    float bt = 0;
#define LEG(i, h)                                                                                                    \
  V(b.x + ((i) == 0 || (i) == 3 ? -1.f : 1.f) * mixf(1.05f, .16f, (h) / MH), gy + (h),                               \
    b.z + ((i) < 2 ? -1.f : 1.f) * mixf(1.05f, .16f, (h) / MH))
    float tq;
    for (int i = 0; i < 4; i++) {
      float q = segd(o, d, LEG(i, 0), LEG(i, MH), &tq);
      if (q < bs) {
        bs = q;
        bt = tq;
      }
    }
    int bay = (int)floorf((y - gy) / MH * 11);
    for (int j = bay - 1; j <= bay + 1; j++) {
      if (j < 0 || j > 10) continue;
      float h0 = MH * j / 11, h1 = MH * (j + 1) / 11;
      for (int i = 0; i < 4; i++) {
        int n = (i + 1) & 3;
        float q = segd(o, d, (j & 1) ? LEG(i, h0) : LEG(n, h0), (j & 1) ? LEG(n, h1) : LEG(i, h1), &tq) * 1.5f;
        if (q < bs) {
          bs = q;
          bt = tq;
        }
      }
    }
    {
      float q = segd(o, d, V(b.x, gy + MH - .3f, b.z), V(b.x, gy + MH + 2.4f, b.z), &tq);
      if (q < bs) {
        bs = q;
        bt = tq;
      }
      q = segd(o, d, V(b.x - 1.3f, gy + MH * .80f, b.z), V(b.x + 1.3f, gy + MH * .80f, b.z), &tq);
      if (q < bs) {
        bs = q;
        bt = tq;
      }
    }
    if (bs < we && bt < tmax && bt < best) {
      best = bt;
      v3 p = add(o, mul(d, bt));
      float vis = sunvis(V(p.x, fmaxf(p.y, gy + .5f), p.z));
      *out = add(mul(SUNC, (DAY ? .055f : .030f) * vis), mul(V(.030f, .022f, .030f), DAY ? 3.f : .55f));
    }
  }
  return best;
}
static float gl1(v3 o, v3 d, v3 l, float th, float s, float *tl) {
  v3 e = sub(l, o);
  float t = dot(e, d);
  *tl = t;
  if (t < .5f || t > th + .6f) return 0;
  float a2 = (dot(e, e) - t * t) / (t * t);
  return expf(-a2 / (2 * s * s));
}
static float mbase[8];
static int mk0;
static void prep(float oz) {
  mk0 = (int)ceilf((oz - 60) / LZ) - 1;
  for (int i = 0; i < 8; i++) mbase[i] = lvs(av, 2, X0 + MX, 60 + (mk0 + i) * LZ);
}
static v3 glows(v3 o, v3 d, float th, float tm, const Rov *rv, float pix) {
  v3 c = V(0, 0, 0);
  if (DAY) return c;
  float tl;
  pix *= W / 880.f;
  if (MAST) {
    int k0 = (int)ceilf((o.z - 60) / LZ);
    for (int k = k0; k < k0 + 5; k++) {
      if (k - mk0 < 0 || k - mk0 > 7) continue;
      v3 l = V(X0 + MX, mbase[k - mk0] - .4f + MH + 2.4f, 60 + k * LZ);
      {
        float x = dot(sub(l, o), d);
        v3 e = sub(l, o);
        if (x <= 0 || dot(e, e) - x * x > .02f * x * x) continue;
      }
      float b = .10f + .90f * blink(tm * 5.7f + k * .3f);
      float dist = l.z - o.z;
      float I = b * expf(-dist * .0016f);
      float g = gl1(o, d, l, th, 1.5f * pix, &tl) * 7 + gl1(o, d, l, th, 7 * pix, &tl) * .55f +
                gl1(o, d, l, th, 26 * pix, &tl) * .10f;
      c = add(c, mul(V(1.f, .20f, .06f), I * g));
    }
  }
  if (ROVER) {
    for (int s = -1; s <= 1; s += 2) {
      v3 l = toW(V(s * .64f, 1.10f, -2.32f), rv);
      float g = gl1(o, d, l, th + .3f, 3.2f * pix, &tl) * .55f + gl1(o, d, l, th + .3f, 10 * pix, &tl) * .085f;
      c = add(c, mul(V(1.f, .10f, .03f), g));
    }
  }
  return c;
}
#define NPUFF 160
#define TS 32
typedef struct {
  v3 p;
  float r, den, lit;
} Puff;
static Puff PF[256];
static int npf;
static uint8_t *tl_n;
static uint8_t *tl_i;
static int tw_, th_n;
// puffs thrown up by the wheels, drifting and growing: listed once per frame, then filed by screen tile
static void dust_prep(const Cam *c, const Rov *rv, int W_, int H_, float th, float tv) {
  tw_ = W_ / TS + 1;
  th_n = H_ / TS + 1;
  if (!tl_n) {
    tl_n = malloc((size_t)tw_ * th_n);
    tl_i = malloc((size_t)tw_ * th_n * 200);
  }
  memset(tl_n, 0, (size_t)tw_ * th_n);
  npf = 0;
  if (SLAB || (FREE && SEC > 900)) return;
  float dl = LZ / NPUFF, sp = LZ / SEC, z1 = rv->z - 1.7f;
  int i1 = (int)floorf(z1 / dl);
  float life = 2.5f;
  int n = (int)(life * sp / dl);
  npf = 0;
  tw_ = W_ / TS + 1;
  th_n = H_ / TS + 1;
  if (!tl_n) {
    tl_n = malloc((size_t)tw_ * th_n);
    tl_i = malloc((size_t)tw_ * th_n * 200);
  }
  memset(tl_n, 0, (size_t)tw_ * th_n);
  for (int i = i1; i > i1 - n && npf < 254; i--) {
    float zi = i * dl, age = (z1 - zi) / sp;
    if (age < 0) continue;
    int hi = ((i % NPUFF) + NPUFF) % NPUFF;
    for (int s = 0; s < 2; s++) {
      uint32_t h = hash3(hi, s, 41);
      float r1 = h01(h), r2 = h01(hash2(h, 3)), r3 = h01(hash2(h, 5));
      float x = rpath(zi) + (s ? 1.02f : -1.02f) + (r1 - .5f) * .5f;
      Puff q;
      q.r = .30f + (.85f + .5f * r2) * powf(age, .72f);
      q.p = V(x + wx * (3.2f + 1.6f * r3) * age, 0, zi + wz * 3.0f * age);
      q.p.y = lvs(av, 1, x, zi) + .25f + (.8f + .9f * r3) * (1 - expf(-1.3f * age));
      q.den = (.52f + .34f * r1) * expf(-age * 1.25f) * (1 - expf(-age * 9)) / (q.r + .25f) * .55f;
      v3 e = sub(q.p, c->o);
      float zc = dot(e, c->f);
      q.den *= sstep(5, 14, zc);
      if (zc < 4 || q.den < 1e-3f) continue;
      q.lit = sunvis(V(q.p.x, q.p.y + .3f, q.p.z));
      float sx = (dot(e, c->r) / zc / th * .5f + .5f) * W_, sy = (.5f - dot(e, c->u) / zc / tv * .5f) * H_,
            sr = q.r * 2.35f / zc / th * .5f * W_ + 3;
      int x0 = (int)floorf((sx - sr) / TS), x1 = (int)floorf((sx + sr) / TS), y0 = (int)floorf((sy - sr) / TS),
          y1 = (int)floorf((sy + sr) / TS);
      if (x0 < 0) x0 = 0;
      if (y0 < 0) y0 = 0;
      if (x1 >= tw_) x1 = tw_ - 1;
      if (y1 >= th_n) y1 = th_n - 1;
      for (int y = y0; y <= y1; y++)
        for (int xx = x0; xx <= x1; xx++) {
          int t = y * tw_ + xx;
          if (tl_n[t] < 200) tl_i[t * 200 + tl_n[t]++] = (uint8_t)npf;
        }
      PF[npf++] = q;
    }
  }
}
static v3 wheel_dust(v3 c, v3 o, v3 d, float th, int tile) {
  int n = tl_n[tile];
  if (!n) return c;
  const uint8_t *id = tl_i + tile * 200;
  float tau = 0, lit = 0;
  for (int i = 0; i < n; i++) {
    const Puff *q = &PF[id[i]];
    v3 e = sub(q->p, o);
    float t = dot(e, d);
    float d2 = dot(e, e) - t * t;
    float u = d2 / (q->r * q->r);
    if (u > 5) continue;
    float in = sstep(-1.1f, 1.1f, (th - t) / q->r);
    if (in <= 0) continue;
    v3 pp = add(o, mul(d, t));
    float nz = tx512(2, pp.x + pp.y * 2.1f, pp.z + pp.y * 1.4f) * .65f +
               tx512(3, pp.x + pp.y * 1.3f, pp.z - pp.y * 1.1f) * .35f;
    float eu = expf(-u);
    float k = q->den * q->r * eu * in * sstep(.18f, .95f, nz + .30f * eu);
    if (k <= 0) continue;
    tau += k;
    lit += k * q->lit;
  }
  if (tau < 1e-4f) return c;
  lit /= tau;
  float al = 1 - expf(-tau);
  float cs = dot(d, SUN);
  float g = .55f, ph = .40f + (1 - g * g) / powf(1 + g * g - 2 * g * cs, 1.5f) * .30f;
  v3 l = add(mul(SUNC, ph * lit * (DAY ? .155f : .115f)), add(mul(SKYZ, .5f), mul(SKYD[1], .18f)));
  l = mulv(l, V(1, .80f, .60f));
  return add(mul(c, 1 - al * .92f), mul(l, al));
}
