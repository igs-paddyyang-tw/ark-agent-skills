// 1.0.0 輸出快照（1.1.0 起：新增體型只增不改 —— 舊物種與 gamekit 的 SVG 必須逐位元組不變）。
// 每個物種／kind 一個 sha256：涵蓋 5 種變體組合 × 兩種朝向 × texture／flat 的全部格（只比 SVG，不比 meta —— meta.version 會升）。
import { createHash } from 'node:crypto';
import { creature } from '../svg_anim.mjs';
import { asset, SAMPLES, THEMES } from '../gamekit.mjs';
import { ICON_ADDED } from '../kit/slot.mjs';

const VARIANTS = [[], ['gold'], ['boss'], ['twister'], ['glow']];
const sha = (x) => createHash('sha256').update(JSON.stringify(x)).digest('hex').slice(0, 16);

export function creatureHash(name) {
  const all = [];
  for (const variants of VARIANTS) for (const facing of ['up', 'right']) for (const profile of ['texture', 'flat']) {
    all.push(creature({ name, length: 104, variants, facing, profile }).frames);
  }
  return sha(all);
}

export function kitHash(kind) {
  const all = [];
  // 1.2.0 起新增的圖示不進 1.0.0 快照（只增不改：舊的樣本仍要逐位元組相同）
  (SAMPLES[kind] ?? []).filter((spec) => !(kind === 'icon' && ICON_ADDED[spec.name])).forEach((spec) => {
    for (const theme of Object.keys(THEMES)) for (const profile of ['texture', 'flat']) {
      const out = asset(kind, { ...spec, theme, profile });
      all.push(out.frames ?? out.svg);
    }
  });
  return sha(all);
}

export function snapshot(names, kinds) {
  return {
    creatures: Object.fromEntries(names.map((n) => [n, creatureHash(n)])),
    gamekit: Object.fromEntries(kinds.map((k) => [k, kitHash(k)])),
  };
}
