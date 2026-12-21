// Dunes grown by wind: a slab-transport sand model (hop, land, avalanche) on a wrapping grid.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
static int NX, NZ;
static int *h;
static uint64_t s = 88172645463325252ULL;
static inline uint32_t rnd() {
  s ^= s << 13;
  s ^= s >> 7;
  s ^= s << 17;
  return (uint32_t)(s >> 16);
}
static inline double u01() { return rnd() / 4294967296.0; }
static inline int WX(int x) {
  x %= NX;
  return x < 0 ? x + NX : x;
}
static inline int WZ(int z) {
  z %= NZ;
  return z < 0 ? z + NZ : z;
}
#define H(x, z) h[(size_t)WZ(z) * NX + WX(x)]
static const int dx8[8] = {1, -1, 0, 0, 1, 1, -1, -1}, dz8[8] = {0, 0, 1, -1, 1, -1, 1, -1};
static const int lim[8] = {2, 2, 2, 2, 3, 3, 3, 3};
static double wx, wz;
static double shadow_k; // slabs per cell for 15 degrees
static int in_shadow(int x, int z) {
  int h0 = H(x, z);
  for (int k = 1; k <= 60; k++) {
    int xx = (int)lround(x - wx * k), zz = (int)lround(z - wz * k);
    if (H(xx, zz) - h0 >= shadow_k * k) return 1;
    if (k * shadow_k > 46 - h0) break;
  }
  return 0;
}
static void fall_down(int x, int z) { // a slab was added: slide to the steepest neighbour if too steep
  for (int it = 0; it < 200; it++) {
    int h0 = H(x, z), best = -1;
    double bd = 0;
    int o = rnd() & 7;
    for (int j = 0; j < 8; j++) {
      int i = (j + o) & 7;
      int d = h0 - H(x + dx8[i], z + dz8[i]);
      if (d > lim[i]) {
        double q = d / (i < 4 ? 1.0 : 1.414);
        if (q > bd) {
          bd = q;
          best = i;
        }
      }
    }
    if (best < 0) return;
    H(x, z)--;
    x += dx8[best];
    z += dz8[best];
    H(x, z)++;
  }
}
static void fall_in(int x, int z) { // a slab was removed: a neighbour that is now too high slides in
  for (int it = 0; it < 200; it++) {
    int h0 = H(x, z), best = -1;
    double bd = 0;
    int o = rnd() & 7;
    for (int j = 0; j < 8; j++) {
      int i = (j + o) & 7;
      int d = H(x + dx8[i], z + dz8[i]) - h0;
      if (d > lim[i]) {
        double q = d / (i < 4 ? 1.0 : 1.414);
        if (q > bd) {
          bd = q;
          best = i;
        }
      }
    }
    if (best < 0) return;
    H(x, z)++;
    x += dx8[best];
    z += dz8[best];
    H(x, z)--;
  }
}
static double jit = 0.5;
static void run(int steps, double hop) {
  long polls = (long)steps * NX * NZ;
  for (long k = 0; k < polls; k++) {
    int x = rnd() % NX, z = rnd() % NZ;
    if (H(x, z) <= 0 || in_shadow(x, z)) continue;
    H(x, z)--;
    fall_in(x, z);
    double a = (u01() + u01() + u01() - 1.5) * jit, ca = cos(a), sa = sin(a);
    for (int g = 0; g < 400; g++) {
      double r = hop * (0.6 + 0.8 * u01());
      x = WX(x + (int)floor((wx * ca - wz * sa) * r + u01()));
      z = WZ(z + (int)floor((wx * sa + wz * ca) * r + u01()));
      if (in_shadow(x, z)) break;
      if (u01() < (H(x, z) > 0 ? 0.6 : 0.4)) break;
    }
    H(x, z)++;
    fall_down(x, z);
  }
}
int main(int c, char **v) {
  // nx nz mean_slabs steps1 steps2 windx windz seed out
  NX = atoi(v[1]);
  NZ = atoi(v[2]);
  int mean = atoi(v[3]);
  int s1 = atoi(v[4]), s2 = atoi(v[5]);
  wx = atof(v[6]);
  wz = atof(v[7]);
  s ^= (uint64_t)atol(v[8]) * 2654435761ULL;
  if (c > 10) jit = atof(v[10]);
  for (int i = 0; i < 20; i++) rnd();
  double n = hypot(wx, wz);
  wx /= n;
  wz /= n;
  shadow_k = tan(15 * M_PI / 180) * 3.0;
  h = calloc((size_t)NX * NZ, 4);
  for (long i = 0; i < (long)NX * NZ; i++) h[i] = mean + (int)(rnd() % 3) - 1;
  run(s1, 5.0);
  // double the grid: same dunes, finer cells, then a little more wind to sharpen the crests
  if (s2 > 0) {
    int ox = NX, oz = NZ;
    int *o = h;
    NX *= 2;
    NZ *= 2;
    h = calloc((size_t)NX * NZ, 4);
    for (int z = 0; z < NZ; z++)
      for (int x = 0; x < NX; x++) {
        double fx = x * 0.5 - 0.25, fz = z * 0.5 - 0.25;
        int x0 = (int)floor(fx), z0 = (int)floor(fz);
        double tx = fx - x0, tz = fz - z0;
#define O(a, b) o[(size_t)(((b) % oz + oz) % oz) * ox + (((a) % ox + ox) % ox)]
        double q = (O(x0, z0) * (1 - tx) + O(x0 + 1, z0) * tx) * (1 - tz) +
                   (O(x0, z0 + 1) * (1 - tx) + O(x0 + 1, z0 + 1) * tx) * tz;
        h[(size_t)z * NX + x] = (int)floor(q * 2 + u01());
      }
    free(o);
    shadow_k = tan(15 * M_PI / 180) * 3.0;
    run(s2, 7.0);
  }
  FILE *f = fopen(v[9], "wb");
  int hd[2] = {NX, NZ};
  fwrite(hd, 4, 2, f);
  fwrite(h, 4, (size_t)NX * NZ, f);
  fclose(f);
  int mx = 0;
  double av = 0;
  for (long i = 0; i < (long)NX * NZ; i++) {
    if (h[i] > mx) mx = h[i];
    av += h[i];
  }
  printf("%dx%d max %d mean %.1f\n", NX, NZ, mx, av / ((double)NX * NZ));
}
