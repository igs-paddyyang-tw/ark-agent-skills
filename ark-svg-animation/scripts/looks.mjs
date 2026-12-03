// looks.mjs —— 外部外觀表轉接器（1.1.0）：像素版外觀表（色盤索引）→ humanoid 的 look（#hex）。
//
// 為什麼不在技能裡放一份外觀表：外觀（膚色、衣著、帽子、配件、體格）屬於各遊戲，像素版產生器已經有一份；
// 技能再抄一份就會兩邊漂移。所以技能只登錄「名字 → 體型＋ref」，外觀在呼叫時由使用方的表經本轉接器帶進來：
//
//   import { looksFromPixelTable } from './looks.mjs';
//   const looks = looksFromPixelTable(globalThis.ZombieGen);          // 瀏覽器：像素版 <script> 已載入
//   const looks = looksFromPixelTable(await loadPixelTable(path));    // node：vm 執行像素版檔案（不寫全域）
//   creature({ name: 'ZOMBIE_201', looks });                          // ref 201 → 外觀
//
// 像素表格式（ark-pixel-animation 風格、以 aidev zombiegen.js 為準）：
//   { ZOMBIE_PAL: ['#rrggbb'…]（0＝透明）, ZOMBIES: [{ type, name, cls, skin, shirt, pants, …色盤索引／布林／字串 }], BOSS: { type, name, cls: 'boss' }, SIZES: { cls: { w, h } } }
// 色盤欄位一律轉色碼；布林與字串欄位（pose、build、special、child、hunch、mop、cane、cleaver、mutant、tank、dress）原樣帶過；
// cls → box（SIZES 的像素格）。屍王與道具顏色取色盤的固定索引（BOSS_PAL／INK_PAL），像素版色盤「只往後加」，索引不會移位。

const COLOR_KEYS = ['skin', 'shirt', 'pants', 'hair', 'band', 'stripe', 'stripes', 'camo', 'vest', 'tie', 'collar', 'apron', 'armor', 'belt', 'backpack'];
const PASS_KEYS = ['pose', 'build', 'special', 'child', 'hunch', 'mop', 'cane', 'cleaver', 'mutant', 'tank', 'dress'];
/** 道具配色 ← 像素色盤索引（zombiegen.js：OUT 1、BLACK 3、RED 4、BLOOD 5、ORANGE 6、YELLOW 7、GREEN 9、BROWN 17、DBROWN 18、BLUE 20、CYAN 21、PINK 23、TAN 24、LGREY 25、GREY 26、DGREY 27、GOLD 28） */
export const INK_PAL = { outline: 1, dark: 3, red: 4, redDark: 5, orange: 6, yellow: 7, green: 9, brown: 17, darkBrown: 18, blue: 20, cyan: 21, pink: 23, tan: 24, lightGrey: 25, grey: 26, darkGrey: 27, gold: 28 };
/** 屍王配色 ← 像素色盤索引（ROT 38、RAGE 39、LEATHER 40、SHADE 37、BLOOD 5、DBROWN 18） */
export const BOSS_PAL = { skin: 38, rageSkin: 39, leather: 40, shade: 37, rageShade: 5, pants: 18 };

/** 像素外觀表 → { [ref]: look }；欄位缺漏或色盤索引越界 → 丟錯（寧可擋下，不要畫出錯色） */
export function looksFromPixelTable(table) {
  const pal = table?.ZOMBIE_PAL, list = table?.ZOMBIES;
  if (!Array.isArray(pal) || !Array.isArray(list)) throw new Error('looksFromPixelTable：需要 { ZOMBIE_PAL, ZOMBIES }（像素版外觀表）');
  const hex = (i, where) => {
    if (i === undefined || i === null || i === 0) return undefined;
    const c = pal[i];
    if (typeof c !== 'string' || !/^#[0-9a-f]{6}$/i.test(c)) throw new Error(`looksFromPixelTable：${where} 的色盤索引 ${i} 不存在`);
    return c.toLowerCase();
  };
  const ink = {};
  for (const [k, i] of Object.entries(INK_PAL)) if (pal[i]) ink[k] = hex(i, `ink.${k}`);
  const box = (cls) => { const s = table.SIZES?.[cls]; return s ? [s.w, s.h] : undefined; };
  const out = {};
  for (const z of list) {
    const where = `${z.type}（${z.name}）`;
    const look = { seed: z.name, cls: z.cls, box: box(z.cls), ink };
    for (const k of COLOR_KEYS) { const c = hex(z[k], `${where}.${k}`); if (c) look[k] = c; }
    for (const k of PASS_KEYS) if (z[k] !== undefined) look[k] = z[k];
    if (z.hat) look.hat = { kind: z.hat.kind, color: hex(z.hat.color, `${where}.hat.color`), ...(z.hat.badge ? { badge: hex(z.hat.badge, `${where}.hat.badge`) } : {}), ...(z.hat.band ? { band: hex(z.hat.band, `${where}.hat.band`) } : {}) };
    if (!look.skin || !look.shirt || !look.pants) throw new Error(`looksFromPixelTable：${where} 缺 skin／shirt／pants`);
    out[z.type] = look;
  }
  if (table.BOSS) {
    const b = table.BOSS, look = { seed: b.name, form: 'boss', cls: b.cls, box: box(b.cls), ink };
    for (const [k, i] of Object.entries(BOSS_PAL)) if (pal[i]) look[k] = hex(i, `BOSS.${k}`);
    out[b.type] = look;
  }
  return out;
}

/** node 專用：用 vm 執行像素版產生器（IIFE 掛在 globalThis 上的那種），回傳它掛出的表；不污染本程序的全域 */
export async function loadPixelTable(file, globalName = 'ZombieGen') {
  const { readFileSync } = await import('node:fs');
  const vm = await import('node:vm');
  const sb = {};
  vm.createContext(sb);
  vm.runInContext(readFileSync(file, 'utf8'), sb, { filename: file });
  if (!sb[globalName]) throw new Error(`loadPixelTable：${file} 沒有掛出 ${globalName}`);
  return sb[globalName];
}
