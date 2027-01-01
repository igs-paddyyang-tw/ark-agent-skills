#!/usr/bin/env node
// raster_compare.mjs —— 兩個轉圖引擎（resvg／Chromium）逐素材像素比對（1.9.0）。升級 resvg、新增素材類型後跑一次。
//
//   node raster_compare.mjs [--out DIR] [--only 字串] [--jobs 6] [--keep]   # DIR：report.json＋不合格素材的兩張圖
// 範圍：gamekit 全部 SAMPLES（含動畫格）、全部物種（各狀態每一格，2 倍）、pixi_anim 四種動作（含點陣來源）。
// 合格：尺寸相同；「差異 > 48」的像素沒有任何 2×2 的成片區塊，且總數 ≤ 有墨像素的 0.5%。
//   兩個引擎的抗鋸齒不同，邊緣會有 1 px 寬的差異線；成片才是真的畫得不一樣（漸層範圍、少畫、位移）。
// exit：0 全部合格／1 有不合格／3 少一個引擎（沒比，不是通過）
import { execFile } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { promisify } from 'node:util';
import { asset, SAMPLES } from './gamekit.mjs';
import { loadSource, motionFrames, MOTIONS } from './pixi_anim.mjs';
import { decodePng, findChrome, rasterize, resvgKind } from './raster.mjs';
import { layout } from './sheet.mjs';
import { creature, SPECIES } from './svg_anim.mjs';

export const BIG = 48, LIMIT = 0.005;

/** 兩張 RGBA PNG 的差：以預乘色比，透明處的顏色不算 */
export function diffPng(a, b) {
  const A = decodePng(a), B = decodePng(b);
  for (const im of [A, B]) if (im.bpp === 3) {                // Chromium 對整張不透明的圖輸出 RGB → 補成 RGBA 再比
    const px = Buffer.alloc(im.w * im.h * 4, 255);
    for (let i = 0, j = 0; i < im.px.length; i += 3, j += 4) im.px.copy(px, j, i, i + 3);
    im.px = px; im.bpp = 4;
  }
  if (A.w !== B.w || A.h !== B.h) return { same: false, ink: 0, solid: 0, big: 1, small: 1, max: 255 };
  let ink = 0, big = 0, small = 0, max = 0, solid = 0;
  const hot = new Uint8Array(A.w * A.h);
  for (let i = 0; i < A.px.length; i += 4) {
    const x = A.px[i + 3], y = B.px[i + 3];
    if (x > 16 || y > 16) ink++;
    let d = Math.abs(x - y);
    for (let c = 0; c < 3; c++) d = Math.max(d, Math.abs(A.px[i + c] * x - B.px[i + c] * y) / 255);
    if (d > 8) small++;
    if (d > BIG) {
      const k = i / 4, x0 = k % A.w;
      big++; hot[k] = 1;
      if (x0 && k >= A.w && hot[k - 1] && hot[k - A.w] && hot[k - A.w - 1]) solid++;
    }
    if (d > max) max = d;
  }
  return { same: true, ink, solid, big: ink ? big / ink : 1, small: ink ? small / ink : 1, max: Math.round(max) };
}
export const verdict = (d) => d.same && d.ink > 0 && d.solid === 0 && d.big <= LIMIT;

/** 全部要比的版面：[{ id, lay, scale }] */
export function cases() {
  const out = [];
  const row = (svgs, w, h) => ({ width: svgs.length * (w + 2) - 2, height: h, cells: svgs.map((svg, i) => ({ x: i * (w + 2), y: 0, w, h, svg })) });
  for (const [kind, list] of Object.entries(SAMPLES)) {
    list.forEach((spec, i) => {
      const a = asset(kind, spec), svgs = a.frames?.length ? a.frames : [a.svg];
      out.push({ id: `kit-${kind}-${i}`, scale: 1, lay: row(svgs, Math.ceil(a.meta.w), Math.ceil(a.meta.h)) });
    });
  }
  for (const name of Object.keys(SPECIES)) {
    const { frames, meta } = creature({ name, length: 100 });
    out.push({ id: `fish-${name}`, scale: 2, lay: layout(frames, meta) });
  }
  const anim = (id, src) => {
    for (const m of MOTIONS) {
      const { frames, w, h } = motionFrames(src, m, 6);
      out.push({ id: `anim-${id}-${m}`, scale: 2, lay: row(frames, w, h) });
    }
  };
  anim('wild', loadSource({ kind: 'badge', spec: { type: 'wild' } }));
  const png = path.join(mkdtempSync(path.join(tmpdir(), 'svga-cmp-')), 'p.png'), a = asset('icon', { name: 'yuanbao' });
  rasterize({ width: 128, height: 128, cells: [{ x: 0, y: 0, w: 128, h: 128, svg: a.svg, fit: true }] }, 1, png, { engine: 'resvg', strict: true });
  anim('png', loadSource({ png }));
  return out;
}

const isMain = process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href;
if (isMain) {
  const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf(`--${k}`); return i >= 0 ? a[i + 1] : d; };
  const chrome = findChrome();
  if (!resvgKind || !chrome) { console.error(`⏭  缺 ${resvgKind ? 'Chromium' : 'resvg'} —— 沒有比對，不是通過`); process.exit(3); }
  const out = opt('out') ?? mkdtempSync(path.join(tmpdir(), 'svga-compare-'));
  mkdirSync(out, { recursive: true });
  const shard = opt('shard');
  if (shard) {                                             // 子行程：只畫自己那一份
    const [k, n] = shard.split('/').map(Number), rows = [];
    for (const c of cases().filter((x) => x.id.includes(opt('only', ''))).filter((_, i) => i % n === k)) {
      const fr = path.join(out, `${c.id}.resvg.png`), fc = path.join(out, `${c.id}.chrome.png`);
      const t0 = performance.now();
      rasterize(c.lay, c.scale, fr, { engine: 'resvg', strict: true });
      const t1 = performance.now();
      rasterize(c.lay, c.scale, fc, { engine: 'chrome', chrome });
      const t2 = performance.now(), d = diffPng(readFileSync(fr), readFileSync(fc)), ok = verdict(d);
      if (ok && !a.includes('--keep')) { unlinkSync(fr); unlinkSync(fc); }
      rows.push({ id: c.id, ok, ...d, ms: [Math.round(t1 - t0), Math.round(t2 - t1)] });
    }
    process.stdout.write(JSON.stringify(rows));
  } else {
    const jobs = Math.max(1, Number(opt('jobs', 6)));
    const parts = await Promise.all(Array.from({ length: jobs }, (_, k) => promisify(execFile)(process.execPath, [process.argv[1], ...a, '--out', out, '--shard', `${k}/${jobs}`], { maxBuffer: 64e6 })));
    const rows = parts.flatMap((p) => JSON.parse(p.stdout)).sort((x, y) => y.solid - x.solid || y.big - x.big);
    const bad = rows.filter((r) => !r.ok), sum = (i) => rows.reduce((t, r) => t + r.ms[i], 0);
    writeFileSync(path.join(out, 'report.json'), JSON.stringify({ resvg: resvgKind, big: BIG, limit: LIMIT, rows }, null, 1) + '\n');
    for (const r of bad) console.log(`❌ ${r.id}：差異 > ${BIG} 佔 ${(r.big * 100).toFixed(2)}%、成片 ${r.solid} 處（最大 ${r.max}）→ 對照 ${out}/${r.id}.{resvg,chrome}.png`);
    if (!rows.length) console.log('沒有比到任何素材 —— 範圍是空的，不是通過');
    console.log(`${bad.length || !rows.length ? '❌' : '✅'} 比 ${rows.length} 組、不合格 ${bad.length}；畫圖合計 resvg ${sum(0)} ms、Chromium ${sum(1)} ms；報表 ${out}/report.json`);
    process.exit(bad.length || !rows.length ? 1 : 0);
  }
}
