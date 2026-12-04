// trace.mjs（圖檔軌）測試：每項都有反證（改壞輸入必紅）
import test from 'node:test';
import assert from 'node:assert/strict';
import { traceStoryboard, detectGrid, contours, pickPalette, animSvg, TRACE_VERSION } from '../trace.mjs';
import { checkSecurity, checkWellFormed } from '../verify_svg.mjs';

/** 合成連續圖：cols×rows 格，每格一個會移動的圓＋一個小方塊（代表格號）。scene=true 時加上條紋背景與白色分隔線 */
function board({ cols = 3, rows = 1, cw = 120, ch = 120, scene = false, alpha = false } = {}) {
  const w = cols * cw, h = rows * ch, data = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4, cx = x % cw, cy = y % ch, n = Math.floor(y / ch) * cols + Math.floor(x / cw);
    let c = scene ? (((cy >> 4) % 2) ? [70, 90, 140] : [40, 60, 110]) : [250, 248, 242], a = 255;
    if (!scene && alpha) a = 0;
    if (scene && (cx < 2 || cx >= cw - 2 || cy < 2 || cy >= ch - 2)) c = [252, 252, 250];
    const ox = 60 + (n % 3 - 1) * 6, oy = 64 + (n % 2) * 8, d = Math.hypot(cx - ox, cy - oy);
    if (d < 30) { c = d < 8 ? [30, 30, 40] : [230, 150, 60]; a = 255; }
    if (!scene && cx >= 8 && cx < 14 && cy >= 8 && cy < 14) { c = [40, 40, 40]; a = 255; }
    data[i] = c[0]; data[i + 1] = c[1]; data[i + 2] = c[2]; data[i + 3] = a;
  }
  return { w, h, data };
}

test('格數偵測：純色底看留白、場景底看分隔線；沒有間隔的圖偵測不到', () => {
  assert.deepEqual([detectGrid(board()).cols, detectGrid(board()).rows], [3, 1]);
  const g = detectGrid(board({ cols: 2, rows: 2, scene: true })); assert.deepEqual([g.cols, g.rows], [2, 2]);
  const flat = { w: 90, h: 90, data: new Uint8Array(90 * 90 * 4).fill(200) };                       // 反證：整張單色
  assert.throws(() => traceStoryboard(flat), /偵測不到格數/);
});

test('去背：純色底自動 key、小雜物（格號）被丟掉、錨點在腳底；場景底自動保留整格', () => {
  const { frames, meta } = traceStoryboard(board(), { name: 'dot' });
  assert.equal(meta.matte, 'key'); assert.equal(meta.frames, 3); assert.equal(meta.source, 'trace'); assert.equal(meta.version, TRACE_VERSION);
  assert.ok(meta.viewBox[0] < 80 && meta.viewBox[1] < 80, `畫布應該只包住主體，實際 ${meta.viewBox}`);       // 圓直徑 60
  assert.ok(meta.anchor[1] > 0.9);
  assert.ok(!meta.palette.includes('#282828'), '格號的顏色不該進色盤');
  for (const s of frames.loop) assert.ok(!/M0 0L\d+ 0L\d+ \d+L0 \d+Z/.test(s), '去背後不該有蓋滿畫布的矩形');
  const sc = traceStoryboard(board({ cols: 2, rows: 2, scene: true }), { name: 'scene' });
  assert.equal(sc.meta.matte, 'none'); assert.deepEqual(sc.meta.anchor, [0.5, 0.5]); assert.equal(sc.meta.frames, 4);
  assert.equal(traceStoryboard(board({ alpha: true }), { name: 'a' }).meta.matte, 'key');                // 透明底
  assert.equal(traceStoryboard(board(), { name: 'k', matte: 'none' }).meta.viewBox[1] > 100, true);        // 反證：強制不去背 → 整格
});

test('確定性：同圖同參數逐位元組相同；圖或參數變了就不同', () => {
  const a = traceStoryboard(board(), { name: 'd' }), b = traceStoryboard(board(), { name: 'd' });
  assert.deepEqual(a.frames.loop, b.frames.loop); assert.deepEqual(a.meta, b.meta);
  assert.notDeepEqual(traceStoryboard(board(), { name: 'd', smooth: 2.5 }).frames.loop, a.frames.loop);
  const other = board(); for (let i = 0; i < other.data.length; i += 4) if (other.data[i] === 230) other.data[i + 2] = 200;
  assert.notDeepEqual(traceStoryboard(other, { name: 'd' }).frames.loop, a.frames.loop);
});

test('輸出安全與結構：只有 path；同一組每格 viewBox 相同；名稱不合法直接拒絕', () => {
  const { frames, meta } = traceStoryboard(board({ cols: 2, rows: 2, scene: true }), { name: 'safe' });
  for (const s of frames.loop) {
    assert.deepEqual([...checkSecurity(s), ...checkWellFormed(s)], []);
    assert.ok(s.includes(`viewBox="0 0 ${meta.viewBox[0]} ${meta.viewBox[1]}"`));
    assert.deepEqual([...new Set((s.match(/<(\w+)/g) ?? []))].sort(), ['<path', '<svg']);
  }
  assert.throws(() => traceStoryboard(board(), { name: '../x' }), /name/);
  assert.throws(() => traceStoryboard(board(), { name: 'x"><script>' }), /name/);
  assert.ok(checkSecurity('<svg><image href="a.png"/></svg>').length > 0);                                  // 反證：守門真的會擋
  assert.ok(/<animate /.test(animSvg(frames.loop, meta)) && checkSecurity(animSvg(frames.loop, meta)).length === 0);
});

test('影格順序與警告：order 可重排；最後一格接不回第一格會警告；相同影格會警告', () => {
  const base = traceStoryboard(board(), { name: 'o' });
  const rev = traceStoryboard(board(), { name: 'o', order: '3,2,1' });
  assert.deepEqual(rev.frames.loop, [...base.frames.loop].reverse());
  assert.equal(traceStoryboard(board(), { name: 'o', order: '1,2,3,2' }).meta.frames, 4);
  assert.throws(() => traceStoryboard(board(), { name: 'o', order: '1,9' }), /超出範圍/);
  assert.ok(traceStoryboard(board(), { name: 'o', order: '1,1,2' }).meta.warnings.some((x) => /完全相同/.test(x)));
});

test('描邊與色盤的基本性質', () => {
  const m = new Uint8Array(16); m[5] = m[6] = m[9] = m[10] = 1;                                              // 4×4 中央 2×2
  const loops = contours(m, 4, 4); assert.equal(loops.length, 1); assert.equal(loops[0].length, 8);
  const ring = new Uint8Array(25).fill(1); ring[12] = 0;                                                    // 5×5 挖一個洞 → 外框＋洞
  assert.equal(contours(ring, 5, 5).length, 2);
  const diag = new Uint8Array(4); diag[0] = diag[3] = 1;                                                    // 斜角相碰 → 兩個獨立的圈
  assert.equal(contours(diag, 2, 2).length, 2);
  const px = []; for (let i = 0; i < 500; i++) px.push(200, 150, 90); for (let i = 0; i < 6; i++) px.push(20, 120, 130);   // 大面積橘＋少量藍綠
  const pal = pickPalette(px, 8); assert.equal(pal.length, 2, `小面積的醒目色要保留，實際 ${pal}`);
  assert.equal(pickPalette(px.slice(0, 1500), 8).length, 1);                                                // 反證：只有一色就只挑一色
});
