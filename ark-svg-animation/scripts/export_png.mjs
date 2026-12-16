#!/usr/bin/env node
// export_png.mjs —— 建置期（1.7.0）：gamekit 素材 → 透明底 PNG（給 ark-game-art 做多狀態、換色；給美術當底稿）。
//
// 為什麼要透明底：素材有半透明陰影或光暈時，畫在綠幕／洋紅底上會被底色染到，去背去不乾淨（12-16 圖騰實測：元寶陰影 QA-04 key 殘留）。
//   向量來源直接輸出真 alpha，ark-game-art art_cutout 會判定「已去背」原樣使用。
//
//   node export_png.mjs --kind icon --spec '{"name":"yuanbao"}' --out yuanbao.png [--size 256] [--pad 0.12]
//   node export_png.mjs --batch list.json --out-dir src/        # [{"name":"yuanbao","kind":"icon","spec":{"name":"yuanbao"}}, …]
//   node export_png.mjs --creature NEMO --out nemo.png [--length 120] [--strip] [--facing right|up]   # 生物（1.8.0）：立繪＝swim 第 0 格；--strip＝swim 全部格橫排（給 ark-game-art 切格）
//     🔴 蟹類（*_CRAB）預設朝上：朝右時身體轉 90°，game-art QA 擋不到（12-16 魚種驗證）
// exit：0 成功／1 產出驗證失敗（空白、沒有透明通道）／2 參數錯／3 沒有 Chromium
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { asset } from './gamekit.mjs';
import { creature } from './svg_anim.mjs';
import { decodePng, findChrome } from './sheet.mjs';

/** 一張 gamekit 素材 → 透明底 PNG；回傳 { w, h, ink }（ink＝不透明像素比例） */
export function exportPng({ kind, spec = {}, out, size = 256, pad = 0.12, chrome = findChrome() }) {
  if (!chrome) return { skipped: '找不到 headless Chromium（設 ARK_SVGA_CHROME 或安裝 playwright chromium）' };
  const a = asset(kind, spec), m = Math.round(size * pad), W = size + m * 2;
  const tmp = mkdtempSync(path.join(tmpdir(), 'svga-png-')), html = path.join(tmp, 'p.html');
  writeFileSync(html, `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;background:transparent;overflow:hidden}svg{display:block;width:${size}px;height:${size}px;margin:${m}px}</style></head><body>${a.svg}</body></html>`);
  mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  execFileSync(chrome, ['--headless', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--default-background-color=00000000',
    '--force-device-scale-factor=1', `--window-size=${W},${W}`, `--screenshot=${path.resolve(out)}`, `file://${html}`], { stdio: 'ignore', timeout: 60000 });
  const img = decodePng(readFileSync(out));
  let ink = 0, edge = 0;
  for (let i = 3; i < img.px.length; i += img.bpp) if (img.px[i] > 16) ink++;
  for (let x = 0; x < img.w; x++) for (const y of [0, img.h - 1]) if (img.px[(y * img.w + x) * img.bpp + 3] > 16) edge++;
  for (let y = 0; y < img.h; y++) for (const x of [0, img.w - 1]) if (img.px[(y * img.w + x) * img.bpp + 3] > 16) edge++;
  return { w: img.w, h: img.h, bpp: img.bpp, ink: ink / (img.w * img.h), edge, alias: a.meta.alias };
}

/** 生物 → 透明底 PNG：立繪（swim 第 0 格）或 swim 連續圖橫排（格距＝格寬 25%，ark-game-art art_slice 自動切得開） */
export function exportCreature({ name, out, length = 120, strip = false, facing, pad = 0.12, chrome = findChrome() }) {
  if (!chrome) return { skipped: '找不到 headless Chromium（設 ARK_SVGA_CHROME 或安裝 playwright chromium）' };
  facing ??= /_CRAB$/.test(name) ? 'up' : 'right';
  const { frames, meta } = creature({ name, length, facing });
  const [w, h] = meta.viewBox.map(Math.ceil), gap = Math.round(w * 0.25), m = Math.round(Math.max(w, h) * pad);
  const list = strip ? frames.swim : [frames.swim[0]];
  const W = m * 2 + list.length * (w + gap) - gap, H = h + m * 2;
  const body = list.map((s, i) => `<div style="position:absolute;left:${m + i * (w + gap)}px;top:${m}px;width:${w}px;height:${h}px">${s}</div>`).join('');
  const tmp = mkdtempSync(path.join(tmpdir(), 'svga-png-')), html = path.join(tmp, 'c.html');
  writeFileSync(html, `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;background:transparent;overflow:hidden}svg{display:block}</style></head><body>${body}</body></html>`);
  mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  execFileSync(chrome, ['--headless', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--default-background-color=00000000',
    '--force-device-scale-factor=1', `--window-size=${W},${H}`, `--screenshot=${path.resolve(out)}`, `file://${html}`], { stdio: 'ignore', timeout: 60000 });
  const img = decodePng(readFileSync(out));
  let ink = 0, edge = 0;
  for (let i = 3; i < img.px.length; i += img.bpp) if (img.px[i] > 16) ink++;
  for (let x = 0; x < img.w; x++) for (const y of [0, img.h - 1]) if (img.px[(y * img.w + x) * img.bpp + 3] > 16) edge++;
  for (let y = 0; y < img.h; y++) for (const x of [0, img.w - 1]) if (img.px[(y * img.w + x) * img.bpp + 3] > 16) edge++;
  return { w: img.w, h: img.h, bpp: img.bpp, ink: ink / (img.w * img.h), edge, frames: list.length, facing, fallback: !!meta.fallback };
}

/** 產出驗收：要有透明通道、主體不能空、四邊要留白（被裁到會讓 game-art 判斷錯） */
export function checkPng(r) {
  const p = [];
  if (r.bpp !== 4) p.push('沒有透明通道 → Chromium 要帶 --default-background-color=00000000');
  if (r.ink < 0.02) p.push(`主體只佔 ${(r.ink * 100).toFixed(1)}% → 素材沒畫出來`);
  if (r.edge > 0) p.push('四邊有不透明像素 → 加大 --pad，否則 game-art 會當成被裁');
  return p;
}

const isMain = process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href;
if (isMain) {
  const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf(`--${k}`); return i >= 0 ? a[i + 1] : d; };
  const size = Number(opt('size', 256)), pad = Number(opt('pad', 0.12));
  if (opt('creature')) {
    if (!opt('out')) { console.error('用法：node export_png.mjs --creature NAME --out x.png [--length 120] [--strip] [--facing right|up]'); process.exit(2); }
    let r;
    try { r = exportCreature({ name: opt('creature'), out: opt('out'), length: Number(opt('length', 120)), strip: a.includes('--strip'), facing: opt('facing'), pad }); }
    catch (e) { console.error(`參數錯：${e.message}`); process.exit(2); }
    if (r.skipped) { console.error(`⏭  ${r.skipped}`); process.exit(3); }
    const p = checkPng({ ...r, ink: r.ink * (r.frames > 1 ? 2 : 1) });
    if (r.fallback) p.push(`「${opt('creature')}」不在物種登錄表，畫成預設體型 → 名稱打錯？可用名稱見 references/species-registry.md`);
    console.log(p.length ? `❌ ${opt('out')}：${p.join('；')}` : `✅ ${opt('out')}（${r.w}×${r.h}，${r.frames} 格，朝${r.facing === 'up' ? '上' : '右'}，透明底）`);
    process.exit(p.length ? 1 : 0);
  }
  let jobs;
  try {
    jobs = opt('batch') ? JSON.parse(readFileSync(opt('batch'), 'utf8')).map((j) => ({ ...j, out: path.join(opt('out-dir', '.'), `${j.name}.png`) }))
      : [{ kind: opt('kind'), spec: JSON.parse(opt('spec', '{}')), out: opt('out') }];
  } catch (e) { console.error(`參數錯：${e.message}`); process.exit(2); }
  if (jobs.some((j) => !j.kind || !j.out)) { console.error("用法：node export_png.mjs --kind <kind> [--spec JSON] --out x.png [--size 256] [--pad 0.12]｜--batch list.json --out-dir DIR"); process.exit(2); }
  let bad = 0;
  for (const j of jobs) {
    const r = exportPng({ kind: j.kind, spec: j.spec ?? {}, out: j.out, size, pad });
    if (r.skipped) { console.error(`⏭  ${r.skipped}`); process.exit(3); }
    const p = checkPng(r);
    console.log(p.length ? `❌ ${j.out}：${p.join('；')}` : `✅ ${j.out}（${r.w}×${r.h}，透明底，主體 ${(r.ink * 100).toFixed(0)}%）`);
    bad += p.length ? 1 : 0;
  }
  process.exit(bad ? 1 : 0);
}
