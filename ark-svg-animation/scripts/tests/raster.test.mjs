// raster.mjs（1.9.0）：引擎選擇、極值切線、PNG 編解碼、與 Chromium 的像素比對；每項反證會紅。
// resvg（選用套件）或 Chromium 缺了就明說跳過，不是通過。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { browserOnly, decodePng, encodePng, findChrome, pickEngine, rasterize, resvgKind, tightPath } from '../raster.mjs';
import { cases, diffPng, verdict } from '../raster_compare.mjs';
import { exportPng } from '../export_png.mjs';
import { buildSheets, checkSheet } from '../sheet.mjs';
import { buildAnim, checkAnim } from '../pixi_anim.mjs';

const chrome = findChrome(), dir = mkdtempSync(path.join(tmpdir(), 'svga-raster-t-')), here = path.dirname(fileURLToPath(import.meta.url));
const needR = { skip: resvgKind ? false : '沒有安裝 resvg —— 跳過（不是通過）' };
const needBoth = { skip: resvgKind && chrome ? false : '需要 resvg 與 Chromium —— 跳過（不是通過）' };
const svg = (inner, w = 40, h = 40) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${inner}</svg>`;
const one = (s, w = 40, h = 40) => ({ width: w, height: h, cells: [{ x: 0, y: 0, w, h, svg: s }] });

test('只有瀏覽器畫得對的內容要認得；一般圖形不可誤判', () => {
  for (const s of ['<text>A</text>', '<foreignObject/>', '<animate attributeName="x"/>', '<style>@import "a.css"</style>', '<image href="https://x/y.png"/>', '<rect fill="url(other.svg#g)"/>', '<rect style="fill:var(--c)"/>']) assert.ok(browserOnly(svg(s)), s);
  for (const s of ['<rect fill="url(#g)"/>', '<use href="#a"/>', '<image href="data:image/png;base64,AAAA"/>', '<path d="M0,0 L1,1"/>']) assert.equal(browserOnly(svg(s)), null, s);
});

test('引擎選擇：錯的名稱要報錯；舊介面給 chrome 路徑就用 Chromium', () => {
  assert.throws(() => pickEngine([], { engine: 'cairo' }), /只能是/);
  assert.equal(pickEngine([svg('')], { engine: 'auto', chrome: '/x/chrome' }).engine, 'chrome');
});
test('auto 用 resvg；含 <text> 不用 resvg；指定 resvg 又含 <text> 要報錯', needR, () => {
  assert.equal(pickEngine([svg('<rect/>')], { engine: 'auto' }).engine, 'resvg');
  assert.notEqual(pickEngine([svg('<text>A</text>')], { engine: 'auto' }).engine, 'resvg');
  assert.throws(() => pickEngine([svg('<text>A</text>')], { engine: 'resvg' }), /<text>/);
});

test('極值切線：切開後端點不變；沒有曲線或看不懂的原樣返回', () => {
  assert.equal(tightPath('M0,0 L5,5 Z'), 'M0,0 L5,5 Z');
  assert.equal(tightPath('M0,0 C1,1'), 'M0,0 C1,1');
  assert.equal(tightPath('M0,0 C0,0 1,1 1,1'), 'M0,0 C0,0 1,1 1,1');
  const t = tightPath('M0,0 C100,0 100,80 0,80 Z');
  assert.equal(t, 'M0,0C50,0 75,20 75,40C75,60 50,80 0,80Z');
  assert.equal(tightPath('m0,0 c100,0 100,80 0,80 z'), t, '相對座標要得到同一條');
  assert.ok(tightPath('M0,0 Q50,50 0,100 T0,200').includes('C'));
});
test('切線不改形狀：純色填滿前後逐像素幾乎相同', needR, () => {
  for (const [i, d] of ['M5,5 C60,5 -20,35 35,35 Z', 'M5,20 S20,-10 35,20 S10,50 5,20Z', 'M5,20 q15,-30 30,0 t-30,0z'].entries()) {
    const f = [d, tightPath(d)].map((x, k) => { const p = path.join(dir, `shape${i}${k}.png`); rasterize(one(svg(`<path fill="#f00" d="${x}"/>`)), 4, p, { engine: 'resvg', strict: true }); return readFileSync(p); });
    assert.notEqual(tightPath(d), d, '這條路徑要真的被切到');
    const r = diffPng(...f); assert.ok(r.ink > 500 && verdict(r), JSON.stringify(r));
  }
});

test('PNG 編解碼來回相同（三種 filter 都用到）', () => {
  const w = 16, h = 12, px = Buffer.alloc(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w * 4; x++) px[y * w * 4 + x] = y < 4 ? (x * 7) & 255 : y < 8 ? (y * 31) & 255 : (x * x * 13 + y * 7) & 255;
  const d = decodePng(encodePng(w, h, px));
  assert.deepEqual([d.w, d.h, d.bpp], [w, h, 4]); assert.ok(d.px.equals(px));
});

test('比對規則：成片差異必紅、空白必紅、相同必綠', () => {
  const W = 40, im = (f) => { const p = Buffer.alloc(W * W * 4); for (let i = 0; i < W * W; i++) p.set(f(i % W, Math.floor(i / W)), i * 4); return encodePng(W, W, p); };
  const red = im(() => [255, 0, 0, 255]);
  assert.ok(verdict(diffPng(red, red)));
  assert.ok(!verdict(diffPng(red, im((x, y) => (x < 2 && y < 2 ? [0, 0, 255, 255] : [255, 0, 0, 255])))), '2×2 成片要紅');
  assert.ok(!verdict(diffPng(im(() => [0, 0, 0, 0]), im(() => [0, 0, 0, 0]))), '兩張都空白不是通過');
});

test('兩個引擎抽樣一致；反證：不切極值，NEMO 的漸層要紅', needBoth, () => {
  const all = cases(); assert.ok(all.length > 150, `只列出 ${all.length} 組，範圍不對`);
  for (const id of ['fish-NEMO', 'kit-win_banner-0', 'anim-png-win']) {
    const c = all.find((x) => x.id === id), a = path.join(dir, 'r.png'), b = path.join(dir, 'c.png');
    assert.ok(c, `找不到 ${id}`);
    rasterize(c.lay, c.scale, a, { engine: 'resvg', strict: true }); rasterize(c.lay, c.scale, b, { engine: 'chrome', chrome });
    const d = diffPng(readFileSync(a), readFileSync(b)); assert.ok(verdict(d), `${id} ${JSON.stringify(d)}`);
  }
  // 把漸層改名藏起來 → tighten 不作用，重現 resvg 原本的錯
  const src = readFileSync(path.join(here, '../raster.mjs'), 'utf8').replace('tighten(standalone(c))', 'standalone(c)');
  assert.ok(src.includes('Resvg(standalone(c)'), '反證用的替換沒有命中');
  const bad = path.join(here, `../.raster-neg-${process.pid}.mjs`), c = all.find((x) => x.id === 'fish-NEMO'), a = path.join(dir, 'neg.png'), b = path.join(dir, 'pos.png');
  writeFileSync(bad, src);
  try { execFileSync(process.execPath, ['--input-type=module', '-e', `const m=await import(${JSON.stringify(`file://${bad}`)});let s='';for await(const x of process.stdin)s+=x;const c=JSON.parse(s);m.rasterize(c.lay,c.scale,${JSON.stringify(a)},{engine:'resvg',strict:true})`], { input: JSON.stringify(c) }); }
  finally { execFileSync(process.execPath, ['-e', `require('fs').unlinkSync(${JSON.stringify(bad)})`]); }
  rasterize(c.lay, c.scale, b, { engine: 'chrome', chrome });
  assert.ok(diffPng(readFileSync(a), readFileSync(b)).solid > 100, '拿掉切線要看得到成片差異');
});

test('resvg 畫到一半出錯 → 改用 Chromium，照樣產出；指定 resvg 則報錯', needBoth, () => {
  const broken = one('這不是 SVG'), p = path.join(dir, 'fb.png');
  assert.throws(() => rasterize(broken, 1, p, { engine: 'resvg', strict: true }), /resvg 畫不出/);
  const pick = { engine: 'resvg' }; assert.equal(rasterize(broken, 1, p, pick), 'chrome'); assert.equal(pick.engine, 'chrome');
});

test('小數寬高不拉伸；fit 撐滿；同參數逐位元組相同', needR, () => {
  const p = path.join(dir, 'frac.png'), s = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10.4 10" width="10.4" height="10"><rect x="5" width="2" height="10"/></svg>';
  rasterize(one(s, 11, 10), 10, p, { engine: 'resvg', strict: true });
  const d = decodePng(readFileSync(p)), al = (x) => d.px[(50 * d.w + x) * 4 + 3];
  assert.deepEqual([d.w, al(49), al(50), al(69), al(70)], [110, 0, 255, 255, 0], '矩形要剛好在 50～69');
  const f = ['a', 'b'].map((n) => { const o = path.join(dir, `${n}.png`), r = exportPng({ kind: 'icon', spec: { name: 'yuanbao' }, out: o, size: 128, engine: 'resvg' }); assert.equal(r.engine, 'resvg'); assert.equal(r.edge, 0); return readFileSync(o); });
  assert.ok(f[0].equals(f[1]));
});

test('圖集與 PixiJS 動畫走 resvg：既有驗收全過', needR, () => {
  const a = path.join(dir, 'sheets'), b = path.join(dir, 'anim');
  const r = buildSheets({ out: a, names: ['NEMO', 'BOMB_CRAB'], length: 80, scale: 2, engine: 'resvg' });
  assert.equal(r.engine, 'resvg'); for (const n of r.built) assert.deepEqual(checkSheet(a, n), []);
  assert.equal(buildAnim({ out: b, source: { kind: 'badge', spec: { type: 'wild' } }, engine: 'resvg' }).engine, 'resvg');
  assert.deepEqual(checkAnim(b), []);
});

test('CLI：兩個引擎都沒有 → exit 3，不產檔', () => {
  const o = path.join(dir, 'none.png');
  const r = spawnSync(process.execPath, [path.join(here, '../export_png.mjs'), '--kind', 'icon', '--out', o], { encoding: 'utf8', env: { HOME: dir, PATH: '/nonexistent', ARK_SVGA_RESVG: dir } });
  assert.equal(r.status, 3, r.stderr); assert.match(r.stderr, /npm i --prefix/); assert.throws(() => readFileSync(o));
});
