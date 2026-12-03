// figure.mjs —— 側面人形（humanoid）組格（1.1.0）：walk 循環＋dead 兩格；外觀由外部外觀表給。
//
// 既有 12 支 rig 走 svg_anim.mjs 的 frame()（swim／catch、正規化身長）；本檔只處理 rig.side＝true 的體型，
// 所以舊物種輸出完全不經過這裡（tests/fixtures/snapshot-1.0.0.json 守門）。
//
// 外觀從哪來（優先序低 → 高）：rig 中性預設 < spec.looks[ref]（外部外觀表，轉接器見 looks.mjs）< spec.look（單次覆寫）
// ref＝登錄表 params.ref（例：殭屍 type 201）；外觀表沒有這個 ref → 中性預設，meta.look＝'default'（verify --strict 視為未登錄）。
import { draw, fnv1a, num, mul, rotate, slimSvg } from './draw.mjs';

const f3 = (n) => { const r = Math.round(n * 1000) / 1000; return Object.is(r, -0) || r === 0 ? '0' : String(r); };

/** 規格＋resolve 結果 → 外觀（含 seed 名、型態、尺寸） */
export function lookOf(r, spec) {
  const ref = spec.params?.ref ?? r.p.ref;
  const table = spec.looks && ref !== undefined ? spec.looks[ref] : undefined;
  const given = { ...(table ?? {}), ...(r.p.form ? { form: r.p.form } : {}), ...(r.p.stage ? { stage: r.p.stage } : {}), ...(spec.look ?? {}) };
  const base = r.rig.formOf(given) === 'boss' ? r.rig.BOSS_LOOK : r.rig.DEFAULT_LOOK;
  const look = { ...(base ?? {}), ...given };
  look.seed ??= table?.seed ?? r.name;
  return { look, source: table || spec.look ? 'table' : 'default', ref };
}

/**
 * 合併（瘦身，不改外觀）：連續、無描邊、同實色同透明度的 polygon／path／旋轉橢圓 → 一個 path（橢圓改成兩段 A 弧）。
 * 只合併無描邊的：有描邊的合併後「先填全部再描全部」，重疊處順序會變。漸層填色不合併（objectBoundingBox 會改成整組的框）。
 */
export function mergeParts(parts) {
  const ok = (o) => (o.k === 'polygon' || o.k === 'path' || (o.k === 'ellipse' && o.rot)) &&   // 圓與正橢圓本身比弧線短，不併
    (!o.stroke || o.stroke === 'none') && typeof o.fill === 'string' && o.fill !== 'none' && !o.shadow && !o.dash;
  const toD = (o) => {
    if (o.k === 'polygon') return o.pts.map(([x, y], i) => [i ? 'L' : 'M', x, y]).concat([['Z']]);
    if (o.k === 'path') return o.d;
    const rx = o.k === 'circle' ? o.r : o.rx, ry = o.k === 'circle' ? o.r : o.ry, a = ((o.rot ?? 0) * Math.PI) / 180;
    const ex = Math.cos(a) * rx, ey = Math.sin(a) * rx;
    return [['M', o.cx - ex, o.cy - ey], ['A', rx, ry, o.rot ?? 0, 1, 0, o.cx + ex, o.cy + ey], ['A', rx, ry, o.rot ?? 0, 1, 0, o.cx - ex, o.cy - ey], ['Z']];
  };
  // 純線條（無填色、不透明）：同色同筆寬同端點 → 一條多段 path（同色不透明的線重疊與否畫面都一樣）
  const line = (o) => (o.k === 'polyline' || (o.k === 'path' && (o.fill === undefined || o.fill === 'none'))) && o.stroke && typeof o.stroke === 'string' && (o.op ?? 1) === 1 && !o.dash;
  const lineD = (o) => (o.k === 'polyline' ? o.pts.map(([x, y], i) => [i ? 'L' : 'M', x, y]) : o.d);
  const sameLine = (a, b) => a.stroke === b.stroke && a.sw === b.sw && (a.cap ?? '') === (b.cap ?? '') && (a.join ?? '') === (b.join ?? '');
  const out = [];
  for (const o0 of parts) {
    const o = o0.k === 'clip' ? { ...o0, children: mergeParts(o0.children) } : o0;
    const prev = out[out.length - 1];
    if (prev && ok(o) && ok(prev) && prev.fill === o.fill && (prev.op ?? 1) === (o.op ?? 1)) {
      out[out.length - 1] = { k: 'path', d: [...toD(prev), ...toD(o)], fill: o.fill, ...(o.op !== undefined ? { op: o.op } : {}) };
    } else if (prev && line(o) && line(prev) && sameLine(prev, o)) {
      out[out.length - 1] = { ...prev, k: 'path', d: [...lineD(prev), ...lineD(o)], fill: undefined, pts: undefined };
    } else out.push(o);
  }
  // polygon／polyline／旋轉橢圓 → path（<path d="M…L…"> 比 points 屬性短；旋轉橢圓的 transform 換成 A 弧更短）
  return out.map((o) => {
    if (o.k === 'polygon') { const { pts, ...x } = o; return { ...x, k: 'path', d: toD(o) }; }
    if (o.k === 'polyline') { const { pts, ...x } = o; return { ...x, k: 'path', d: lineD(o), fill: undefined }; }
    if (o.k === 'ellipse' && o.rot) { const { cx, cy, rx, ry, rot, ...x } = o; return { ...x, k: 'path', d: toD(o) }; }
    return o;
  });
}

/** 圖元實際外框（含描邊半寬；控制點也算，偏保守） */
export function bboxOf(parts) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const add = (x, y, m = 0) => { x0 = Math.min(x0, x - m); y0 = Math.min(y0, y - m); x1 = Math.max(x1, x + m); y1 = Math.max(y1, y + m); };
  const walk = (o) => {
    const m = o.stroke && o.stroke !== 'none' ? (o.sw ?? 0) / 2 : 0;
    if (o.k === 'ellipse') { const q = o.rot ? Math.max(o.rx, o.ry) : 0; add(o.cx - (q || o.rx), o.cy - (q || o.ry), m); add(o.cx + (q || o.rx), o.cy + (q || o.ry), m); }
    else if (o.k === 'circle') { add(o.cx - o.r, o.cy - o.r, m); add(o.cx + o.r, o.cy + o.r, m); }
    else if (o.k === 'polygon' || o.k === 'polyline') o.pts.forEach(([x, y]) => add(x, y, m));
    else if (o.k === 'path') o.d.forEach(([c, ...v]) => { if (c === 'A') { add(v[5], v[6], m + Math.max(v[0], v[1])); return; } for (let i = 0; i < v.length; i += 2) add(v[i], v[i + 1], m); });
    else if (o.k === 'clip') walk(o.shape);
    else if (o.k === 'g') o.children.forEach(walk);
  };
  parts.forEach(walk);
  return [x0, y0, x1, y1];
}

/** 倒地：繞外框中心翻面（flipY）＋旋轉 deg 度，縮到放得進格子、底部貼地、水平置中 → 一個 matrix */
export function deadMatrix(box, W, H, { deg = 0, flipY = false }) {
  const px = (box[0] + box[2]) / 2, py = (box[1] + box[3]) / 2;
  let m = rotate(deg, px, py);
  if (flipY) m = mul(m, [1, 0, 0, -1, 0, 2 * py]);
  const ap = ([x, y]) => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]];
  const cs = [[box[0], box[1]], [box[2], box[1]], [box[0], box[3]], [box[2], box[3]]].map(ap);
  const xs = cs.map((p) => p[0]), ys = cs.map((p) => p[1]);
  const gy = H * 0.955, x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const k = Math.min(1, (W * 0.96) / (x1 - x0), (gy - H * 0.03) / (y1 - y0));
  return mul([k, 0, 0, k, W / 2 - (k * (x0 + x1)) / 2, gy - k * y1], m);
}

function frameSvg(r, look, W, H, t, dead, pose, tag) {
  const O = { ...r.rig.INK, ...(look.ink ?? {}) }.outline;
  const id = `a${fnv1a(JSON.stringify([r.seed, r.variants, look])).toString(36)}${tag}`;   // 種子＋外觀雜湊＋格號（同頁多張不撞）
  const ctx = { L: 1, pal: r.pal, k: 0, id, gid: 'h', defs: new Map(), profile: 'texture' };
  const all = mergeParts(r.rig.parts(t, look, W, H, dead));
  let content;
  if (!pose) content = draw(all, ctx).body;
  else {
    const rest = all.filter((o) => !o.shadow);
    const pre = [...(pose.pre ?? []), { k: 'ellipse', cx: W * 0.5, cy: H * 0.955, rx: W * 0.34, ry: H * 0.02, fill: '#000000', op: 0.22 }];
    const m = deadMatrix(bboxOf(rest), W, H, pose);
    content = draw(pre, ctx).body + `<g transform="matrix(${m.map(f3).join(' ')})">${draw(rest, ctx).body}</g>`;
  }
  const defs = ctx.defs.size ? `<defs>${[...ctx.defs.values()].join('')}</defs>` : '';
  const sl = slimSvg(defs, content, O);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${num(W)} ${num(H)}" width="${num(W)}" height="${num(H)}"${sl.attrs}>${sl.body}</svg>`;
}

function dims(r, look) {
  const [bw, bh] = r.rig.boxOf(look);
  return { bw, bh, W: bw * r.rig.UNIT, H: bh * r.rig.UNIT };
}

/** creature() 的 humanoid 分支：{ frames: { walk, dead }, meta } */
export function figure(r, spec) {
  if (r.profile === 'flat') throw new Error(`${r.archetype}：不提供 flat profile —— 走載入時轉貼圖（理由見 references/archetypes.md「humanoid」）`);
  const { look, source, ref } = lookOf(r, spec);
  const { bw, bh, W, H } = dims(r, look);
  const n = Math.max(2, spec.frames?.walk ?? 4);
  const walk = Array.from({ length: n }, (_, i) => frameSvg(r, look, W, H, i / n, 0, null, `w${i}`));
  const poses = r.rig.deadPoses(look, W, H);
  const dead = poses.map((pose, i) => frameSvg(r, look, W, H, 0, i + 1, pose, `d${i}`));
  const form = r.rig.formOf(look);
  const meta = {
    version: r.version, profile: 'texture', name: r.name, archetype: r.archetype, form, stage: form === 'boss' ? (look.stage ?? 'normal') : undefined,
    variants: r.variants, seed: r.seed, ref, look: source, fallback: r.fallback || source === 'default', size: r.size,
    box: [bw, bh], unit: r.rig.UNIT, viewBox: [W, H], anchor: [0.5, 0.955],          // 錨點＝腳底（地面線）水平置中
    bodyBox: { w: Number(num(W * 0.6)), h: Number(num(H * 0.9)) }, hitRadius: Number(num(Math.min(W, H) * 0.35)),
    maxBytes: form === 'boss' ? 8192 : 4096, states: { walk: n, dead: dead.length },
  };
  return { frames: { walk, dead }, meta };
}

/** 任意相位 t 的 walk 單格 —— verify 用 t＝1 檢查循環接縫 */
export function figurePhase(r, spec, t) {
  const { look } = lookOf(r, spec);
  const { W, H } = dims(r, look);
  return frameSvg(r, look, W, H, t, 0, null, 'p');
}
