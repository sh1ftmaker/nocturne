// The park's light, worked out once (C++, Intel Embree). Reads build/afterglow (export.mjs), writes the same folder:
//   volume_<step>.bin  bounced lamp light, emitters and moon in a 3D grid: rgb + direction, sky openness, fog glow
//   lamps.bin          for every lamp, how far its light gets in each direction (octahedral map): real lamp shadows
// The lamps' DIRECT light is not in the volume: the park still shades every lamp per pixel, now with shadows.
#include <embree4/rtcore.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>
#include <vector>
#include <chrono>
using std::vector;
struct V { float x = 0, y = 0, z = 0; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, float k) { return {a.x * k, a.y * k, a.z * k}; }
static V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static V norm(V a) { float l = std::sqrt(dot(a, a)); return l > 0 ? a * (1 / l) : a; }
static float lum(V a) { return a.x * .2126f + a.y * .7152f + a.z * .0722f; }
template <class T> vector<T> load(const std::string& f) { FILE* h = fopen(f.c_str(), "rb"); if (!h) { fprintf(stderr, "no %s\n", f.c_str()); exit(1); } fseek(h, 0, SEEK_END); size_t n = ftell(h); rewind(h); vector<T> v(n / sizeof(T)); if (fread(v.data(), sizeof(T), v.size(), h) != v.size()) exit(1); fclose(h); return v; }
static void save(const std::string& f, const void* p, size_t n) { FILE* h = fopen(f.c_str(), "wb"); fwrite(p, 1, n, h); fclose(h); printf("  %s %.2f MB\n", f.c_str(), n / 1e6); }
struct Rng { uint64_t s; explicit Rng(uint64_t a) : s(a * 0x9E3779B97F4A7C15ull + 0x1234567) { next(); } uint32_t next() { s ^= s >> 12; s ^= s << 25; s ^= s >> 27; return uint32_t((s * 0x2545F4914F6CDD1Dull) >> 32); } float f() { return (next() >> 8) * (1.f / 16777216.f); } };
struct Light { V p; float r; V c; float power; };
struct Tri { V alb, em; uint8_t two; };
static RTCScene scene; static vector<Tri> tris; static vector<Light> lights; static V moonDir, moonCol;
static const float PI = 3.14159265f;
enum { SOLID = 1, LAMP = 2 };
static const float GX = -180, GZ = -220, CELL = 4; static const int GW = 90, GH = 100; static vector<int> cells[GW * GH];

static bool blocked(V a, V b) { V d = b - a; RTCRay r; r.org_x = a.x; r.org_y = a.y; r.org_z = a.z; r.dir_x = d.x; r.dir_y = d.y; r.dir_z = d.z; r.tnear = 0; float l = std::sqrt(dot(d, d)); r.tfar = l > .5f ? 1 - .42f / l : .05f; r.mask = SOLID; r.flags = 0; r.time = 0; rtcOccluded1(scene, &r); return r.tfar < 0; }
static bool blockedDir(V a, V d) { RTCRay r; r.org_x = a.x; r.org_y = a.y; r.org_z = a.z; r.dir_x = d.x; r.dir_y = d.y; r.dir_z = d.z; r.tnear = 0; r.tfar = 1e4f; r.mask = SOLID; r.flags = 0; r.time = 0; rtcOccluded1(scene, &r); return r.tfar < 0; }
struct Hit { float t; int tri; V n; bool back; };
static bool trace(V o, V d, float tn, float tf, unsigned mask, Hit& h) { RTCRayHit r; r.ray.org_x = o.x; r.ray.org_y = o.y; r.ray.org_z = o.z; r.ray.dir_x = d.x; r.ray.dir_y = d.y; r.ray.dir_z = d.z; r.ray.tnear = tn; r.ray.tfar = tf; r.ray.mask = mask; r.ray.flags = 0; r.ray.time = 0; r.hit.geomID = RTC_INVALID_GEOMETRY_ID; r.hit.instID[0] = RTC_INVALID_GEOMETRY_ID; rtcIntersect1(scene, &r); if (r.hit.geomID == RTC_INVALID_GEOMETRY_ID) return false; static thread_local int dummy; (void)dummy; h.t = r.ray.tfar; h.tri = (r.hit.geomID ? (int)(intptr_t)rtcGetGeometryUserData(rtcGetGeometry(scene, 1)) : 0) + (int)r.hit.primID; h.n = norm({r.hit.Ng_x, r.hit.Ng_y, r.hit.Ng_z}); h.back = dot(h.n, d) > 0; if (tris[h.tri].two && h.back) { h.back = false; h.n = h.n * -1; } return true; }
static float fall(float d2, float r2) { float w = d2 / r2; w = 1 - w * w; if (w <= 0) return 0; return w * w / (d2 + 2); }
// one lamp of the many, picked by what it would give; the moon always
static V direct(V p, V n, Rng& g) {
  V out; float m = dot(n, moonDir); if (m > 0 && !blockedDir(p + n * .02f, moonDir)) out = moonCol * m;
  int i = int((p.x - GX) / CELL), j = int((p.z - GZ) / CELL); if (i < 0 || j < 0 || i >= GW || j >= GH) return out;
  float sum = 0, pick = 0; int k = -1; V kc;
  for (int q : cells[j * GW + i]) { const Light& l = lights[q]; V d = l.p - p; float d2 = dot(d, d), r2 = l.r * l.r; if (d2 >= r2) continue; float c = dot(n, d) / std::sqrt(d2 + 1e-6f); if (c <= 0) continue; V e = l.c * (c * fall(d2, r2)); float w = lum(e); if (w <= 0) continue; sum += w; if (g.f() * sum < w) { k = q; pick = w; kc = e; } }
  if (k >= 0 && !blocked(p + n * .02f, lights[k].p)) out = out + kc * (sum / pick);
  return out;
}
static V cosDir(V n, Rng& g) { float a = 2 * PI * g.f(), z = 2 * g.f() - 1, r = std::sqrt(std::max(0.f, 1 - z * z)); return norm(n + V{r * std::cos(a), r * std::sin(a), z} * .9999f); }
static V radiance(V o, V d, Rng& g, bool& sky, bool& back) {
  V L, T{1, 1, 1}; sky = back = false;
  for (int b = 0; b < 5; b++) {
    Hit h; if (!trace(o, d, b ? 1e-3f : 0, 1e4f, SOLID | LAMP, h)) { if (!b) sky = true; return L; }
    if (h.back) { if (!b) back = true; return L; }
    const Tri& t = tris[h.tri]; V p = o + d * h.t; L = L + T * t.em; V a = t.alb; L = L + T * a * direct(p, h.n, g) * (1 / PI);
    T = T * a; float k = std::max(T.x, std::max(T.y, T.z)); if (b > 1) { float s = std::min(.9f, k * 1.4f); if (g.f() > s) return L; T = T * (1 / s); } if (k < .004f) return L; o = p + h.n * 2e-3f; d = cosDir(h.n, g);
  }
  return L;
}
template <class F> void par(int n, int chunk, F f) { std::atomic<int> at{0}; vector<std::thread> th; for (unsigned i = 0; i < std::thread::hardware_concurrency(); i++) th.emplace_back([&] { for (int a; (a = at.fetch_add(chunk)) < n;) for (int k = a; k < std::min(n, a + chunk); k++) f(k); }); for (auto& t : th) t.join(); }
static V octDir(float u, float v) { u = u * 2 - 1; v = v * 2 - 1; V n{u, 1 - std::fabs(u) - std::fabs(v), v}; if (n.y < 0) { float x = n.x; n.x = (1 - std::fabs(n.z)) * (x >= 0 ? 1 : -1); n.z = (1 - std::fabs(x)) * (n.z >= 0 ? 1 : -1); } return norm({n.x, -n.y, n.z}); } // the middle of the map looks DOWN, where lamps shine; the seams are up
static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

int main(int argc, char** argv) {
  std::string dir = argc > 1 ? argv[1] : "build/afterglow"; float step = argc > 2 ? atof(argv[2]) : 1; int rays = argc > 3 ? atoi(argv[3]) : 384; bool doLamps = argc <= 4 || atoi(argv[4]); int cap = argc > 5 ? atoi(argv[5]) : 6;
  double t0 = now(); auto bin = load<uint8_t>(dir + "/scene.bin"); auto ms = load<double>(dir + "/meshes.bin"); auto lf = load<float>(dir + "/lights.bin");
  { FILE* h = fopen((dir + "/scene.json").c_str(), "r"); char b[2048] = {0}; if (fread(b, 1, 2047, h) == 0) return 1; fclose(h); char* p = strstr(b, "\"moon\":["); if (p) sscanf(p + 8, "%f,%f,%f,%f,%f,%f", &moonDir.x, &moonDir.y, &moonDir.z, &moonCol.x, &moonCol.y, &moonCol.z); }
  for (size_t i = 0; i + 7 < lf.size(); i += 8) lights.push_back({{lf[i], lf[i + 1], lf[i + 2]}, lf[i + 3], {lf[i + 4], lf[i + 5], lf[i + 6]}, lf[i + 7]});
  for (size_t k = 0; k < lights.size(); k++) { auto& l = lights[k]; for (int j = std::max(0, int((l.p.z - l.r - GZ) / CELL)); j <= std::min(GH - 1, int((l.p.z + l.r - GZ) / CELL)); j++) for (int i = std::max(0, int((l.p.x - l.r - GX) / CELL)); i <= std::min(GW - 1, int((l.p.x + l.r - GX) / CELL)); i++) cells[j * GW + i].push_back(k); }
  RTCDevice dev = rtcNewDevice(nullptr); scene = rtcNewScene(dev);
  vector<V> vb[2]; vector<uint32_t> ib[2]; vector<Tri> tb[2];
  for (size_t m = 0; m + 8 < ms.size(); m += 9) {
    size_t off = ms[m], nv = ms[m + 1], ni = ms[m + 2]; int side = ms[m + 3], flip = ms[m + 4], lamp = ms[m + 5]; V em{(float)ms[m + 6], (float)ms[m + 7], (float)ms[m + 8]};
    const float* P = (const float*)&bin[off]; const uint8_t* C = &bin[off + nv * 12]; const uint32_t* I = (const uint32_t*)&bin[off + nv * 16]; uint32_t base[2] = {(uint32_t)vb[0].size(), (uint32_t)vb[1].size()}; bool put[2] = {false, false};
    auto need = [&](int k) { if (!put[k]) { put[k] = true; for (size_t i = 0; i < nv; i++) vb[k].push_back({P[i * 3], P[i * 3 + 1], P[i * 3 + 2]}); } };
    for (size_t i = 0; i + 2 < ni; i += 3) { uint32_t a = I[i], b = I[i + 1], c = I[i + 2]; if (flip) std::swap(b, c); const uint8_t* q = C + a * 4; int tag = q[3], k = (lamp || tag == 255) ? 1 : 0; need(k); V al{q[0] / 255.f, q[1] / 255.f, q[2] / 255.f}; al = al * al; V e = em; if (tag == 10) e = {.34f, .17f, .065f}; if (tag == 17) e = {.5f, .3f, .14f}; al = {std::min(al.x, .88f), std::min(al.y, .88f), std::min(al.z, .88f)};
      ib[k].push_back(base[k] + a); ib[k].push_back(base[k] + b); ib[k].push_back(base[k] + c); tb[k].push_back({al, e, uint8_t(side == 2)}); } }
  for (int k = 0; k < 2; k++) { RTCGeometry g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE); vb[k].push_back({}); if (ib[k].empty()) ib[k] = {0, 0, 0}, tb[k].push_back({}); rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, vb[k].data(), 0, 12, vb[k].size()); rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, ib[k].data(), 0, 12, ib[k].size() / 3); rtcSetGeometryMask(g, k ? LAMP : SOLID); rtcSetGeometryUserData(g, (void*)(intptr_t)(k ? tb[0].size() : 0)); rtcCommitGeometry(g); rtcAttachGeometryByID(scene, g, k); rtcReleaseGeometry(g); }
  tris = tb[0]; tris.insert(tris.end(), tb[1].begin(), tb[1].end()); rtcSetSceneBuildQuality(scene, RTC_BUILD_QUALITY_HIGH); rtcCommitScene(scene);
  if (rtcGetDeviceError(dev) != RTC_ERROR_NONE) { fprintf(stderr, "embree error\n"); return 1; }
  printf("%zu triangles (%zu glowing), %zu lamps, ready in %.1f s\n", tris.size(), tb[1].size(), lights.size(), now() - t0);

  if (doLamps) { // ---------------- lamps: how far the light gets, sqrt-free 8 bits of the lamp's own radius
    t0 = now(); struct Head { float x, y, z, r; uint32_t res, off; }; vector<Head> H; uint32_t off = 0; for (auto& l : lights) { uint32_t res = l.power / 62 * l.r >= 9 ? 128 : 64; H.push_back({l.p.x, l.p.y, l.p.z, l.r, res, off}); off += res * res; }
    vector<uint8_t> D(off); std::atomic<size_t> skipped{0};
    par(H.size(), 4, [&](int i) { auto& h = H[i]; Rng g(i + 1); for (uint32_t y = 0; y < h.res; y++) for (uint32_t x = 0; x < h.res; x++) {
      float acc = 0; const int S = 4; for (int s = 0; s < S; s++) { V d = octDir((x + (s % 2 + .5f) / 2) / h.res, (y + (s / 2 + .5f) / 2) / h.res), o{h.x, h.y, h.z}; float t = h.r; Hit a;
        if (trace(o, d, 0, h.r, SOLID, a)) { t = a.t; if (t < 1.2f) { // the lantern's own plates, hooks and brackets, or a wall? Past a wall one is inside the house and sees
            Hit b; bool far = trace(o, d, 1.2f, h.r, SOLID, b); // the next surface from its back; past a floor there is nothing
            t = far ? (b.back ? a.t : b.t) : d.y < -.15f ? a.t : h.r; if (t == a.t) skipped++; } }
        acc += t; }
      D[h.off + y * h.res + x] = (uint8_t)std::min(255.f, std::floor(acc / S / h.r * 255 + .5f)); } });
    printf("lamps: %.1f s\n", now() - t0); save(dir + "/lamps.bin", D.data(), D.size()); save(dir + "/lamps.head", H.data(), H.size() * sizeof(Head));
  }

  // -------------------------------- key lamps and the rest
  // No 4 m cell may hold more than `cap` lamps the page has to shade per pixel: in crowded places the ones that matter
  // least there give ALL their light to the volume (neon tubes, fairy lights: soft light anyway).
  const float VX = -100, VY = -11, VZ = -104, VW = 200, VH = 48, VD = 204; vector<uint8_t> minor(lights.size());
  { struct Q { int l; float w; }; vector<vector<Q>> C(GW * GH); par(GW * GH, 8, [&](int c) { int i = c % GW, j = c / GW; for (int q : cells[c]) { const Light& l = lights[q]; int seen = 0, all = 0; for (int s = 0; s < 64; s++) { V p{GX + (i + (s % 4 + .5f) / 4) * CELL, l.p.y + ((s / 16 + .5f) / 2 - 1) * l.r, GZ + (j + (s / 4 % 4 + .5f) / 4) * CELL}; V d = p - l.p; if (dot(d, d) > l.r * l.r) continue; all++; seen += !blocked(p, l.p); }
      float cx = std::max(GX + i * CELL, std::min(l.p.x, GX + (i + 1) * CELL)) - l.p.x, cz = std::max(GZ + j * CELL, std::min(l.p.z, GZ + (j + 1) * CELL)) - l.p.z, d2 = cx * cx + cz * cz; if (d2 >= l.r * l.r) continue; float share = all ? float(seen) / all : 0; if (share < .012f) continue; float w = 1 - std::pow(d2 / (l.r * l.r), 2.f); C[c].push_back({q, lum(l.c) * w * w * std::sqrt(share) / (d2 + 4)}); } std::sort(C[c].begin(), C[c].end(), [](Q a, Q b) { return a.w > b.w; }); });
    int over0 = 0, over1 = 0; for (auto& c : C) over0 += (int)c.size() > cap;
    for (int round = 0; round < 4000; round++) { vector<float> bad(lights.size()), good(lights.size()); bool any = false; for (auto& c : C) { int k = 0; for (auto& q : c) { if (minor[q.l]) continue; if (k++ >= cap) { bad[q.l] += 1; any = true; } else good[q.l] += q.w; } } if (!any) break; int best = -1; float bs = 0; for (size_t i = 0; i < lights.size(); i++) { const Light& l = lights[i]; if (!bad[i] || l.p.x < VX + 3 || l.p.x > VX + VW - 3 || l.p.z < VZ + 3 || l.p.z > VZ + VD - 3 || l.p.y < VY + 1 || l.p.y > VY + VH - 8) continue; float s = bad[i] / (good[i] + .02f * lum(l.c) + 1e-3f); if (s > bs) { bs = s; best = i; } } if (best < 0) break; minor[best] = 1; }
    size_t n = 0; for (auto m : minor) n += m; float used = 0, of = 0; for (auto& c : C) { int k = 0; for (auto& q : c) k += !minor[q.l]; over1 += k > cap; if (k) { used += k; of++; } } printf("%zu of %zu lamps go into the volume; cells over %d: %d -> %d; mean %.1f a cell\n", n, lights.size(), cap, over0, over1, used / of); }
  { char nm[64]; snprintf(nm, 64, "/minor_%d.bin", int(step)); save(dir + nm, minor.data(), minor.size()); }

  // -------------------------------- the volume
  const float x0 = -100, y0 = -11, z0 = -104; int W = int(200 / step), HY = int(48 / step), DZ = int(204 / step); size_t N = size_t(W) * HY * DZ;
  vector<V> E(N), Dr(N); vector<float> Sky(N), Glow(N); vector<uint8_t> ok(N); t0 = now();
  par(N, 64, [&](int i) { int x = i % W, y = (i / W) % HY, z = i / W / HY; V p{x0 + (x + .5f) * step, y0 + (y + .5f) * step, z0 + (z + .5f) * step}; Rng g(i + 77); V sum; V dirL; float sky = 0, back = 0, w = 0; int near = 0;
    for (int s = 0; s < rays; s++) { float u = (s + g.f()) / rays, a = 2 * PI * (s * .61803398875f + g.f() * .1f), yy = 1 - 2 * u, r = std::sqrt(std::max(0.f, 1 - yy * yy)); V d{r * std::cos(a), yy, r * std::sin(a)}; bool sk, bk; V o = p; V L = radiance(o, d, g, sk, bk); float l = lum(L); if (l > 6) L = L * (6 / l); sum = sum + L; dirL = dirL + d * lum(L); if (sk && d.y > 0) sky += d.y; if (d.y > 0) w += d.y; if (bk) back++; }
    (void)near; E[i] = sum * (PI / rays); Sky[i] = sky / w; ok[i] = back / rays < .22f; V dl = dirL * (PI / rays);
    // what hangs in the air here is lit by the lamps themselves too
    float gl = 0; int ci = int((p.x - GX) / CELL), cj = int((p.z - GZ) / CELL); if (ci >= 0 && cj >= 0 && ci < GW && cj < GH) for (int q : cells[cj * GW + ci]) { V d = lights[q].p - p; float d2 = dot(d, d); float f = fall(d2, lights[q].r * lights[q].r); if (f <= 0) continue; if (!blocked(p, lights[q].p)) gl += lum(lights[q].c) * f;
      if (minor[q] && ok[i]) { V e, ed; int n = 0; for (int s = 0; s < 8; s++) { V o = p + V{(g.f() - .5f) * step, (g.f() - .5f) * step, (g.f() - .5f) * step} * .8f; if (s && blocked(o, p + (p - o) * .01f)) continue; n++; V t = lights[q].p - o; float t2 = dot(t, t), k = fall(t2, lights[q].r * lights[q].r); if (k <= 0 || blocked(o, lights[q].p)) continue; e = e + lights[q].c * k; ed = ed + norm(t) * (lum(lights[q].c) * k); } if (n) { E[i] = E[i] + e * (.3f / n); dl = dl + ed * (.3f / n); } } }
    float le = lum(E[i]); Dr[i] = le > 1e-6f ? dl * (2 / le) : V{}; Glow[i] = gl + lum(E[i]); });
  size_t bad = 0; for (auto k : ok) bad += !k; printf("volume %dx%dx%d, %d rays: %.1f s, %.0f%% inside solids\n", W, HY, DZ, rays, now() - t0, 100. * bad / N);
  for (int pass = 0; pass < 5; pass++) { auto ok2 = ok; auto E2 = E, D2 = Dr; auto S2 = Sky, G2 = Glow; par(DZ, 1, [&](int z) { for (int y = 0; y < HY; y++) for (int x = 0; x < W; x++) { size_t i = (size_t(z) * HY + y) * W + x; if (ok[i]) continue; V e, d; float s = 0, gl = 0, n = 0; for (int k = 0; k < 27; k++) { int a = x + k % 3 - 1, b = y + k / 3 % 3 - 1, c = z + k / 9 - 1; if (a < 0 || b < 0 || c < 0 || a >= W || b >= HY || c >= DZ) continue; size_t j = (size_t(c) * HY + b) * W + a; if (!ok[j]) continue; float w = k == 4 || k == 10 || k == 12 || k == 14 || k == 16 || k == 22 ? 2 : 1; e = e + E[j] * w; d = d + Dr[j] * w; s += Sky[j] * w; gl += Glow[j] * w; n += w; } if (n > 0) { E2[i] = e * (1 / n); D2[i] = d * (1 / n); S2[i] = s / n; G2[i] = gl / n; ok2[i] = 1; } } }); E = E2; Dr = D2; Sky = S2; Glow = G2; ok = ok2; }
  auto lg = [](float v) { return (uint8_t)std::min(255.f, std::floor(std::log2(1 + 40 * std::max(0.f, v)) / std::log2(1 + 40 * 32.f) * 255 + .5f)); }; auto sn = [](float v) { return (uint8_t)std::floor(std::min(1.f, std::max(-1.f, v)) * 127 + 128.5f); };
  vector<uint8_t> out(N * 8); V avg; for (size_t i = 0; i < N; i++) { uint8_t* a = &out[i * 4]; a[0] = lg(E[i].x); a[1] = lg(E[i].y); a[2] = lg(E[i].z); a[3] = uint8_t(std::min(1.f, Sky[i]) * 255 + .5f); uint8_t* b = &out[N * 4 + i * 4]; b[0] = sn(Dr[i].x / 2); b[1] = sn(Dr[i].y / 2); b[2] = sn(Dr[i].z / 2); b[3] = lg(Glow[i]); avg = avg + E[i]; }
  printf("mean bounce %.3f %.3f %.3f\n", avg.x / N, avg.y / N, avg.z / N); char name[64]; snprintf(name, 64, "/volume_%d.bin", int(step)); save(dir + name, out.data(), out.size()); return 0;
}
