#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#include <omp.h>
typedef struct {
  float x, y, z;
} v3;
#define IL static inline __attribute__((always_inline))
IL v3 V(float x, float y, float z) {
  v3 r = {x, y, z};
  return r;
}
IL v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
IL v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
IL v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
IL v3 mulv(v3 a, v3 b) { return V(a.x * b.x, a.y * b.y, a.z * b.z); }
IL float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
IL float len(v3 a) { return sqrtf(dot(a, a)); }
IL v3 norm(v3 a) { return mul(a, 1.f / len(a)); }
IL v3 cross(v3 a, v3 b) { return V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
IL float mixf(float a, float b, float t) { return a + (b - a) * t; }
IL v3 mix3(v3 a, v3 b, float t) { return add(mul(a, 1 - t), mul(b, t)); }
IL float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
IL float sat(float x) { return clampf(x, 0, 1); }
IL float sstep(float a, float b, float x) {
  float t = sat((x - a) / (b - a));
  return t * t * (3 - 2 * t);
}
IL uint32_t hash2(int x, int y) {
  uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u;
  h = (h ^ (h >> 13)) * 1274126177u;
  return h ^ (h >> 16);
}
IL uint32_t hash3(int x, int y, int z) { return hash2(x + z * 7919, y ^ (z * 104729)); }
IL float h01(uint32_t h) { return (h & 0xffffff) / 16777216.f; }
IL float fade(float t) { return t * t * t * (t * (t * 6 - 15) + 10); }
static float noise3(float x, float y, float z) {
  int ix = (int)floorf(x), iy = (int)floorf(y), iz = (int)floorf(z);
  float fx = fade(x - ix), fy = fade(y - iy), fz = fade(z - iz);
#define N3(a, b, c) h01(hash3(ix + a, iy + b, iz + c))
  float a = mixf(mixf(N3(0, 0, 0), N3(1, 0, 0), fx), mixf(N3(0, 1, 0), N3(1, 1, 0), fx), fy);
  float b = mixf(mixf(N3(0, 0, 1), N3(1, 0, 1), fx), mixf(N3(0, 1, 1), N3(1, 1, 1), fx), fy);
  return mixf(a, b, fz);
}
static float fbm3(float x, float y, float z, int o) {
  float s = 0, a = .5f, n = 0;
  for (int i = 0; i < o; i++) {
    s += a * noise3(x, y, z);
    n += a;
    a *= .5f;
    x = x * 2.03f + 17.1f;
    y = y * 2.03f + 5.3f;
    z = z * 2.03f + 9.7f;
  }
  return s / n;
}
static float noise1(float x) {
  int i = (int)floorf(x);
  float f = fade(x - i);
  return mixf(h01(hash2(i, 77)), h01(hash2(i + 1, 77)), f);
}
static float fbm1(float x, int o) {
  float s = 0, a = .5f, n = 0;
  for (int i = 0; i < o; i++) {
    s += a * noise1(x);
    n += a;
    a *= .55f;
    x = x * 2.1f + 13.7f;
  }
  return s / n;
}
