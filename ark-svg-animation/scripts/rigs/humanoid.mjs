// humanoid 側面人形（1.1.0）：朝右行走的卡通人形（殭屍等），三種型態 —— walk（站立行走）、crawl（爬行）、boss（屍王：巨大屠夫）。
//
// 與其他 12 支 rig 不同：座標是絕對單位（viewBox＝外觀表的像素格 box × UNIT），不是「身長＝1」；
// 狀態是 walk（循環，預設 4 格）與 dead（2 格：0＝往後仰、1＝倒地），由 figure.mjs 組格，不走 swim／catch。
// 外觀（顏色、衣著、配件、體格）一律由「外觀表」給（look 物件，見 references/archetypes.md「humanoid」），
// 本檔只放畫法與中性預設 —— 不內建任何一款遊戲的外觀表（單一來源在使用方，轉接器見 looks.mjs）。
//
// 動畫只用相位 t（0～1）：步伐 −cos(2πt)、起伏 (1−cos 4πt)/2、手臂 sin(2πt)／sin(2π(t+¼))；
// 需要離散切換的（引信閃爍、電弧左右）用 round(t·4) mod 2 —— t＝1 與 t＝0 同相，接縫檢查才會過。
import { mix, fnv1a } from '../draw.mjs';

export const side = true;          // 側面人形：figure.mjs 組格
export const flat = false;         // 不提供 flat profile（裁切花紋是外觀的一部分；理由見 references/archetypes.md）
export const UNIT = 5;             // 1 個像素格＝5 個 viewBox 單位（與像素版長寬比相同）
/** 像素格尺寸（寬×高）：外觀表沒給 box 時依型態取預設 */
export const BOXES = { small: [18, 24], medium: [24, 30], large: [34, 40], special: [26, 32], xl: [30, 36], boss: [48, 56] };
/** 道具與固定配色（武器、電弧、血漬…）：外觀表可用 look.ink 覆寫個別鍵 */
export const INK = {
  outline: '#14121a', dark: '#26222e', blood: '#5a1c20', mouth: '#3a1418', tooth: '#f4f2ec', eyeWhite: '#eef2d8', pupil: '#4a4e5a',
  stitch: '#3a3a44', red: '#d8453f', redDark: '#7a1f24', orange: '#ee8a33', yellow: '#f2cb3d', brown: '#8a5a34', darkBrown: '#4e3424',
  tan: '#c9a46a', lightGrey: '#b8bcc6', grey: '#7c818f', darkGrey: '#4a4e5a', gold: '#e8b33a', cyan: '#5fd8f0', pink: '#e889b0',
  green: '#4f9a46', blue: '#3d6fd0', visor: '#22252e', visorGlint: '#8fa3b0',
};
/** 中性預設（外觀表沒有這一型時）：灰膚、灰衣、深藍褲 —— 能看、但明顯是「還沒給外觀」 */
export const DEFAULT_LOOK = { skin: '#a3ad98', shirt: '#7c818f', pants: '#2b3a6b', hair: '#4e3424' };
export const BOSS_LOOK = { skin: '#7f9468', rageSkin: '#c4554a', shade: '#2a3a24', rageShade: '#7a1f24', leather: '#4a2f22', pants: '#4e3424' };
export const STAGES = ['normal', 'rage', 'fury'];

const TAU = Math.PI * 2;
const lt = (c, k = 0.35) => mix(c, '#ffffff', k);
const dk = (c, k = 0.35) => mix(c, '#000000', k);
const G = (c) => ({ rg: [[0, lt(c, 0.4)], [0.55, c], [1, dk(c, 0.38)]], cx: 0.36, cy: 0.3, r: 0.78 });
const pt = (x, y) => [x, y];
const hr = (seed, i) => (fnv1a(`${seed}:${i}`) % 1000) / 1000;          // 名字 → 決定性偽隨機（只在造型，不在動畫）
const tick = (t, n = 4) => Math.round(t * n) % 2;                         // 離散切換（t＝1 ≡ t＝0）

/** 型態：外觀表的 form 優先；pose 'crawl' → crawl */
export function formOf(look) {
  if (look.form === 'boss' || look.cls === 'boss') return 'boss';
  if (look.form === 'crawl' || look.pose === 'crawl') return 'crawl';
  return 'walk';
}

/** 外觀 → 像素格尺寸 */
export function boxOf(look) {
  if (Array.isArray(look.box)) return look.box;
  if (typeof look.box === 'string' && BOXES[look.box]) return BOXES[look.box];
  return formOf(look) === 'boss' ? BOXES.boss : BOXES.medium;
}

/** 單格圖元（絕對座標）。dead：0 行走、1 往後仰、2 倒地 */
export function parts(t, look, W, H, dead = 0) {
  const I = { ...INK, ...(look.ink ?? {}) };
  const f = formOf(look);
  if (f === 'boss') return boss(look, I, W, H, t, dead);
  if (f === 'crawl') return crawler(look, I, W, H, t, dead);
  return walker(look, I, W, H, t, dead);
}

/** dead 兩格的整體變換：deg 旋轉、flipY 翻面（仰躺）、pre 畫在變換外（影子、血漬） */
export function deadPoses(look, W, H) {
  const gy = H * 0.955, f = formOf(look), I = { ...INK, ...(look.ink ?? {}) };
  const puddle = [ell(W * 0.45, gy, W * 0.3, H * 0.026, I.blood, { op: 0.55 }), ell(W * 0.3, gy + H * 0.008, W * 0.1, H * 0.013, I.blood, { op: 0.45 })];
  // 爬行屍：1.1.0 修正「倒地變化不明顯」—— 第 1 格頭栽地（前傾 14°），第 2 格翻成仰躺（四肢朝天）
  if (f === 'crawl') return [{ deg: 14 }, { deg: 0, flipY: true, pre: puddle }];
  return [{ deg: -28 }, { deg: -88, pre: puddle }];
}

// ── 共用小件 ────────────────────────────────────────────────────────────────
function limb(pts, color, w, ow, O) {
  return [
    { k: 'polyline', pts, stroke: O, sw: w + 2 * ow, cap: 'round', join: 'round' },
    { k: 'polyline', pts, stroke: color, sw: w, cap: 'round', join: 'round' },
  ];
}
const ell = (cx, cy, rx, ry, fill, o = {}) => ({ k: 'ellipse', cx, cy, rx, ry, fill, ...o });
const circ = (cx, cy, r, fill, o = {}) => ({ k: 'circle', cx, cy, r, fill, ...o });
const poly = (pts, fill, o = {}) => ({ k: 'polygon', pts, fill, ...o });
const pth = (d, fill, o = {}) => ({ k: 'path', d, fill, ...o });
const line = (pts, stroke, sw, o = {}) => ({ k: 'polyline', pts, stroke, sw, cap: 'round', join: 'round', ...o });
/** 多段短線合成一條 path（縫線、×眼）：list＝[[p0,p1,…],…] */
const segs = (list, stroke, sw, o = {}) => ({ k: 'path', d: list.flatMap((ps) => ps.map(([x, y], i) => [i ? 'L' : 'M', x, y])), fill: 'none', stroke, sw, cap: 'round', join: 'round', ...o });

// ── 頭 ──────────────────────────────────────────────────────────────────────
function head(z, I, hx, hy, R, st) {
  const out = [], ow = st.ow, O = I.outline;
  const P = (a, r) => pt(hx + Math.cos((a * Math.PI) / 180) * R * r, hy + Math.sin((a * Math.PI) / 180) * R * r);
  // （0.1 預覽有一個「耳」橢圓：整個落在頭的橢圓內、又先畫 → 完全被頭蓋住、看不到 → 1.1.0 拿掉，畫面不變、省 70 B）
  out.push(ell(hx, hy, R, R * 0.96, G(z.skin), { stroke: O, sw: ow * 1.6 }));                                      // 頭
  out.push(ell(hx - R * 0.1, hy + R * 0.42, R * 0.16, R * 0.12, dk(z.skin, 0.25), { op: 0.6 }));                  // 腐斑
  out.push(ell(hx + R * 0.97, hy + R * 0.14, R * 0.12, R * 0.1, dk(z.skin, 0.1), { stroke: O, sw: ow * 0.8 }));   // 鼻
  if (z.hair && !z.hat) {                                                                                         // 亂髮／沖天（電擊）／捲毛（金髮）
    const spiky = z.special === 'electric', puffy = z.special === 'wheel';
    const outer = [], inner = [];
    for (let i = 0, n = spiky ? 9 : 7; i <= n; i++) outer.push(P(150 + (175 * i) / n, spiky ? (i % 2 ? 1.42 : 1.02) : puffy ? (i % 2 ? 1.22 : 1.08) : (i % 2 ? 1.12 : 1.03)));
    for (let i = 6; i >= 0; i--) inner.push(P(150 + (165 * i) / 6, i % 2 ? 0.62 : 0.76));
    out.push(poly([...outer, ...inner], G(z.hair), { stroke: O, sw: ow, join: 'round' }));
  }
  if (z.band) out.push({ k: 'clip', shape: ell(hx, hy, R, R * 0.96), children: [line([pt(hx - R * 1.1, hy - R * 0.3), pt(hx + R * 1.1, hy - R * 0.42)], z.band, R * 0.24)] });
  // 眼：泛白、一大一小；倒地改 ×
  const e1 = [hx + R * 0.36, hy - R * 0.08, R * 0.3], e2 = [hx + R * 0.8, hy - R * 0.02, R * 0.19];
  if (st.xeyes) {
    out.push(segs([e1, e2].flatMap(([x, y, r]) => [[pt(x - r * 0.7, y - r * 0.7), pt(x + r * 0.7, y + r * 0.7)], [pt(x - r * 0.7, y + r * 0.7), pt(x + r * 0.7, y - r * 0.7)]]), O, ow * 1.3));
  } else {
    out.push(ell(hx + R * 0.52, hy - R * 0.06, R * 0.52, R * 0.36, dk(z.skin, 0.45), { op: 0.35 }));            // 眼窩
    // 先畫兩個眼白、再兩個瞳孔、再兩個反光（兩眼不互相遮住瞳孔，畫面與逐眼畫相同；同色相鄰 → mergeParts 併成一個 path）
    for (const [x, y, r] of [e1, e2]) out.push(circ(x, y, r, I.eyeWhite, { stroke: O, sw: ow * 0.9 }));
    for (const [x, y, r] of [e1, e2]) out.push(circ(x + r * 0.28, y + r * 0.1, r * 0.34, I.pupil));
    for (const [x, y, r] of [e1, e2]) out.push(circ(x - r * 0.3, y - r * 0.35, r * 0.2, '#ffffff'));
  }
  out.push(poly([pt(hx + R * 0.38, hy + R * 0.42), pt(hx + R * 0.93, hy + R * 0.34), pt(hx + R * 0.88, hy + R * 0.64), pt(hx + R * 0.5, hy + R * 0.62)], I.mouth, { stroke: O, sw: ow * 0.8, join: 'round' }));
  out.push(poly([pt(hx + R * 0.58, hy + R * 0.4), pt(hx + R * 0.72, hy + R * 0.38), pt(hx + R * 0.66, hy + R * 0.5)], I.tooth));
  const sl = [[pt(hx + R * 0.02, hy + R * 0.22), pt(hx + R * 0.3, hy + R * 0.56)]];                            // 臉頰縫線
  for (let i = 1; i <= 2; i++) { const x = hx + R * (0.02 + 0.093 * i), y = hy + R * (0.22 + 0.113 * i); sl.push([pt(x - R * 0.08, y + R * 0.05), pt(x + R * 0.08, y - R * 0.05)]); }
  out.push(segs(sl, I.stitch, ow * 0.6));
  const h = z.hat;
  if (h) {
    const c = h.color;
    if (h.kind === 'cap') {
      const dome = []; for (let i = 0; i <= 6; i++) dome.push(P(185 + (170 * i) / 6, 1.06));
      out.push(ell(hx + R * 0.95, hy - R * 0.42, R * 0.5, R * 0.13, dk(c, 0.2), { stroke: O, sw: ow }));
      out.push(poly([...dome, pt(hx + R, hy - R * 0.4), pt(hx - R * 1.04, hy - R * 0.3)], G(c), { stroke: O, sw: ow * 1.3, join: 'round' }));
      if (h.badge) out.push(circ(hx + R * 0.55, hy - R * 0.72, R * 0.16, h.badge, { stroke: O, sw: ow * 0.7 }));
    } else if (h.kind === 'helmet' || h.kind === 'visor') {
      const dome = []; for (let i = 0; i <= 8; i++) dome.push(P(180 + (180 * i) / 8, 1.16));
      out.push(poly(dome, G(c), { stroke: O, sw: ow * 1.4, join: 'round' }));
      out.push(ell(hx + R * 0.05, hy - R * 0.02, R * 1.28, R * 0.16, dk(c, 0.15), { stroke: O, sw: ow }));
      out.push(ell(hx - R * 0.3, hy - R * 0.72, R * 0.28, R * 0.12, lt(c, 0.55), { op: 0.7, rot: -25 }));
      if (h.kind === 'visor') out.push(pth([['M', hx + R * 0.05, hy - R * 0.25], ['L', hx + R * 1.12, hy - R * 0.3], ['L', hx + R * 1.06, hy + R * 0.18], ['L', hx + R * 0.1, hy + R * 0.2], ['Z']], I.visor, { stroke: O, sw: ow }),
        line([pt(hx + R * 0.3, hy - R * 0.12), pt(hx + R * 0.9, hy - R * 0.15)], I.visorGlint, ow * 0.8, { op: 0.8 }));
    } else if (h.kind === 'nurse') {
      out.push(poly([pt(hx - R * 0.55, hy - R * 0.72), pt(hx - R * 0.35, hy - R * 1.32), pt(hx + R * 0.55, hy - R * 1.32), pt(hx + R * 0.7, hy - R * 0.74)], G(c), { stroke: O, sw: ow * 1.2, join: 'round' }));
      if (h.band) out.push(poly([pt(hx - R * 0.48, hy - R * 0.9), pt(hx - R * 0.43, hy - R * 1.06), pt(hx + R * 0.61, hy - R * 1.06), pt(hx + R * 0.65, hy - R * 0.9)], h.band));
      if (z.hair) out.push(pth([['M', hx - R * 1.02, hy + R * 0.2], ['Q', hx - R * 1.15, hy - R * 0.7, hx - R * 0.4, hy - R * 0.8], ['L', hx - R * 0.3, hy - R * 0.5], ['Q', hx - R * 0.7, hy - R * 0.4, hx - R * 0.72, hy + R * 0.3], ['Z']], G(z.hair), { stroke: O, sw: ow }));
    }
  }
  return out;
}

/** 一組圖元的最低點（含描邊半寬）—— 判斷花樣會不會碰到下擺 */
function maxY(list) {
  let y = -Infinity;
  for (const o of list) {
    const m = o.stroke && o.stroke !== 'none' ? (o.sw ?? 0) / 2 : 0;
    if (o.k === 'polyline' || o.k === 'polygon') for (const [, v] of o.pts) y = Math.max(y, v + m);
    else if (o.k === 'path') for (const [, ...v] of o.d) for (let i = 1; i < v.length; i += 2) y = Math.max(y, v[i] + m);
    else if (o.k === 'circle') y = Math.max(y, o.cy + o.r + m);
    else if (o.k === 'ellipse') y = Math.max(y, o.cy + Math.max(o.rx, o.ry) + m);
    else return Infinity;
  }
  return y;
}

// ── walk：站立行走 ───────────────────────────────────────────────────────────
function walker(z, I, W, H, t, dead) {
  const O = I.outline, seed = z.seed ?? '';
  const stride = dead ? 0 : -Math.cos(TAU * t), bob = dead ? 0 : (1 - Math.cos(2 * TAU * t)) / 2;
  const sway = dead ? 0 : Math.sin(TAU * t), sway2 = dead ? 0 : Math.sin(TAU * (t + 0.25));
  const run = z.pose === 'run', hunch = !!z.hunch, fat = z.build === 'fat', huge = z.build === 'huge', child = !!z.child;
  const drills = z.special === 'drill' || z.special === 'drill2';
  const k = child ? 0.8 : 1;
  const ow = Math.max(1.2, H * 0.011);
  const gy = H * 0.95;
  const R = H * (child ? 0.155 : 0.14) * (huge ? 0.82 : 1);
  const legLen = H * 0.25 * k, torso = H * (huge ? 0.3 : 0.27) * k;
  const tw = H * (fat ? 0.27 : huge ? 0.3 : 0.19) * (child ? 0.9 : 1);
  const lean = run ? 0.35 : hunch ? 0.5 : 0.12;
  const cx = W * (huge || fat ? 0.4 : 0.38) - (drills ? W * 0.06 : 0);
  const hipY = gy - legLen + bob * H * 0.022, shY = hipY - torso, dx = lean * torso;
  const lw = H * (fat || huge ? 0.085 : 0.062) * (child ? 0.85 : 1), aw = H * (huge ? 0.075 : fat ? 0.065 : 0.052) * k;
  const hx = cx + dx + tw * 0.12 + R * 0.25, hy = shY - R * 0.72 + (hunch ? R * 0.45 : 0);
  const parts = [], back = [], front = [];
  const sleeve = z.tank ? z.skin : z.shirt;
  const sx = cx + dx + tw * 0.15, sy = shY + H * 0.045;                          // 肩
  const armLen = H * (huge ? 0.27 : 0.24) * k * (drills ? 0.8 : 1);

  parts.push(ell(cx + W * 0.04, gy + H * 0.01, tw * 0.95 + lw, H * 0.022, '#000000', { op: 0.25, shadow: 1 }));   // 影子

  // 背後配件
  const BX = cx - tw / 2 + dx * 0.4;
  if (z.backpack) back.push(pth([['M', BX - H * 0.1, shY + H * 0.04], ['Q', BX - H * 0.11, shY, BX - H * 0.04, shY], ['L', BX + H * 0.01, shY], ['L', BX + H * 0.01, shY + torso * 0.78], ['L', BX - H * 0.1, shY + torso * 0.78], ['Z']], G(z.backpack), { stroke: O, sw: ow * 1.3, join: 'round' }));
  if (z.special === 'electric') {
    back.push(pth([['M', BX - H * 0.1, shY + H * 0.03], ['L', BX + H * 0.01, shY + H * 0.03], ['L', BX + H * 0.01, shY + torso * 0.75], ['L', BX - H * 0.1, shY + torso * 0.75], ['Z']], G(I.yellow), { stroke: O, sw: ow * 1.3 }));
    back.push(pth([['M', BX - H * 0.1, shY + H * 0.03], ['L', BX + H * 0.01, shY + H * 0.03], ['L', BX + H * 0.01, shY + H * 0.07], ['L', BX - H * 0.1, shY + H * 0.07], ['Z']], I.dark));
    back.push(line([pt(BX - H * 0.045, shY + H * 0.03), pt(BX - H * 0.045, shY - H * 0.04), pt(sx + H * 0.02, sy - H * 0.02)], I.dark, ow * 1.2, { fill: 'none' }));
  }
  if (z.special === 'flag') {
    const px = BX - H * 0.04, top = hy - R * 1.6;
    back.push(...limb([pt(px, hipY), pt(px, top)], I.brown, ow * 1.6, ow * 0.7, O));
    const w = H * 0.22, fh = H * 0.15, wv = Math.sin(TAU * t) * H * 0.025;
    back.push(pth([['M', px, top], ['Q', px - w * 0.5, top + wv, px - w, top + fh * 0.3 - wv], ['L', px - w * 0.8, top + fh * 0.5], ['L', px - w, top + fh * 0.75 + wv], ['Q', px - w * 0.5, top + fh - wv, px, top + fh], ['Z']], G(z.flag ?? I.red), { stroke: O, sw: ow * 1.2, join: 'round' }));
    back.push(circ(px - w * 0.42, top + fh * 0.5 + wv * 0.2, fh * 0.16, I.yellow, { stroke: O, sw: ow * 0.7 }));
  }
  if (z.special === 'wheel') {
    // 8 扇區、4 色重複（180° 對稱）→ 一個循環轉 180°，首尾相同
    const wx = BX - H * 0.05, wy = shY + H * 0.04, r = H * 0.14, cols = [I.red, I.yellow, I.green, I.blue], rot = t * 180;
    back.push(circ(wx, wy, r * 1.12, I.gold, { stroke: O, sw: ow * 1.4 }));
    for (let i = 0; i < 8; i++) {
      const a0 = ((rot + i * 45) * Math.PI) / 180, a1 = a0 + Math.PI / 4, am = (a0 + a1) / 2, kq = r / Math.cos(Math.PI / 8);
      back.push(pth([['M', wx, wy], ['L', wx + Math.cos(a0) * r, wy + Math.sin(a0) * r], ['Q', wx + Math.cos(am) * kq, wy + Math.sin(am) * kq, wx + Math.cos(a1) * r, wy + Math.sin(a1) * r], ['Z']], cols[i % 4]));
    }
    back.push(circ(wx, wy, r * 0.22, I.tooth, { stroke: O, sw: ow }));
  }
  if (z.mutant) for (const [ox, oy, rr] of [[-0.02, 0.01, 0.065], [-0.06, 0.08, 0.045], [0.03, -0.03, 0.035]]) back.push(circ(BX + H * ox, shY + H * oy, H * rr, G(I.pink), { stroke: O, sw: ow }));

  // 手臂
  const armPts = (ax, ay, a, len, sag) => [pt(ax, ay), pt(ax + Math.cos(a) * len * 0.5, ay + Math.sin(a) * len * 0.5 + sag), pt(ax + Math.cos(a) * len, ay + Math.sin(a) * len)];
  let aF, aB;
  if (dead === 1) { aF = -1.1; aB = -1.35; }
  else if (dead === 2) { aF = 0.05; aB = 0.3; }
  else if (hunch) { aF = 0.95 + sway * 0.05; aB = 0.25 + sway2 * 0.08; }
  else if (z.mop) { aF = 0.45 + sway * 0.05; aB = 0.1 + sway2 * 0.08; }
  else { aF = 0.08 + sway * 0.1; aB = -0.02 + sway2 * 0.1; }
  let backArm, frontArm;
  if (run && !dead) {
    const ua = Math.PI / 2 + sway * 0.7, ub = Math.PI / 2 - sway * 0.7, l2 = armLen * 0.5;
    const mk = (a) => { const ex = sx + Math.cos(a) * l2, ey = sy + Math.sin(a) * l2; return [pt(sx, sy), pt(ex, ey), pt(ex + Math.cos(a - 1.5) * l2, ey + Math.sin(a - 1.5) * l2)]; };
    frontArm = mk(ua); backArm = mk(ub).map(([x, y]) => pt(x - H * 0.02, y - H * 0.01));
  } else {
    backArm = armPts(sx - H * 0.02, sy - H * 0.01, aB, armLen, H * 0.012);
    frontArm = armPts(sx, sy, aF, armLen, H * 0.015);
  }
  const fh = frontArm[2];
  // 連環電鑽：1.1.0 修正「第二支鑽被身體擋住」—— 後手改成從腰側往前下方伸出、畫在身體前面，第二支鑽在第一支下方完整露出
  let drill2Arm = null;
  if (z.special === 'drill2') {
    const a2 = dead === 1 ? -0.9 : dead === 2 ? 0.35 : 0.42 + sway2 * 0.06;
    drill2Arm = armPts(sx - H * 0.01, sy + torso * 0.42, a2, armLen * 1.5, H * 0.01);
  } else {
    const bh = backArm[2];
    back.push(...limb(backArm, dk(sleeve, 0.3), aw, ow, O), circ(bh[0], bh[1], aw * 0.72, dk(z.skin, 0.3), { stroke: O, sw: ow }));
  }

  // 腿
  const S = H * (run ? 0.13 : huge ? 0.06 : 0.085);
  const leg = (x0, s, liftPh, col) => {
    const lift = Math.max(0, liftPh) * H * 0.035;
    const fx = x0 + s * S, fy = gy - lw * 0.45 - lift;
    return [...limb([pt(x0, hipY), pt((x0 + fx) / 2 + H * 0.025, (hipY + fy) / 2), pt(fx, fy)], col, lw, ow, O), ell(fx + lw * 0.45, fy + lw * 0.05, lw * 0.85, lw * 0.45, I.dark, { stroke: O, sw: ow })];
  };
  back.push(...leg(cx - tw * 0.12, -stride, -Math.sin(TAU * t), dk(z.pants, 0.3)));
  const frontLeg = leg(cx + tw * 0.12, stride, Math.sin(TAU * t), z.pants);

  // 身體
  const L0 = cx - tw / 2, R0 = cx + tw / 2, TL = L0 + dx * 0.9, TR = R0 + dx, BR = R0 + (fat ? tw * 0.12 : 0), hem = H * 0.035, cr = tw * 0.22;
  const td = [['M', L0, hipY], ['L', TL, shY + cr], ['Q', TL, shY, TL + cr, shY], ['L', TR - cr, shY], ['Q', TR, shY, TR, shY + cr]];
  if (fat) td.push(['C', TR + tw * 0.42, shY + torso * 0.35, BR + tw * 0.32, hipY - torso * 0.15, BR, hipY]);
  else td.push(['L', BR, hipY]);
  for (let i = 1; i <= 4; i++) td.push(['L', BR + ((L0 - BR) * (i - 0.5)) / 4, hipY + (i % 2 ? hem : hem * 0.2)], ['L', BR + ((L0 - BR) * i) / 4, hipY + (i % 2 ? hem * 0.25 : hem)]);
  td.push(['Z']);
  const body = [pth([['M', L0 + tw * 0.02, hipY - H * 0.03], ['L', BR, hipY - H * 0.03], ['L', BR + tw * 0.02, hipY + lw * 0.8], ['L', L0, hipY + lw * 0.8], ['Z']], G(z.pants), { stroke: O, sw: ow * 1.3, join: 'round' })];
  if (z.dress) body.push(pth([['M', L0 - tw * 0.05, hipY - H * 0.04], ['L', BR + tw * 0.05, hipY - H * 0.04], ['L', BR + tw * 0.28, hipY + legLen * 0.5], ['L', L0 - tw * 0.28, hipY + legLen * 0.5], ['Z']], G(z.shirt), { stroke: O, sw: ow * 1.3, join: 'round' }));
  body.push(pth(td, G(z.shirt), { stroke: O, sw: ow * 1.6, join: 'round' }));
  // 衣服花樣（裁切在身體內）
  const deco = [], holes = [];
  const band = (y, color, w) => line([pt(L0 - tw, y), pt(TR + tw, y)], color, w);   // 兩端遠在裁切外，端點形狀看不到 → 沿用根的 round（省屬性）
  if (z.tank) deco.push(pth([['M', TL, shY], ['L', TL + tw * 0.3, shY], ['Q', TL + tw * 0.5, shY + torso * 0.3, TR - tw * 0.25, shY], ['L', TR + tw, shY], ['L', TR + tw, shY - H], ['L', TL, shY - H], ['Z']], G(z.skin)));
  // 單色橫條紋（小孩殭屍）：1.1.0 修正「條紋太花」—— 由每 0.05H 一條細紋改成 3 條寬紋
  if (z.stripe) for (let i = 0; i < 3; i++) deco.push(band(shY + torso * 0.2 + i * H * 0.085, z.stripe, H * 0.036));
  if (z.stripes) for (const p of [0.38, 0.72]) deco.push(band(shY + torso * p, z.stripes, H * 0.03));
  if (z.camo) for (let i = 0; i < 6; i++) deco.push(ell(L0 + tw * hr(seed, i) * 1.2, shY + torso * hr(seed, i + 9), tw * 0.2, torso * 0.1, z.camo, { rot: hr(seed, i + 20) * 90 }));
  if (z.vest) deco.push(pth([['M', TL + tw * 0.12, shY - 1], ['L', TR - tw * 0.08, shY - 1], ['L', BR, hipY + hem], ['L', L0 - 1, hipY + hem], ['Z']], G(z.vest)), band(shY + torso * 0.55, I.yellow, H * 0.025));
  if (!z.armor && !z.vest) for (let i = 0; i < 2; i++) {
    const x = L0 + tw * (0.25 + hr(seed, 40 + i) * 0.5), y = shY + torso * (0.3 + hr(seed, 50 + i) * 0.45), r = tw * 0.12;
    holes.push(poly([pt(x - r, y), pt(x - r * 0.2, y - r * 0.8), pt(x + r, y - r * 0.3), pt(x + r * 0.4, y + r * 0.9)], dk(z.skin, 0.1)));
  }
  if (z.armor) deco.push(pth([['M', L0 + tw * 0.15, shY + torso * 0.15], ['L', TR - tw * 0.1, shY + torso * 0.12], ['L', BR - tw * 0.08, shY + torso * 0.62], ['L', L0 + tw * 0.2, shY + torso * 0.66], ['Z']], G(z.armor), { stroke: O, sw: ow }), band(hipY - torso * 0.12, I.lightGrey, torso * 0.1));
  if (z.belt) deco.push(band(hipY - H * 0.01, z.belt, H * 0.028), circ(BR - tw * 0.15, hipY - H * 0.01, H * 0.018, I.gold));
  if (z.collar) deco.push(poly([pt(TR - tw * 0.55, shY - 1), pt(TR + 1, shY - 1), pt(TR - tw * 0.2, shY + torso * 0.2)], z.collar, { stroke: O, sw: ow * 0.6 }));
  if (z.tie) deco.push(poly([pt(TR - tw * 0.22, shY), pt(TR - tw * 0.05, shY), pt(TR - tw * 0.02, shY + torso * 0.62), pt(TR - tw * 0.15, shY + torso * 0.72), pt(TR - tw * 0.25, shY + torso * 0.6)], G(z.tie), { stroke: O, sw: ow * 0.7 }));
  if (z.special === 'bomb') {
    for (let i = 0; i < 3; i++) deco.push(pth([['M', L0 + tw * (0.12 + i * 0.27), shY + torso * 0.28], ['L', L0 + tw * (0.32 + i * 0.27), shY + torso * 0.28], ['L', L0 + tw * (0.32 + i * 0.27), shY + torso * 0.75], ['L', L0 + tw * (0.12 + i * 0.27), shY + torso * 0.75], ['Z']], G(I.red), { stroke: O, sw: ow * 0.8 }));
    deco.push(band(shY + torso * 0.52, I.dark, H * 0.025));
  }
  // 裁切形狀：花樣全在腰線以上時，用不含下擺鋸齒的身體輪廓（結果相同、少 8 個頂點）
  if (deco.length) body.push({ k: 'clip', shape: pth(maxY(deco) <= hipY ? [...td.slice(0, fat ? 6 : 6), ['Z']] : td), children: deco });
  body.push(...holes);
  if (z.apron) {
    body.push(pth([['M', cx + tw * 0.05, shY + torso * 0.12], ['L', BR + tw * 0.05, shY + torso * 0.15], ['L', BR + tw * 0.12, hipY + legLen * 0.42], ['L', cx + tw * 0.02, hipY + legLen * 0.42], ['Z']], G(z.apron), { stroke: O, sw: ow * 1.2, join: 'round' }));
    for (let i = 0; i < 3; i++) body.push(circ(cx + tw * (0.15 + hr(seed, 60 + i) * 0.3), shY + torso * (0.4 + hr(seed, 70 + i) * 0.8), tw * 0.05, I.blood, { op: 0.75 }));
  }
  if (z.special === 'flash') for (let i = 0; i < 3; i++) {
    const gx = L0 + tw * (0.15 + i * 0.36), gyy = hipY - H * 0.02;
    body.push(ell(gx, gyy, H * 0.03, H * 0.036, G(I.lightGrey), { stroke: O, sw: ow }), pth([['M', gx - H * 0.016, gyy - H * 0.03], ['L', gx + H * 0.016, gyy - H * 0.03], ['L', gx + H * 0.012, gyy - H * 0.055], ['L', gx - H * 0.012, gyy - H * 0.055], ['Z']], I.yellow, { stroke: O, sw: ow * 0.7 }));
  }
  if (z.special === 'bomb') {
    const bx = L0 + tw * 0.5, by = shY + torso * 0.28, on = tick(t);
    body.push(line([pt(bx, by), pt(bx + tw * 0.15, by - H * 0.05), pt(bx + tw * 0.05, by - H * 0.08)], I.dark, ow * 1.2, { fill: 'none' }));
    body.push(circ(bx + tw * 0.05, by - H * 0.085, H * (on ? 0.014 : 0.022), on ? I.orange : I.yellow, { stroke: O, sw: ow * 0.6 }));   // 引信閃爍
  }

  // 前手＋手持物
  if (z.mop) {
    const top = pt(fh[0] + H * 0.07, fh[1] - H * 0.24), bot = pt(fh[0] - H * 0.06, gy - H * 0.03);
    front.push(...limb([top, bot], I.tan, ow * 1.8, ow * 0.7, O));
    for (let i = -2; i <= 2; i++) front.push(...limb([pt(bot[0], bot[1]), pt(bot[0] + i * H * 0.02 - H * 0.01, gy)], I.lightGrey, ow * 1.6, ow * 0.5, O));
  }
  if (z.cane && !dead) front.push(...limb([pt(fh[0], fh[1] - H * 0.01), pt(fh[0] + H * 0.02, gy)], I.brown, ow * 1.8, ow * 0.7, O), ...limb([pt(fh[0] - H * 0.04, fh[1] - H * 0.02), pt(fh[0], fh[1] - H * 0.01)], I.brown, ow * 1.8, ow * 0.7, O));
  // 電鑽：機身、鑽頭、螺紋、橘色護圈。雙電鑽時兩支「同類零件」排在一起（兩支不重疊 → 螺紋與護圈各併成一條 path，畫面相同）
  const drill = (x, y, a, ph) => {
    const ca = Math.cos(a), sa = Math.sin(a), Q = (u, v) => pt(x + ca * u - sa * v, y + sa * u + ca * v);
    const bw = H * 0.05, bl = H * 0.08, cl = H * 0.13, p = ph - Math.floor(ph);
    return {
      body: poly([Q(-bl * 0.2, -bw), Q(bl, -bw), Q(bl, bw), Q(-bl * 0.2, bw)], G(I.grey), { stroke: O, sw: ow }),
      bit: poly([Q(bl, -bw * 0.75), Q(bl + cl, 0), Q(bl, bw * 0.75)], G(I.lightGrey), { stroke: O, sw: ow, join: 'round' }),
      thread: [0, 1, 2].map((i) => { const u = bl + cl * ((i + p) / 3.2), v = bw * 0.75 * (1 - (u - bl) / cl); return [Q(u, -v), Q(u + cl * 0.12, v)]; }),
      collar: [Q(bl * 0.1, -bw * 1.25), Q(bl * 0.55, -bw * 1.25), Q(bl * 0.55, -bw), Q(bl * 0.1, -bw)],
    };
  };
  const drillParts = (list) => [
    ...list.flatMap((d) => [d.body, d.bit]),
    segs(list.flatMap((d) => d.thread), I.darkGrey, ow * 0.8),
    pth(list.flatMap((d) => d.collar.map(([x, y], i) => [i ? 'L' : 'M', x, y]).concat([['Z']])), I.orange, { stroke: O, sw: ow * 0.7 }),
  ];
  if (drill2Arm) {
    // 兩隻手臂同色、互不重疊：先兩條外框、再兩條袖子（相鄰同色 → 各併成一條 path）
    const a1 = limb(drill2Arm, sleeve, aw, ow, O), a2 = limb(frontArm, sleeve, aw, ow, O);
    front.push(a1[0], a2[0], a1[1], a2[1]);
  } else front.push(...limb(frontArm, sleeve, aw, ow, O));
  if (z.mutant) {
    const ma = armPts(cx + dx * 0.5, shY + torso * 0.45, 0.35 + sway2 * 0.12, armLen * 1.05, H * 0.02);
    front.push(...limb(ma, z.skin, aw * 0.9, ow, O), circ(ma[2][0], ma[2][1], aw * 0.7, z.skin, { stroke: O, sw: ow }));
  }
  if (drill2Arm) { const h2 = drill2Arm[2]; front.push(...drillParts([drill(h2[0], h2[1], Math.atan2(h2[1] - drill2Arm[1][1], h2[0] - drill2Arm[1][0]), t + 0.5), drill(fh[0], fh[1], aF, t)])); }
  else if (drills) front.push(...drillParts([drill(fh[0], fh[1], aF, t)]));
  else front.push(circ(fh[0], fh[1], aw * 0.75, G(z.skin), { stroke: O, sw: ow }), segs([[pt(fh[0] + aw * 0.5, fh[1] - aw * 0.2), pt(fh[0] + aw * 1.0, fh[1] - aw * 0.1)], [pt(fh[0] + aw * 0.5, fh[1] + aw * 0.25), pt(fh[0] + aw * 0.95, fh[1] + aw * 0.35)]], dk(z.skin, 0.2), aw * 0.32));
  if (z.cleaver) {
    const x = fh[0], y = fh[1];
    front.push(...limb([pt(x, y + H * 0.01), pt(x + H * 0.01, y - H * 0.06)], I.brown, ow * 2, ow * 0.7, O));
    front.push(pth([['M', x - H * 0.03, y - H * 0.06], ['L', x + H * 0.11, y - H * 0.07], ['L', x + H * 0.12, y - H * 0.18], ['L', x - H * 0.02, y - H * 0.19], ['Z']], G(I.lightGrey), { stroke: O, sw: ow * 1.2, join: 'round' }), line([pt(x + H * 0.11, y - H * 0.075), pt(x + H * 0.12, y - H * 0.175)], '#ffffff', ow, { op: 0.8 }));
  }
  if (z.special === 'electric' && !dead) {
    const zz = (x, y, s) => line([pt(x, y), pt(x + s, y - s * 0.6), pt(x + s * 0.2, y - s), pt(x + s * 1.1, y - s * 1.7)], I.cyan, ow * 1.1, { fill: 'none' });
    if (tick(t)) front.push(zz(fh[0] + aw, fh[1] - aw, H * 0.05), zz(hx + R * 0.6, hy - R * 1.4, H * 0.04));
    else front.push(zz(fh[0] + aw * 0.5, fh[1] + aw * 0.3, H * 0.045), zz(hx - R * 0.5, hy - R * 1.45, H * 0.045));
  }
  return [...parts, ...back, ...frontLeg, ...body, ...head(z, I, hx, hy, R, { ow, xeyes: dead === 2 }), ...front];
}

// ── crawl：爬行 ─────────────────────────────────────────────────────────────
function crawler(z, I, W, H, t, dead) {
  const O = I.outline;
  const reach = dead ? 0 : -Math.cos(TAU * t), bob = dead ? 0 : Math.sin(TAU * t * 2);
  const ow = Math.max(1.2, H * 0.011), gy = H * 0.95;
  const by = gy - H * 0.09 + bob * H * 0.006, bx = W * 0.4;
  const out = [ell(W * 0.48, gy + H * 0.005, W * 0.42, H * 0.02, '#000000', { op: 0.25, shadow: 1 })];
  out.push(...limb([pt(bx - W * 0.15, by + H * 0.02), pt(W * 0.08, gy - H * 0.03)], dk(z.pants, 0.3), H * 0.05, ow, O));     // 後腳拖地
  out.push(...limb([pt(bx - W * 0.12, by + H * 0.03), pt(W * 0.14, gy - H * 0.02)], z.pants, H * 0.05, ow, O));
  const sx = bx + W * 0.18, sy = by - H * 0.01;
  // 倒地第 1 格：雙手往前攤開（不再撐地）
  const splay = dead === 1 ? H * 0.04 : 0;
  const b = [pt(sx - W * 0.04, sy), pt(sx + W * 0.08 + reach * W * 0.04, sy - H * 0.05 + splay), pt(sx + W * 0.2 - reach * W * 0.06, gy - H * 0.02)];
  out.push(...limb(b, dk(z.shirt, 0.3), H * 0.045, ow, O), circ(b[2][0], b[2][1], H * 0.028, dk(z.skin, 0.3), { stroke: O, sw: ow }));
  out.push(ell(bx - W * 0.19, by + H * 0.02, W * 0.11, H * 0.045, G(z.pants), { stroke: O, sw: ow * 1.3 }));
  out.push(pth([['M', bx - W * 0.22, by + H * 0.03], ['Q', bx - W * 0.2, by - H * 0.08, bx + W * 0.1, by - H * 0.075], ['Q', bx + W * 0.28, by - H * 0.06, bx + W * 0.26, by + H * 0.03], ['L', bx + W * 0.1, by + H * 0.055], ['L', bx, by + H * 0.035], ['L', bx - W * 0.1, by + H * 0.055], ['Z']], G(z.shirt), { stroke: O, sw: ow * 1.5, join: 'round' }));
  const a = [pt(sx, sy), pt(sx + W * 0.1 - reach * W * 0.03, sy - H * 0.05 + splay), pt(sx + W * 0.27 + reach * W * 0.05, gy - H * 0.02)];
  out.push(...limb(a, z.shirt, H * 0.045, ow, O), circ(a[2][0], a[2][1], H * 0.03, G(z.skin), { stroke: O, sw: ow }));
  out.push(...head(z, I, bx + W * 0.33, by - H * 0.085 + (dead === 1 ? H * 0.06 : 0), H * 0.115, { ow, xeyes: dead === 2 }));
  return out;
}

// ── boss：屍王（巨大腐化屠夫；stage normal／rage／fury） ──────────────────────
function boss(z, I, W, H, t, dead) {
  const O = I.outline, stage = STAGES.includes(z.stage) ? z.stage : 'normal', rage = stage !== 'normal';
  const L = { ...BOSS_LOOK, ...z };
  const skin = rage ? L.rageSkin : L.skin, shade = rage ? L.rageShade : L.shade, leather = L.leather;
  const sc = W / 240;                                       // 造型以 240×280 設計，依 box 等比
  const X = (v) => v * sc;
  const by = dead ? 0 : X(((1 - Math.cos(2 * TAU * t)) / 2) * 5), st = dead ? 0 : X(-Math.cos(TAU * t) * 15);
  const ow = X(2.6), gy = H * 0.965, cx = X(95), hipY = X(200) + by;
  const Y = (v) => X(v) + by;
  const P = (x, y) => pt(cx + X(x), Y(y));
  const out = [ell(cx + X(10), gy + X(3), X(90), X(8), '#000000', { op: 0.28, shadow: 1 })];
  // 背上的武器殘骸：1.1.0 修正「倒地時太亂」—— 倒地只留斷劍與斧頭兩件
  out.push(...limb([P(-30, 90), P(-75, 15)], I.lightGrey, X(9), ow, O), ...limb([P(-58, 58), P(-42, 68)], I.brown, X(6), ow, O));                // 斷劍＋護手
  if (!dead) out.push(...limb([P(-15, 75), P(-30, 10)], I.brown, X(4), ow, O), poly([P(-30, 10), P(-40, 2), P(-26, 0)], I.red, { stroke: O, sw: ow * 0.7 }));   // 箭
  out.push(...limb([P(-50, 120), P(-98, 60)], I.brown, X(7), ow, O), pth([['M', ...P(-92, 42)], ['Q', ...P(-120, 55), ...P(-112, 82)], ['L', ...P(-96, 70)], ['Z']], G(I.grey), { stroke: O, sw: ow, join: 'round' }));   // 斧頭
  if (!dead) out.push(...limb([P(0, 70), P(10, 8)], I.darkGrey, X(5), ow, O), ...limb([P(-60, 158), P(-108, 138)], I.lightGrey, X(8), ow, O));   // 鋼筋、斷刃
  // 後手＋鐵鉤、後腳
  out.push(...limb([P(-25, 105), P(-38, 140), P(-35, 175)], shade, X(20), ow, O));
  out.push(pth([['M', ...P(-38, 180)], ['L', ...P(-38, 205)], ['Q', ...P(-38, 220), ...P(-50, 218)], ['Q', ...P(-60, 214), ...P(-56, 204)]], 'none', { stroke: I.grey, sw: X(5), cap: 'round' }));
  const legF = (x0, s, col) => [...limb([pt(x0, hipY), pt(x0 + s * 0.5 + X(6), (hipY + gy) / 2), pt(x0 + s, gy - X(8))], col, X(26), ow, O), ell(x0 + s + X(10), gy - X(5), X(22), X(9), I.dark, { stroke: O, sw: ow })];
  out.push(...legF(cx - X(20), -st, rage ? I.redDark : dk(L.pants, 0.3)));
  // 身體：駝峰＋大肚、縫線、暴筋
  out.push(ell(cx - X(5), Y(100), X(60), X(42), G(skin), { stroke: O, sw: ow * 1.5 }));
  out.push(ell(cx + X(5), Y(150), X(66), X(56), G(skin), { stroke: O, sw: ow * 1.5 }));
  out.push(ell(cx - X(5), Y(100), X(56), X(38), G(skin)));
  out.push(segs([[P(-50, 150), P(-10, 155)], ...[0, 1, 2].flatMap((i) => { const x = -45 + i * 15, y = 150 + (i % 2) * 5; return [[P(x - 5, y - 5), P(x + 5, y + 5)], [P(x - 5, y + 5), P(x + 5, y - 5)]]; })], I.darkGrey, X(2)));
  if (rage) for (let i = 0; i < 4; i++) { const x = -40 + hr('boss', i) * 60, y = 85 + hr('boss', i + 9) * 30; out.push(line([P(x, y), P(x + 6, y + 5), P(x + 3, y + 11), P(x + 9, y + 16)], I.redDark, X(2.4), { fill: 'none' })); }
  // 褲、皮帶、前腳
  out.push(...legF(cx + X(20), st, L.pants));
  out.push(pth([['M', cx - X(48), hipY - X(8)], ['L', cx + X(58), hipY - X(8)], ['L', cx + X(60), hipY + X(14)], ['L', cx - X(46), hipY + X(14)], ['Z']], G(L.pants), { stroke: O, sw: ow }));
  out.push(pth([['M', cx - X(56), hipY - X(16)], ['L', cx + X(68), hipY - X(16)], ['L', cx + X(68), hipY - X(6)], ['L', cx - X(56), hipY - X(6)], ['Z']], I.dark, { stroke: O, sw: ow }), circ(cx - X(15), hipY - X(11), X(6), I.lightGrey, { stroke: O, sw: ow * 0.7 }));
  // 皮圍裙＋肩帶
  out.push(...limb([P(10, 122), P(38, 78)], leather, X(6), ow, O));
  out.push(pth([['M', ...P(6, 120)], ['L', ...P(62, 122)], ['Q', ...P(72, 170), cx + X(66), hipY + X(32)], ['L', cx + X(8), hipY + X(32)], ['Z']], G(leather), { stroke: O, sw: ow * 1.3, join: 'round' }));
  for (let i = 0; i < 5; i++) out.push(circ(cx + X(14 + hr('apron', i) * 45), Y(130 + hr('apron', i + 7) * 90), X(2.5 + hr('apron', i + 3) * 3), I.blood, { op: 0.75 }));
  // 頭：小、往前低垂；光頭、縫線、張嘴露牙
  const hx = cx + X(57), hy = Y(60), R = X(26);
  const Hd = (x, y) => pt(hx + X(x), hy + X(y));
  out.push(ell(hx - X(18), hy + X(26), X(16), X(14), dk(skin, 0.15), { stroke: O, sw: ow }));
  out.push(ell(hx, hy, R * 1.05, R, G(skin), { stroke: O, sw: ow * 1.5 }));
  out.push(segs([[Hd(-18, -16), Hd(4, -24)], ...[0, 1, 2].map((i) => [Hd(-14 + i * 7, -22 + i * 1.6), Hd(-12 + i * 7, -14 - i * 1.6)])], I.darkGrey, X(1.8)));
  out.push(ell(hx + X(13), hy - X(5), X(13), X(8), dk(skin, 0.45), { op: 0.4 }));
  const eyeC = stage === 'fury' ? '#ffffff' : rage ? I.yellow : I.red;
  if (dead === 2) out.push(segs([[8, -4, 6], [20, -3, 4.5]].flatMap(([x, y, r]) => [[Hd(x - r, y - r), Hd(x + r, y + r)], [Hd(x - r, y + r), Hd(x + r, y - r)]]), O, X(3)));
  else {
    if (stage === 'fury') out.push(circ(hx + X(12), hy - X(4), X(14), { rg: [[0, '#fff6c0', 0.9], [1, '#ffcc33', 0]] }));
    for (const [x, y, r] of [[8, -4, 6.5], [20, -3, 4.8]]) out.push(circ(hx + X(x), hy + X(y), X(r), eyeC, { stroke: O, sw: X(1.6) }), circ(hx + X(x + r * 0.2), hy + X(y + r * 0.1), X(r * 0.35), stage === 'fury' ? I.yellow : O), circ(hx + X(x - r * 0.3), hy + X(y - r * 0.35), X(r * 0.22), '#ffffff'));
  }
  out.push(poly([Hd(2, 10), Hd(27, 7), Hd(24, 20), Hd(6, 20)], I.mouth, { stroke: O, sw: X(2) }));
  out.push(poly([Hd(8, 10), Hd(13, 10), Hd(10.5, 15)], I.tooth), poly([Hd(17, 9), Hd(22, 8.5), Hd(19.5, 14)], I.tooth));
  // 前手＋大剁刀：手沿橢圓揮動（舉高 → 前 → 砍下 → 回；0.1 版是 4 個離散點，1.1.0 改連續相位）
  const [hdx, hdy] = dead ? [60, 60] : [90 + 10 * Math.sin(TAU * t), 112.5 - 27.5 * Math.cos(TAU * t)];
  const hX = cx + X(hdx), hY = Y(hdy);
  const C = (x, y) => pt(hX + X(x), hY + X(y));
  out.push(...limb([P(25, 95), pt((cx + X(25) + hX) / 2, (Y(95) + hY) / 2 + X(8)), pt(hX, hY)], skin, X(24), ow, O));
  out.push(...limb([C(5, 0), C(5, -22)], I.brown, X(8), ow, O));
  out.push(pth([['M', ...C(-8, -20)], ['L', ...C(40, -22)], ['L', ...C(42, -66)], ['Q', ...C(10, -72), ...C(-8, -64)], ['Z']], G(I.lightGrey), { stroke: O, sw: ow * 1.3, join: 'round' }));
  out.push(line([C(40, -24), C(41, -63)], '#ffffff', X(3), { op: 0.85 }), circ(...C(3, -55), X(4), I.darkGrey), circ(...C(25, -35), X(3), I.blood, { op: 0.8 }), circ(...C(30, -30), X(2.2), I.blood, { op: 0.8 }));
  out.push(circ(hX, hY, X(14), G(skin), { stroke: O, sw: ow }));
  // 瀕死狂怒：肩背與頭頂冒火（火舌高度與擺動依相位）
  if (stage === 'fury' && !dead) {
    const bases = [[cx - X(55), Y(85)], [cx - X(35), Y(66)], [cx - X(10), Y(60)], [cx + X(15), Y(68)], [hx - X(5), hy - X(22)], [hx + X(14), hy - X(20)]];
    bases.forEach(([x, yy], i) => {
      const h = X(28 + hr('fire', i) * 18) * (1 + 0.28 * Math.sin(TAU * t + i * 1.7)), w = X(9 + hr('fire', i + 5) * 4), sx = Math.sin(TAU * t + i) * w * 0.5;
      const fl = (s) => [['M', x - w * s, yy], ['Q', x - w * s, yy - h * s * 0.55, x + sx * s, yy - h * s], ['Q', x + w * s, yy - h * s * 0.55, x + w * s, yy], ['Z']];
      out.push(pth(fl(1), { lg: [[0, I.red], [0.6, I.orange], [1, I.yellow]], x1: 0, y1: 0, x2: 0, y2: 1 }, { stroke: dk(I.red, 0.3), sw: X(1.4), join: 'round' }), pth(fl(0.5), I.yellow));
    });
  }
  return out;
}
