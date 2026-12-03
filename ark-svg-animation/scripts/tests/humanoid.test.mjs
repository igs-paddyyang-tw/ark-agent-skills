// 1.1.0 humanoid 側面人形＋dead 狀態＋外部外觀表：每個守門正反各測一次。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { creature, renderPhase, RIGS, SPECIES, VERSION } from '../svg_anim.mjs';
import { SAMPLES } from '../gamekit.mjs';
import { looksFromPixelTable, loadPixelTable, INK_PAL, BOSS_PAL } from '../looks.mjs';
import { checkSeam, checkDead, checkIdsUnique, checkSecurity, checkWellFormed, checkSize, verify, SAMPLE } from '../verify_svg.mjs';
import { mergeParts } from '../figure.mjs';
import { slimSvg } from '../draw.mjs';
import * as humanoid from '../rigs/humanoid.mjs';
import { snapshot, creatureHash } from './snapshot_lib.mjs';
import TABLE from './fixtures/pixel-table.sample.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const SNAP = JSON.parse(readFileSync(path.join(here, 'fixtures/snapshot-1.0.0.json'), 'utf8'));
const looks = looksFromPixelTable(TABLE);
const fig = (ref, extra = {}) => creature({ name: `T${ref}`, archetype: 'humanoid', params: { ref, ...(extra.params ?? {}) }, looks, ...extra });
const matrixOf = (svg) => /<g transform="matrix\(([^)]+)\)"/.exec(svg)?.[1].split(' ').map(Number);

// ── 只增不改：舊物種與 gamekit 輸出逐位元組不變 ─────────────────────────────────
test('快照：1.0.0 的 37 個物種名 × 5 變體 × 2 朝向 × 2 profile、gamekit 全部 kind —— 1.1.0 輸出逐位元組相同', () => {
  const now = snapshot(Object.keys(SNAP.creatures), Object.keys(SNAP.gamekit));
  assert.deepEqual(now.creatures, SNAP.creatures, '舊物種 SVG 變了 —— 1.1.0 只能新增，不能改既有輸出');
  assert.deepEqual(now.gamekit, SNAP.gamekit, 'gamekit SVG 變了');
  assert.equal(Object.keys(SNAP.gamekit).length, Object.keys(SAMPLES).length, '快照涵蓋全部 gamekit kind');
  // 反證：輸出只要差一點（體寬參數）雜湊就不同 → 快照真的抓得到改動
  assert.notEqual(creatureHash('NEMO'), (() => { const k = SPECIES.NEMO.params.bodyW; SPECIES.NEMO.params.bodyW = k + 0.01; try { return creatureHash('NEMO'); } finally { SPECIES.NEMO.params.bodyW = k; } })());
});

// ── 登錄與單一來源 ─────────────────────────────────────────────────────────
test('登錄：25 種殭屍＋屍王三段皆為 humanoid；ref 對 type；登錄表不帶任何外觀（單一來源在外觀表）', () => {
  const zs = Object.entries(SPECIES).filter(([n]) => n.startsWith('ZOMBIE_'));
  assert.equal(zs.length, 28);
  assert.equal(Object.keys(RIGS).length, 14);
  for (const [n, r] of zs) {
    assert.equal(r.archetype, 'humanoid', n);
    assert.equal(r.palette, undefined, `${n} 不可在技能裡寫外觀配色`);
    assert.deepEqual(Object.keys(r.params).filter((k) => !['ref', 'form', 'stage'].includes(k)), [], `${n} 只能有 ref／form／stage`);
  }
  assert.deepEqual(['normal', 'rage', 'fury'].map((s) => SPECIES[`ZOMBIE_KING${s === 'normal' ? '' : '_' + s.toUpperCase()}`].params.stage), ['normal', 'rage', 'fury']);
  assert.equal(new Set(zs.filter(([, r]) => r.params.ref !== 250).map(([, r]) => r.params.ref)).size, 25);
});

test('轉接器：色盤索引 → 色碼、cls → box、屍王與道具色取固定索引；索引越界或缺必要欄位就丟錯', () => {
  assert.equal(looks[903].stripe, TABLE.ZOMBIE_PAL[4]);
  assert.equal(looks[911].hat.band, TABLE.ZOMBIE_PAL[23]);
  assert.deepEqual(looks[934].box, [30, 36]);
  assert.equal(looks[902].pose, 'crawl');
  assert.equal(looks[950].form, 'boss');
  assert.equal(looks[950].skin, TABLE.ZOMBIE_PAL[BOSS_PAL.skin]);
  assert.equal(looks[901].ink.outline, TABLE.ZOMBIE_PAL[INK_PAL.outline]);
  assert.throws(() => looksFromPixelTable({ ...TABLE, ZOMBIES: [{ ...TABLE.ZOMBIES[0], shirt: 99 }] }), /色盤索引 99 不存在/);
  assert.throws(() => looksFromPixelTable({ ...TABLE, ZOMBIES: [{ ...TABLE.ZOMBIES[0], skin: 0 }] }), /缺 skin/);
  assert.throws(() => looksFromPixelTable({}), /需要/);
});

test('外觀表改色 → SVG 跟著變（真的從表讀，不是技能內建）；沒給表 → 中性預設、meta.look＝default', () => {
  const a = fig(901).frames.walk[0];
  const t2 = { ...TABLE, ZOMBIES: TABLE.ZOMBIES.map((z) => (z.type === 901 ? { ...z, shirt: 30 } : z)) };
  const b = creature({ name: 'T901', archetype: 'humanoid', params: { ref: 901 }, looks: looksFromPixelTable(t2) }).frames.walk[0];
  assert.notEqual(a, b);
  assert.match(b, new RegExp(TABLE.ZOMBIE_PAL[30]));
  const d = creature({ name: 'ZOMBIE_201' });
  assert.equal(d.meta.look, 'default');
  assert.equal(creature({ name: 'ZOMBIE_KING_FURY' }).meta.form, 'boss', '沒給表時屍王仍是 boss 型態（form 在登錄表）');
});

// ── 型態、狀態、尺寸 ───────────────────────────────────────────────────────
test('walk 4 格＋dead 2 格；viewBox＝像素格 × 5；型態依外觀表；確定性；flat 明確拒絕', () => {
  const o = fig(901);
  assert.equal(o.frames.walk.length, 4);
  assert.equal(o.frames.dead.length, 2);
  assert.deepEqual(o.meta.viewBox, [90, 120]);
  assert.equal(o.meta.version, VERSION);
  assert.deepEqual(creature({ name: 'T', archetype: 'humanoid', params: { ref: 902 }, looks }), creature({ name: 'T', archetype: 'humanoid', params: { ref: 902 }, looks }));
  assert.equal(fig(902).meta.form, 'crawl');
  assert.equal(fig(950).meta.form, 'boss');
  assert.equal(fig(950).meta.maxBytes, 8192);
  assert.throws(() => creature({ name: 'ZOMBIE_201', profile: 'flat' }), /不提供 flat/);
  assert.equal(fig(901, { frames: { walk: 6 } }).frames.walk.length, 6);
});

test('外觀表每一型（含屍王三段）：安全、結構、體積（一般 ≤ 4 KB、屍王 ≤ 8 KB）、接縫、dead', () => {
  const refs = [...TABLE.ZOMBIES.map((z) => z.type)];
  const all = [];
  for (const spec of [...refs.map((r) => ({ ref: r })), ...['normal', 'rage', 'fury'].map((stage) => ({ ref: 950, stage }))]) {
    const s = { name: `T${spec.ref}${spec.stage ?? ''}`, archetype: 'humanoid', params: spec, looks };
    const o = creature(s);
    for (const svg of [...o.frames.walk, ...o.frames.dead]) {
      assert.deepEqual([...checkSecurity(svg), ...checkWellFormed(svg), ...checkSize(svg, o.meta.maxBytes)], [], s.name);
      for (const [, ref] of svg.matchAll(/url\(#([^)]+)\)/g)) assert.ok(svg.includes(`id="${ref}"`), `${s.name} 懸空參照 ${ref}`);
    }
    assert.deepEqual(checkSeam(o.frames.walk, renderPhase(s, 1)), [], s.name);
    assert.deepEqual(checkDead(o.frames.dead, o.frames.walk), [], s.name);
    all.push(...o.frames.walk, ...o.frames.dead);
  }
  assert.deepEqual(checkIdsUnique(all), [], '同頁內嵌全部人形：id 不衝突');
});

// ── 守門反證 ───────────────────────────────────────────────────────────────
test('dead 守門：正常通過；少一格／兩格相同／等於行走格／沒有倒地變換 → 必紅', () => {
  const { walk, dead } = fig(901).frames;
  assert.deepEqual(checkDead(dead, walk), []);
  assert.ok(checkDead([dead[0]], walk)[0].includes('恰好 2 格'));
  assert.ok(checkDead([dead[0], dead[0]], walk).some((m) => m.includes('兩格相同')));
  assert.ok(checkDead([walk[0], dead[1]], walk).some((m) => m.includes('與某一格 walk 相同')));
  assert.ok(checkDead([dead[0].replace(/<g transform="matrix\([^)]+\)">/, '<g>'), dead[1]], walk).some((m) => m.includes('沒有整體倒地變換')));
  assert.ok(checkDead(dead.map((s) => s.replace(/viewBox="[^"]+"/, 'viewBox="0 0 1 1"')), walk).some((m) => m.includes('viewBox 不同')));
});

test('人形接縫守門：正常 walk 通過；步伐不是 2π 週期（t·0.75）必紅', () => {
  assert.deepEqual(checkSeam(fig(905).frames.walk, renderPhase({ name: 'T905', archetype: 'humanoid', params: { ref: 905 }, looks }, 1)), []);
  RIGS.badwalk = { ...humanoid, parts: (t, ...rest) => humanoid.parts(t * 0.75, ...rest) };
  try {
    const s = { name: 'T905', archetype: 'badwalk', params: { ref: 905 }, looks };
    assert.ok(checkSeam(creature(s).frames.walk, renderPhase(s, 1)).length > 0, '非週期步伐要紅');
  } finally { delete RIGS.badwalk; }
});

test('verify：內建樣本（含 28 種人形）--strict 全過；外觀表缺 ref → 警告、--strict 失敗', () => {
  const rep = verify(SAMPLE, { strict: true });
  assert.ok(rep.ok, rep.problems.slice(0, 5).join('\n'));
  assert.equal(rep.figures, 28);
  const bad = verify(['ZOMBIE_201'], { strict: true, looks: { 999: looks[901] } });
  assert.equal(bad.ok, false);
  assert.ok(bad.problems.some((p) => p.includes('外觀表裡沒有 ref 201')));
  assert.equal(verify(['ZOMBIE_201'], { strict: false, looks: { 999: looks[901] } }).ok, true, '非 strict 只是警告');
});

// ── 1.1.0 修的 4 個粗糙處（Q-S3） ──────────────────────────────────────────
const P = (ref, t, dead, extra = {}) => { const look = { ...looks[ref], ...extra }; const [w, h] = humanoid.boxOf(look); return humanoid.parts(t, look, w * 5, h * 5, dead); };
const bboxX = (list) => { let a = Infinity, b = -Infinity; for (const o of list) for (const [x] of o.pts ?? (o.d ?? []).filter((c) => c[0] !== 'Z').map(([, ...v]) => [v[v.length - 2]])) { a = Math.min(a, x); b = Math.max(b, x); } return [a, b]; };

test('修正 1：屍王倒地時背上只剩 2 件武器殘骸（行走時 5 件）', () => {
  // 背上的殘骸＝插在背側（起點 x ≤ 身體中線 95）、往上斜出的兩點直棒（斷劍、箭、斧柄、鋼筋、斷刃；只數內層色，不數外框）
  const weapons = (dead) => P(950, 0, dead).filter((o) => o.k === 'polyline' && o.stroke !== looks[950].ink.outline && o.pts.length === 2 && o.pts[0][0] <= 95 && o.pts[1][1] < o.pts[0][1] - 5).length;
  assert.ok(weapons(0) >= 5, `行走 ${weapons(0)}`);
  assert.ok(weapons(1) <= 2 && weapons(2) <= 2, `倒地 ${weapons(1)}／${weapons(2)}`);
});

test('修正 2：連環電鑽兩支鑽頭都伸出身體前緣、上下分開（第二支不被身體擋住）', () => {
  const parts = P(934, 0, 0);
  const shirt = parts.find((o) => o.k === 'path' && o.fill?.rg && o.d.some((c) => c[0] === 'C'));   // 胖身體（有肚子曲線）
  const bodyRight = bboxX([shirt])[1];
  const bits = parts.filter((o) => o.k === 'polygon' && o.pts.length === 3 && o.fill?.rg);
  assert.equal(bits.length, 2);
  for (const b of bits) assert.ok(Math.max(...b.pts.map((p) => p[0])) > bodyRight + 10, '鑽頭尖要在身體前緣外');
  const ys = bits.map((b) => b.pts[1][1]);
  assert.ok(Math.abs(ys[0] - ys[1]) > 15, `兩支鑽要上下分開（差 ${Math.abs(ys[0] - ys[1]).toFixed(1)}）`);
});

test('修正 3：爬行屍倒地有明顯變化 —— 第 1 格前傾 ≥ 10°、第 2 格翻成仰躺（matrix 行列式 < 0）', () => {
  const [d0, d1] = fig(902).frames.dead;
  const m0 = matrixOf(d0), m1 = matrixOf(d1);
  assert.ok(Math.abs((Math.atan2(m0[1], m0[0]) * 180) / Math.PI) >= 10, '第 1 格要看得出前傾');
  assert.ok(m1[0] * m1[3] - m1[1] * m1[2] < 0, '第 2 格要翻面（仰躺）');
  const w = matrixOf(fig(901).frames.dead[1]);
  assert.ok(w[0] * w[3] - w[1] * w[2] > 0, '站立型倒地是旋轉，不翻面');
});

test('修正 4：小孩殭屍條紋只有 3 條寬紋（0.1 預覽約 6 條細紋）', () => {
  const clip = P(903, 0, 0).find((o) => o.k === 'clip');
  const stripes = clip.children.filter((o) => o.k === 'polyline' && o.stroke === looks[903].stripe);
  assert.equal(stripes.length, 3);
  for (const s of stripes) assert.ok(s.sw >= 24 * 5 * 0.03, '寬紋');
});

// ── 瘦身與合併：不改外觀 ─────────────────────────────────────────────────────
test('slimSvg：描邊色／圓頭／筆寬提到根、座標 ≥ 10 取整數；mergeParts 只併無描邊同色與同色線', () => {
  const r = slimSvg('', '<path d="M12.34,5.67 L20.5,1" stroke="#14121a" stroke-width="2" stroke-linecap="round"/><circle cx="3.2" cy="40.6" r="0.5" fill="#ffffff"/>', '#14121a');
  assert.match(r.attrs, /stroke="#14121a"/);
  assert.match(r.body, /<path d="M12,5.67L21,1"\/>/);
  assert.match(r.body, /<circle cx="3.2" cy="41" r=".5" fill="#fff" stroke="none"\/>/);
  const m = mergeParts([
    { k: 'polygon', pts: [[0, 0], [1, 0], [1, 1]], fill: '#111111' }, { k: 'polygon', pts: [[2, 0], [3, 0], [3, 1]], fill: '#111111' },
    { k: 'polygon', pts: [[0, 0], [1, 0], [1, 1]], fill: '#111111', stroke: '#000000' },
    { k: 'polyline', pts: [[0, 0], [5, 5]], stroke: '#222222', sw: 2 }, { k: 'polyline', pts: [[0, 9], [5, 9]], stroke: '#222222', sw: 2 },
    { k: 'circle', cx: 1, cy: 1, r: 1, fill: '#111111' }, { k: 'circle', cx: 4, cy: 1, r: 1, fill: '#111111' },
  ]);
  assert.deepEqual(m.map((o) => o.k), ['path', 'path', 'path', 'circle', 'circle'], '有描邊的不併、圓不併（弧線比圓長）');
  assert.equal(m[0].d.filter((c) => c[0] === 'M').length, 2);
  assert.equal(m[2].d.filter((c) => c[0] === 'M').length, 2, '同色同筆寬的線併成一條');
});

// ── 使用方的真實外觀表（aidev zombiegen.js；技能單獨發佈時不存在 → 跳過，不是通過）────────────
const REAL = path.resolve(here, '../../../../../data/web-game/fish-multi-pixel/art/zombiegen.js');
test('真實外觀表（aidev zombiegen.js）：25 種＋屍王三段全部從表讀到外觀、體積達標', { skip: existsSync(REAL) ? false : '找不到 aidev zombiegen.js —— 跳過（不是通過）' }, async () => {
  const real = looksFromPixelTable(await loadPixelTable(REAL));
  const rep = verify(Object.keys(SPECIES).filter((n) => n.startsWith('ZOMBIE_')), { strict: true, looks: real, variants: [[]] });
  assert.ok(rep.ok, rep.problems.slice(0, 5).join('\n'));
  for (const n of Object.keys(SPECIES).filter((x) => x.startsWith('ZOMBIE_'))) assert.equal(creature({ name: n, looks: real }).meta.look, 'table', n);
});
