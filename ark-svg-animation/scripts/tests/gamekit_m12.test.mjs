// gamekit 1.5.0：年節題材圖示 yuanbao／lantern／firecracker／cash／orange（aidev 捕魚福星高分符號回貢）。
// 只增不改：1.0.0 既有圖示的快照在 humanoid.test.mjs（snapshot-1.0.0.json）照驗；新圖示另鎖 snapshot-1.5.0-icons.json。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { asset, THEMES } from '../gamekit.mjs';
import { ICON_NAMES, ICON_ADDED } from '../kit/slot.mjs';
import { verifyKit } from '../verify_svg.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const NEW = ['yuanbao', 'lantern', 'firecracker', 'cash', 'orange'];
const SNAP = JSON.parse(readFileSync(path.join(here, 'fixtures/snapshot-1.5.0-icons.json'), 'utf8')).icons;
const hashOf = (n) => {
  const all = [];
  for (const theme of Object.keys(THEMES)) for (const profile of ['texture', 'flat']) {
    all.push(asset('icon', { name: n, theme, profile }).svg);
    all.push(asset('icon', { name: n, theme, profile, plate: 'circle', size: 96 }).svg);
  }
  return createHash('sha256').update(JSON.stringify(all)).digest('hex').slice(0, 16);
};

test('5 個年節圖示都登錄、標記 1.5.0，舊的 17 個仍在且排在前面', () => {
  for (const n of NEW) { assert.ok(ICON_NAMES.includes(n), n); assert.equal(ICON_ADDED[n], '1.5.0'); }
  assert.deepEqual(ICON_NAMES.slice(0, 17), ['crown', 'gem', 'chest', 'coin', 'key', 'bell', 'trophy', 'star', 'seven', 'goldbar', 'clover', 'heart', 'lens', 'doc', 'dice', 'chart', 'gamepad']);
});

test('verifyKit icon（確定性、預算、flat、換 theme）全綠，含新圖示', () => {
  const r = verifyKit({ kinds: ['icon'] });
  assert.equal(r.ok, true, r.problems.slice(0, 5).join('\n'));
});

test('新圖示彼此不同、也不等於任何舊圖示；底板版（plate circle）可用', () => {
  const svgs = ICON_NAMES.map((name) => asset('icon', { name }).svg);
  assert.equal(new Set(svgs).size, svgs.length);
  for (const n of NEW) {
    const out = asset('icon', { name: n, plate: 'circle', size: 96 });
    assert.equal(out.meta.w, 96);
    assert.match(out.svg, /^<svg[^>]+viewBox="0 0 96 96"/);
  }
});

test('新圖示逐位元組快照（之後改造型要升版號並重產快照）', () => {
  for (const n of NEW) assert.equal(hashOf(n), SNAP[n], `${n} 造型變了`);
});
