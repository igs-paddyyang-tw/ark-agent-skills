// export_png.mjs（1.7.0）：gamekit → 透明底 PNG；反證：pad 0 讓主體貼邊必紅、沒有透明通道必紅。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { checkPng, exportPng } from '../export_png.mjs';
import { findChrome } from '../sheet.mjs';

const chrome = findChrome();

test('驗收規則（不需瀏覽器）', () => {
  assert.deepEqual(checkPng({ bpp: 4, ink: 0.3, edge: 0 }), []);
  assert.match(checkPng({ bpp: 3, ink: 0.3, edge: 0 })[0], /透明通道/);
  assert.match(checkPng({ bpp: 4, ink: 0.001, edge: 0 })[0], /沒畫出來/);
  assert.match(checkPng({ bpp: 4, ink: 0.3, edge: 5 })[0], /--pad/);
});

test('實際輸出：透明底、主體有畫、四邊留白；pad 0 的符號框必貼邊', { skip: chrome ? false : '找不到 headless Chromium —— 跳過（不是通過）' }, () => {
  const dir = mkdtempSync(path.join(tmpdir(), 'svga-png-t-'));
  const r = exportPng({ kind: 'icon', spec: { name: 'yuanbao' }, out: path.join(dir, 'y.png'), size: 128, chrome });
  assert.equal(r.bpp, 4); assert.equal(r.w, 128 + 2 * Math.round(128 * 0.12));
  assert.deepEqual(checkPng(r), []);
  const tight = exportPng({ kind: 'frame', spec: {}, out: path.join(dir, 'f.png'), size: 128, pad: 0, chrome });   // 符號框畫滿整格
  assert.ok(checkPng(tight).some((m) => m.includes('--pad')), '貼邊要紅');
});
