#!/usr/bin/env node
// pixi_anim.mjs —— 建置期（1.6.0）：一張圖 ＋ 動作 → 逐格 PNG → PixiJS 圖集（json＋png）→ AnimatedSprite 示範頁。全程免費、零相依。
//
// 來源三選一：gamekit 素材（--kind＋--spec，原創）／自己的 SVG（--svg）／自己的點陣圖（--png，透明底較好）。
//   點陣圖只做「整張移動、縮放、發光」，不描形、不改像素（要向量化請用 trace.mjs）。
// 動作（--motion）：win 中獎（放大回彈＋放射光＋光暈）／pulse 呼吸／bounce 跳動／flip 翻面（金幣式）。
//   循環動作的第 i 格 t＝i/n，最後一格接得回第一格。
// 產物（--out DIR）：
//   frames/<name>_<i>.png        逐格 PNG（透明底）
//   assetpack/<name>{tps}/…      同一批 PNG，放進 PixiJS AssetPack 專案即自動打成圖集（官方免費工具）
//   <name>.png ＋ <name>.json     本腳本直接打好的圖集（TexturePacker hash 格式，animations.<motion>）
//   demo.html                     PixiJS v8 AnimatedSprite 示範（--pixi 給本機 pixi.min.js 會複製旁邊；沒給用 CDN）
//   manifest.json
//
//   node pixi_anim.mjs --kind badge --spec '{"type":"wild"}' --motion win --out out/wild [--frames 12] [--scale 2] [--fps 24] [--pixi pixi.min.js]
//   node pixi_anim.mjs --svg my.svg --motion bounce --out out/my
//   node pixi_anim.mjs --png my.png --motion pulse --out out/my
//   node pixi_anim.mjs --check out/wild [--pixi pixi.min.js]   # PNG＝JSON 尺寸、每格非空白、逐格 PNG 齊全、相鄰格有變化；給 --pixi 另用真的 PixiJS 解析
// exit：0 成功／1 驗證失敗／2 參數錯／3 沒有 Chromium（不產半套檔案）
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { deflateSync } from 'node:zlib';
import { asset } from './gamekit.mjs';
import { decodePng, findChrome, pixiParse, render } from './sheet.mjs';

export const PIXI_ANIM_VERSION = '1.6.0';
export const MOTIONS = ['win', 'pulse', 'bounce', 'flip'];
const GAP = 2;
export const MAX_TEXTURE = 4096;   // 圖集每邊上限：手機 GPU 常見 4096（AssetPack 預設也是）；超過整張貼圖會變黑
const PIXI_CDN = 'https://cdn.jsdelivr.net/npm/pixi.js@8/dist/pixi.min.js';

const n3 = (v) => Number(v.toFixed(3));

/** 讀來源成 { inner, w, h, name }：inner＝可以包進 <g> 的內容（SVG 去外殼；PNG 用 <image> 內嵌 data URI） */
export function loadSource({ kind, spec = {}, svg, png, name }) {
  if (kind) {
    const a = asset(kind, spec);
    return { inner: strip(a.svg), w: a.meta.w, h: a.meta.h, name: name ?? a.meta.alias, from: `gamekit:${kind}` };
  }
  if (svg) {
    const s = readFileSync(svg, 'utf8');
    if (/<script|\son\w+=|javascript:/i.test(s)) throw new Error(`${svg}：SVG 含 script／事件屬性，不處理`);
    const vb = /viewBox="([\d.\s-]+)"/.exec(s)?.[1].trim().split(/\s+/).map(Number);
    const w = vb?.[2] ?? Number(/width="([\d.]+)/.exec(s)?.[1]), h = vb?.[3] ?? Number(/height="([\d.]+)/.exec(s)?.[1]);
    if (!w || !h) throw new Error(`${svg}：讀不到 viewBox 或 width／height`);
    const inner = vb && (vb[0] || vb[1]) ? `<g transform="translate(${-vb[0]} ${-vb[1]})">${strip(s)}</g>` : strip(s);
    return { inner, w, h, name: name ?? path.basename(svg, '.svg'), from: 'svg' };
  }
  if (png) {
    const buf = readFileSync(png), img = decodePng(buf);
    return { inner: `<image href="data:image/png;base64,${buf.toString('base64')}" width="${img.w}" height="${img.h}"/>`, w: img.w, h: img.h, name: name ?? path.basename(png, '.png'), from: 'png' };
  }
  throw new Error('來源要給 --kind、--svg 或 --png 其中一個');
}
const strip = (s) => s.replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '');

/**
 * 產生逐格 SVG（只給建置期截圖用，可以用 transform）。畫布四邊留 pad，放大、光暈不會被裁掉。
 * @returns {{ frames: string[], w: number, h: number, loop: boolean }}
 */
export function motionFrames(src, motion = 'win', count = 12) {
  if (!MOTIONS.includes(motion)) throw new Error(`motion 只能是 ${MOTIONS.join('／')}`);
  const pad = Math.round(Math.max(src.w, src.h) * 0.18), W = src.w + pad * 2, H = src.h + pad * 2, cx = W / 2, cy = H / 2;
  const n = Math.max(2, count), frames = [];
  for (let i = 0; i < n; i++) {
    const t = i / n, wave = Math.sin(t * Math.PI * 2);
    let under = '', tf = '';
    if (motion === 'win') {
      const s = 1 + 0.12 * Math.max(0, Math.sin(t * Math.PI * 2)) ** 2, r = Math.max(src.w, src.h) * 0.62;
      const rays = Array.from({ length: 12 }, (_, k) => {
        const a = (k / 12 + t / 12) * Math.PI * 2, b = a + Math.PI / 24;
        return `M${n3(cx)} ${n3(cy)}L${n3(cx + Math.cos(a) * r)} ${n3(cy + Math.sin(a) * r)}L${n3(cx + Math.cos(b) * r)} ${n3(cy + Math.sin(b) * r)}Z`;
      }).join('');
      under = `<circle cx="${n3(cx)}" cy="${n3(cy)}" r="${n3(r * 0.8)}" fill="#ffe27a" opacity="${n3(0.25 + 0.2 * (wave + 1) / 2)}"/><path d="${rays}" fill="#fff4c0" opacity="0.55"/>`;
      tf = `translate(${n3(cx)} ${n3(cy)}) scale(${n3(s)}) translate(${n3(-src.w / 2)} ${n3(-src.h / 2)})`;
    } else if (motion === 'pulse') {
      const s = 1 + 0.06 * wave;
      tf = `translate(${n3(cx)} ${n3(cy)}) scale(${n3(s)}) translate(${n3(-src.w / 2)} ${n3(-src.h / 2)})`;
    } else if (motion === 'bounce') {
      const up = Math.abs(Math.sin(t * Math.PI)) * pad * 0.9, sq = 1 + 0.08 * Math.max(0, Math.cos(t * Math.PI * 2)) ** 8;
      tf = `translate(${n3(cx)} ${n3(cy + pad * 0.45 - up)}) scale(${n3(sq)} ${n3(1 / sq)}) translate(${n3(-src.w / 2)} ${n3(-src.h / 2)})`;
    } else {   // flip：繞直軸翻面（scaleX＝cos），背面稍暗
      const c = Math.cos(t * Math.PI * 2), sx = Math.abs(c) < 0.04 ? 0.04 : Math.abs(c);
      tf = `translate(${n3(cx)} ${n3(cy)}) scale(${n3(sx)} 1) translate(${n3(-src.w / 2)} ${n3(-src.h / 2)})`;
      frames.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}"><g transform="${tf}"${c < 0 ? ' opacity="0.85"' : ''}>${src.inner}</g></svg>`);
      continue;
    }
    frames.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${under}<g transform="${tf}">${src.inner}</g></svg>`);
  }
  return { frames, w: W, h: H, loop: true };
}

/** 圖集排版：多列，每邊 ≤ MAX_TEXTURE（以輸出像素計）；單格就超過上限 → 丟錯（降 --scale） */
export function gridLayout(cells, w, h, scale, max = MAX_TEXTURE) {
  const cw = (w + GAP) * scale, cols = Math.max(1, Math.min(cells.length, Math.floor((max + GAP * scale) / cw)));
  const rows = Math.ceil(cells.length / cols), width = cols * (w + GAP) - GAP, height = rows * (h + GAP) - GAP;
  if (w * scale > max || height * scale > max) throw new Error(`圖集 ${width * scale}×${height * scale} 超過 ${max} → 降 --scale 或 --frames`);
  return { cells: cells.map((c, i) => ({ ...c, x: (i % cols) * (w + GAP), y: Math.floor(i / cols) * (h + GAP), w, h })), width, height, cols, rows };
}

/** 圖集 JSON（TexturePacker hash，PixiJS Assets／Spritesheet 直接讀） */
export function atlasJson(name, motion, lay, w, h, scale, fps) {
  const frames = {}, cells = lay.cells;
  for (const c of cells) frames[c.key] = { frame: { x: c.x * scale, y: c.y * scale, w: w * scale, h: h * scale }, rotated: false, trimmed: false, spriteSourceSize: { x: 0, y: 0, w: w * scale, h: h * scale }, sourceSize: { w: w * scale, h: h * scale }, anchor: { x: 0.5, y: 0.5 } };
  return { frames, animations: { [motion]: cells.map((c) => c.key) },
    meta: { app: 'ark-svg-animation pixi_anim', version: PIXI_ANIM_VERSION, image: `${name}.png`, format: 'RGBA8888', size: { w: lay.width * scale, h: lay.height * scale }, scale: String(scale), fps } };
}

// ── 最小 PNG 編碼（RGBA8、filter 0）：把圖集切回逐格 PNG，不引第三方 ──
const CRC = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc32 = (b) => { let c = 0xffffffff; for (const x of b) c = CRC[(c ^ x) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
const chunk = (type, data) => { const len = Buffer.alloc(4), crc = Buffer.alloc(4), td = Buffer.concat([Buffer.from(type, 'ascii'), data]); len.writeUInt32BE(data.length); crc.writeUInt32BE(crc32(td)); return Buffer.concat([len, td, crc]); };
export function encodePng(w, h, rgba) {
  const raw = Buffer.alloc(h * (w * 4 + 1));
  for (let y = 0; y < h; y++) rgba.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4);
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}
function crop(img, x, y, w, h) {
  const out = Buffer.alloc(w * h * 4);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const s = ((y + j) * img.w + (x + i)) * img.bpp, d = (j * w + i) * 4;
    out[d] = img.px[s]; out[d + 1] = img.px[s + 1]; out[d + 2] = img.px[s + 2]; out[d + 3] = img.bpp === 4 ? img.px[s + 3] : 255;
  }
  return out;
}

function demoHtml(name, motion, fps, pixiSrc) {
  return `<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${name} · ${motion}</title>
<style>html,body{margin:0;height:100%;background:#1b1036;color:#fff;font:14px sans-serif}#info{position:fixed;left:8px;top:8px;opacity:.8}</style>
<script src="${pixiSrc}"></script></head><body><div id="info">${name} · ${motion} · ${fps} fps（PixiJS v8 AnimatedSprite；點畫面切換播放／暫停）</div><script>
(async () => {
  const app = new PIXI.Application();
  await app.init({ resizeTo: window, background: '#1b1036', resolution: Math.min(devicePixelRatio, 3), autoDensity: true });
  document.body.appendChild(app.canvas);
  PIXI.Assets.setPreferences({ preferWorkers: false });          // 不用 worker 解碼：file://、無頭測試也讀得到
  const sheet = await PIXI.Assets.load('${name}.json');            // 讀圖集：TexturePacker hash 格式
  const anim = new PIXI.AnimatedSprite(sheet.animations['${motion}']);
  anim.anchor.set(0.5); anim.animationSpeed = ${fps} / 60; anim.play();
  const place = () => { anim.position.set(app.screen.width / 2, app.screen.height / 2); anim.scale.set(Math.min(1, app.screen.height * 0.6 / anim.texture.height)); };
  place(); app.renderer.on('resize', place); app.stage.addChild(anim);
  app.canvas.addEventListener('pointerdown', () => (anim.playing ? anim.stop() : anim.play()));
  window.__pixiAnim = { frames: anim.totalFrames };
  document.getElementById('info').textContent += ' ✅ ' + anim.totalFrames + ' 格';
})().catch((e) => { document.getElementById('info').textContent = '❌ ' + e; window.__pixiAnim = { error: String(e) }; });
</script></body></html>
`;
}

/** 一次跑完：逐格 SVG → 截圖成圖集 → 切逐格 PNG → AssetPack 資料夾 → JSON → 示範頁 */
export function buildAnim({ out, source, motion = 'win', frames: count = 12, scale = 2, fps = 24, pixi, chrome = findChrome() }) {
  if (!chrome) return { skipped: '找不到 headless Chromium（設 ARK_SVGA_CHROME 或安裝 playwright chromium）—— 跳過，未產任何檔案' };
  const src = loadSource(source), name = src.name.replace(/[^\w-]/g, '_');
  const { frames, w, h } = motionFrames(src, motion, count);
  const lay = gridLayout(frames.map((svg, i) => ({ key: `${name}/${motion}_${String(i).padStart(2, '0')}`, svg })), w, h, scale);
  mkdirSync(out, { recursive: true });
  for (const d of ['frames', 'assetpack']) rmSync(path.join(out, d), { recursive: true, force: true });
  const sheetPng = path.join(out, `${name}.png`);
  render(chrome, lay, scale, sheetPng);
  const img = decodePng(readFileSync(sheetPng)), pack = path.join(out, 'assetpack', `${name}{tps}`);
  mkdirSync(path.join(out, 'frames'), { recursive: true }); mkdirSync(pack, { recursive: true });
  const files = lay.cells.map((c, i) => {
    const f = `${name}_${String(i).padStart(2, '0')}.png`, buf = encodePng(w * scale, h * scale, crop(img, c.x * scale, c.y * scale, w * scale, h * scale));
    writeFileSync(path.join(out, 'frames', f), buf); writeFileSync(path.join(pack, f), buf);
    return f;
  });
  writeFileSync(path.join(out, `${name}.json`), JSON.stringify(atlasJson(name, motion, lay, w, h, scale, fps), null, 1) + '\n');
  let pixiSrc = PIXI_CDN;
  if (pixi) { copyFileSync(pixi, path.join(out, 'pixi.min.js')); pixiSrc = 'pixi.min.js'; }
  writeFileSync(path.join(out, 'demo.html'), demoHtml(name, motion, fps, pixiSrc));
  const manifest = { version: PIXI_ANIM_VERSION, name, from: src.from, motion, frames: files.length, fps, scale, size: [w * scale, h * scale], sheet: `${name}.json`, files: files.map((f) => `frames/${f}`), assetpack: `assetpack/${name}{tps}/`, pixi: pixiSrc };
  writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
  return { name, manifest };
}

/** 驗收：圖集 PNG＝JSON、每格非空白、逐格 PNG 齊全且尺寸對、相鄰格有變化（動作真的有動） */
export function checkAnim(dir) {
  const p = [];
  const mp = path.join(dir, 'manifest.json');
  if (!existsSync(mp)) return [`${dir} 沒有 manifest.json —— 範圍是空的，不是通過`];
  const m = JSON.parse(readFileSync(mp, 'utf8')), j = JSON.parse(readFileSync(path.join(dir, m.sheet), 'utf8'));
  const img = decodePng(readFileSync(path.join(dir, j.meta.image)));
  if (img.w !== j.meta.size.w || img.h !== j.meta.size.h) p.push(`圖集 PNG ${img.w}×${img.h} ≠ JSON ${j.meta.size.w}×${j.meta.size.h} → 重產`);
  if (img.w > MAX_TEXTURE || img.h > MAX_TEXTURE) p.push(`圖集 ${img.w}×${img.h} 超過 ${MAX_TEXTURE}（手機 GPU 上整張會變黑）→ 重產（多列排版）或降 --scale`);
  if (img.bpp !== 4) p.push('圖集沒有透明通道 → Chromium 要帶 --default-background-color=00000000');
  const keys = j.animations[m.motion] ?? [];
  if (keys.length !== m.frames) p.push(`animations.${m.motion} ${keys.length} 格 ≠ manifest ${m.frames} 格`);
  let prev = null, same = 0;
  m.files.forEach((f, i) => {
    const fp = path.join(dir, f);
    if (!existsSync(fp)) { p.push(`缺逐格 PNG ${f} → 重產`); return; }
    const fi = decodePng(readFileSync(fp));
    if (fi.w !== m.size[0] || fi.h !== m.size[1]) p.push(`${f}：${fi.w}×${fi.h} ≠ ${m.size.join('×')}`);
    let ink = 0; for (let k = 3; k < fi.px.length; k += 16) if (fi.px[k] > 16) ink++;
    if (ink < 10) p.push(`${f} 是空白格 → 來源 SVG 錯誤或 Chromium 沒畫出來`);
    if (prev && prev.equals(fi.px)) same++;
    prev = fi.px;
    if (!existsSync(path.join(dir, m.assetpack, path.basename(f)))) p.push(`AssetPack 資料夾缺 ${path.basename(f)}`);
    void i;
  });
  if (m.files.length > 1 && same === m.files.length - 1) p.push('每一格都一樣 → 動作沒有作用（檢查 motion 參數）');
  return p;
}

const isMain = process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href;
if (isMain) {
  const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf(`--${k}`); return i >= 0 ? a[i + 1] : d; };
  const usage = '用法：node pixi_anim.mjs (--kind <kind> [--spec JSON] | --svg <file> | --png <file>) --out <DIR> [--motion win|pulse|bounce|flip] [--frames 12] [--scale 2] [--fps 24] [--name n] [--pixi pixi.min.js]｜--check <DIR> [--pixi pixi.min.js]';
  if (opt('check')) {
    const dir = opt('check'), problems = checkAnim(dir);
    if (!problems.length && opt('pixi')) {
      const m = JSON.parse(readFileSync(path.join(dir, 'manifest.json'), 'utf8'));
      problems.push(...pixiParse(dir, [m.name], opt('pixi')));
      if (!problems.length) console.log(`PixiJS（${path.basename(opt('pixi'))}）Spritesheet.parse：${m.name} 讀進 ${m.frames} 格`);
    }
    problems.forEach((x) => console.log('❌', x));
    console.log(problems.length ? `${problems.length} 項問題` : `✅ ${dir} 通過`);
    process.exit(problems.length ? 1 : 0);
  }
  if (!opt('out') || !(opt('kind') || opt('svg') || opt('png'))) { console.error(usage); process.exit(2); }
  let spec = {};
  try { spec = JSON.parse(opt('spec', '{}')); } catch { console.error('--spec 要是 JSON'); process.exit(2); }
  const motion = opt('motion', 'win');
  if (!MOTIONS.includes(motion)) { console.error(`--motion 只能是 ${MOTIONS.join('／')}`); process.exit(2); }
  const r = buildAnim({ out: opt('out'), motion, frames: Number(opt('frames', 12)), scale: Number(opt('scale', 2)), fps: Number(opt('fps', 24)), pixi: opt('pixi'),
    source: { kind: opt('kind'), spec, svg: opt('svg'), png: opt('png'), name: opt('name') } });
  if (r.skipped) { console.error(`⏭  ${r.skipped}`); process.exit(3); }
  console.log(`✅ ${r.name}：${r.manifest.motion} ${r.manifest.frames} 格 ${r.manifest.size.join('×')} → ${opt('out')}（demo.html、${r.manifest.sheet}、${r.manifest.assetpack}）`);
}
