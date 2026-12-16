// export_png --creature（1.8.0）：生物立繪／游動連續圖 → 透明底；蟹類預設朝上；未登錄名稱要報出來。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { checkPng, exportCreature } from '../export_png.mjs';
import { findChrome } from '../sheet.mjs';

const chrome = findChrome();
test('生物輸出：連續圖 4 格、蟹類朝上、未登錄名稱回報 fallback', { skip: chrome ? false : '找不到 headless Chromium —— 跳過（不是通過）' }, () => {
  const dir = mkdtempSync(path.join(tmpdir(), 'svga-cr-'));
  const s = exportCreature({ name: 'NEMO', out: path.join(dir, 's.png'), length: 80, strip: true, chrome });
  assert.equal(s.frames, 4); assert.equal(s.facing, 'right'); assert.equal(s.fallback, false);
  assert.deepEqual(checkPng({ ...s, ink: s.ink * 2 }), []);
  const one = exportCreature({ name: 'NEMO', out: path.join(dir, 'o.png'), length: 80, chrome });
  assert.ok(s.w > one.w * 3, '連續圖要比立繪寬 3 倍以上');
  assert.equal(exportCreature({ name: 'BOMB_CRAB', out: path.join(dir, 'c.png'), length: 80, chrome }).facing, 'up');
  assert.equal(exportCreature({ name: 'NOT_A_FISH', out: path.join(dir, 'x.png'), length: 80, chrome }).fallback, true);
});
