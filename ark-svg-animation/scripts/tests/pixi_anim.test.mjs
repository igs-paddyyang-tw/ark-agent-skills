// pixi_anim.mjs 驗收（1.6.0）：一張圖＋動作 → 逐格 PNG → 圖集 → PixiJS AnimatedSprite。每項反證會紅。
// 需要 headless Chromium（findChrome）；PixiJS 解析另需 ARK_SVGA_PIXI=<pixi.min.js>。缺了就明說跳過。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { buildAnim, checkAnim, encodePng, gridLayout, loadSource, MAX_TEXTURE, MOTIONS, motionFrames } from '../pixi_anim.mjs';
import { decodePng, findChrome, pixiParse } from '../sheet.mjs';

const chrome = findChrome();
const pixi = process.env.ARK_SVGA_PIXI;

test('逐格 SVG：四種動作、格數、確定性、相鄰格不同（不需瀏覽器）', () => {
  const src = loadSource({ kind: 'badge', spec: { type: 'wild' } });
  for (const m of MOTIONS) {
    const a = motionFrames(src, m, 8), b = motionFrames(src, m, 8);
    assert.equal(a.frames.length, 8, m);
    assert.deepEqual(a.frames, b.frames, `${m} 同參數逐位元組相同`);
    assert.notEqual(a.frames[0], a.frames[2], `${m} 要真的有動`);
    assert.ok(a.w > src.w && a.h > src.h, `${m} 畫布留邊`);
  }
  assert.throws(() => motionFrames(src, 'dance'), /motion 只能是/);
});

test('圖集排版：每邊 ≤ 4096、多列；單格超過上限要丟錯（不需瀏覽器）', () => {
  const cells = Array.from({ length: 12 }, (_, i) => ({ key: `k${i}` }));
  const lay = gridLayout(cells, 348, 348, 2);
  assert.ok(lay.width * 2 <= MAX_TEXTURE && lay.height * 2 <= MAX_TEXTURE, `${lay.width * 2}×${lay.height * 2}`);
  assert.ok(lay.rows > 1, '12 格 × 696 px 一列會超過 4096 → 要分多列');
  assert.equal(new Set(lay.cells.map((c) => `${c.x},${c.y}`)).size, 12, '格子不重疊');
  assert.throws(() => gridLayout(cells, 2100, 300, 2), /超過 4096/);
});

test('PNG 編碼：編了能解回同樣的像素（不需瀏覽器）', () => {
  const px = Buffer.from([255, 0, 0, 255, 0, 255, 0, 128, 0, 0, 255, 0, 9, 9, 9, 9]);
  const img = decodePng(encodePng(2, 2, px));
  assert.equal(img.w, 2); assert.equal(img.bpp, 4); assert.ok(img.px.equals(px));
});

test('來源：SVG 含 script 拒絕；PNG 只內嵌不描形（不需瀏覽器）', () => {
  const dir = mkdtempSync(path.join(tmpdir(), 'svga-pa-src-'));
  writeFileSync(path.join(dir, 'bad.svg'), '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><script>x()</script></svg>');
  assert.throws(() => loadSource({ svg: path.join(dir, 'bad.svg') }), /script/);
  writeFileSync(path.join(dir, 'dot.png'), encodePng(2, 2, Buffer.alloc(16, 200)));
  const s = loadSource({ png: path.join(dir, 'dot.png') });
  assert.equal(s.w, 2); assert.match(s.inner, /^<image href="data:image\/png;base64,/);
});

test('整條流程：產出通過；刪逐格 PNG／尺寸不符必紅、空資料夾不是通過', { skip: chrome ? false : '找不到 headless Chromium —— 跳過（不是通過）' }, () => {
  const dir = mkdtempSync(path.join(tmpdir(), 'svga-pa-'));
  const r = buildAnim({ out: dir, source: { kind: 'badge', spec: { type: 'wild' } }, motion: 'win', frames: 8, scale: 1, chrome });
  assert.equal(r.manifest.frames, 8);
  assert.deepEqual(checkAnim(dir), []);
  if (pixi) assert.deepEqual(pixiParse(dir, [r.name], pixi, chrome), []);
  const jp = path.join(dir, r.manifest.sheet), j = JSON.parse(readFileSync(jp, 'utf8'));
  writeFileSync(jp, JSON.stringify({ ...j, meta: { ...j.meta, size: { w: j.meta.size.w + 3, h: j.meta.size.h } } }));
  assert.ok(checkAnim(dir).some((m) => m.includes('≠ JSON')), '尺寸不符要紅');
  writeFileSync(jp, JSON.stringify(j));
  unlinkSync(path.join(dir, r.manifest.files[3]));
  assert.ok(checkAnim(dir).some((m) => m.includes('缺逐格 PNG')), '少一格要紅');
  assert.ok(checkAnim(mkdtempSync(path.join(tmpdir(), 'svga-pa-empty-')))[0].includes('範圍是空的'), '空資料夾不是通過');
});
