/* sfmt-rand — SFMT19937 逐位元移植（對照 slot_math_squad C++ SFMT.c 非 SIMD 路徑；Go 版見各款 quicktest/engine/portkit/sfmt.go）。
 * 用於與「C++ 移植的 Go 快測」逐局對照：C++ RANDOM(n) = getRandom = gen_rand32() % n（n = 0 回 0 且不耗亂數，同 TwisterRandomizer::randomInt）。
 * 用法：const r = SfmtRand.create(seed); r.int(n)  // = portkit NewRNG(seed).Intn(n)；r.calls = 累計耗用次數（對照 portkit RNG.Calls）
 * 128-bit 位移（SL2 = SR2 = 1 byte）以 4 個 uint32 字組實作，不用 BigInt。
 */
(function (root) {
  'use strict';
  const N = (19937 / 128 | 0) + 1, N32 = N * 4, POS1 = 122, SL1 = 18, SR1 = 11;
  const MSK = [0xdfffffef, 0xddfecb7f, 0xbffaffff, 0xbffffff6], PARITY = [0x00000001, 0, 0, 0x13c9e684];

  function create(seed) {
    const s = new Uint32Array(N32);
    s[0] = seed >>> 0;
    for (let i = 1; i < N32; i++) { const p = s[i - 1]; s[i] = (Math.imul(1812433253, (p ^ (p >>> 30)) >>> 0) + i) >>> 0; }
    // period_certification
    let inner = 0;
    for (let i = 0; i < 4; i++) inner ^= s[i] & PARITY[i];
    for (let i = 16; i > 0; i >>= 1) inner ^= inner >>> i;
    if ((inner & 1) !== 1) {
      outer: for (let i = 0; i < 4; i++) {
        let work = 1;
        for (let j = 0; j < 32; j++) { if ((work & PARITY[i]) !== 0) { s[i] = (s[i] ^ work) >>> 0; break outer; } work = (work << 1) >>> 0; }
      }
    }
    let idx = N32;
    function recursion(ri, ai, bi, ci, di) {
      // x = a << 8（128-bit）；y = c >> 8（128-bit）
      const x0 = (s[ai] << 8) >>> 0, x1 = ((s[ai + 1] << 8) | (s[ai] >>> 24)) >>> 0, x2 = ((s[ai + 2] << 8) | (s[ai + 1] >>> 24)) >>> 0, x3 = ((s[ai + 3] << 8) | (s[ai + 2] >>> 24)) >>> 0;
      const y0 = ((s[ci] >>> 8) | (s[ci + 1] << 24)) >>> 0, y1 = ((s[ci + 1] >>> 8) | (s[ci + 2] << 24)) >>> 0, y2 = ((s[ci + 2] >>> 8) | (s[ci + 3] << 24)) >>> 0, y3 = s[ci + 3] >>> 8;
      const X = [x0, x1, x2, x3], Y = [y0, y1, y2, y3];
      for (let k = 0; k < 4; k++) s[ri + k] = (s[ai + k] ^ X[k] ^ ((s[bi + k] >>> SR1) & MSK[k]) ^ Y[k] ^ (s[di + k] << SL1)) >>> 0;
    }
    function genAll() {
      let r1 = (N - 2) * 4, r2 = (N - 1) * 4, i = 0;
      for (; i < N - POS1; i++) { recursion(i * 4, i * 4, (i + POS1) * 4, r1, r2); r1 = r2; r2 = i * 4; }
      for (; i < N; i++) { recursion(i * 4, i * 4, (i + POS1 - N) * 4, r1, r2); r1 = r2; r2 = i * 4; }
    }
    const r = {
      seed: seed >>> 0, calls: 0,
      u32() { if (idx >= N32) { genAll(); idx = 0; } return s[idx++]; },
      int(n) { if (!n) return 0; r.calls++; return r.u32() % n; },        // RANDOM(n)
      float() { r.calls++; return r.u32() / 4294967296; },               // 本款數學流不用；保留介面
    };
    return r;
  }
  const api = { create };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.SfmtRand = api;
})(typeof self !== 'undefined' ? self : globalThis);
