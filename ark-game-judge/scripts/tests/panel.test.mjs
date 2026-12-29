// 回歸：兩套範例從開場範本跑到出報告；壞資料要被擋。跑法：node --test ark-game-judge/scripts/tests/panel.test.mjs（零相依）
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), cli = path.join(root, 'scripts/panel.mjs');
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
const run = (...a) => { try { return { code: 0, out: execFileSync(process.execPath, [cli, ...a], { encoding: 'utf8', stdio: 'pipe' }) }; } catch (e) { return { code: e.status, out: `${e.stdout}${e.stderr}` }; } };
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'ark-judge-'));
const edit = (f, fn) => { const o = JSON.parse(fs.readFileSync(f, 'utf8')); fn(o); fs.writeFileSync(f, JSON.stringify(o)); };
/** 範例＋1×1 的假圖：圖不進技能包，只驗流程 */
function sample(kind) {
  const d = tmp(); fs.cpSync(path.join(root, 'examples', kind, 'sample'), d, { recursive: true }); fs.mkdirSync(path.join(d, 'img'));
  for (const f of Object.keys(JSON.parse(fs.readFileSync(path.join(d, 'panel.json'), 'utf8')).images)) fs.writeFileSync(path.join(d, 'img', f), PNG);
  return d;
}

for (const kind of ['bingo', 'mini-game']) {
  test(`${kind}：範本開得起來，沒填完不准開評`, () => {
    const d = path.join(tmp(), 'x'); assert.equal(run('new', d, kind).code, 0);
    const p = JSON.parse(fs.readFileSync(path.join(d, 'panel.json'), 'utf8')); assert.ok(p.decided.length >= 4);
    const c = run('check', d); assert.equal(c.code, 1); assert.match(c.out, /game 還沒填/); assert.match(c.out, /沒有圖/);
  });
  test(`${kind}：範例從開評前檢查一路到報告`, () => {
    const d = sample(kind);
    assert.equal(run('check', d).code, 0, run('check', d).out);
    const one = run('prompt', d, '1'); assert.equal(one.code, 0, one.out); assert.equal((one.out.match(/【Claude/g) ?? []).length, 3);
    for (const r of ['junior', 'senior', 'art']) {
      const q = fs.readFileSync(path.join(d, 'prompts', `claude-${r}-1.md`), 'utf8');
      assert.ok(!q.includes('{{'), '題目還有沒填的空格'); assert.ok(!q.includes('量到的事實'), '第一輪不可以給數據');
    }
    const i = run('issues', d); assert.equal(i.code, 0, i.out);
    for (const j of ['merge', 'facts', 'plan', 'doubt']) assert.equal(run('prompt', d, j).code, 0, j);
    const t = run('tally', d); assert.match(t.out, /看得懂/);
    assert.equal(run('report', d).code, 0);
    const h = fs.readFileSync(path.join(d, 'report.html'), 'utf8'); assert.match(h, /修正計畫/); assert.match(h, /AI 扮演/); assert.ok(!/(src|href)="https?:/.test(h), '報告不可以有外部請求');
  });
}

test('不認得的類型要講清楚有哪些；不給類型就用空白範本', () => {
  const bad = run('new', path.join(tmp(), 'x'), 'slot'); assert.equal(bad.code, 1); assert.match(bad.out, /bingo/); assert.match(bad.out, /mini-game/);
  const d = path.join(tmp(), 'y'); assert.equal(run('new', d).code, 0); assert.ok(fs.existsSync(path.join(d, 'panel.json')));
});
test('引文不是原文、漏掉一條、同一位算兩次，都要被擋', () => {
  let d = sample('bingo'); edit(path.join(d, 'out/issues.json'), (o) => { o.issues[0].sayers[0].quote = '這句話他沒有說過啦'; }); assert.match(run('issues', d).out, /引文不是原文/);
  d = sample('bingo'); edit(path.join(d, 'out/issues.json'), (o) => { o.issues.pop(); }); assert.match(run('issues', d).out, /漏掉/); assert.equal(run('report', d).code, 1);
  d = sample('bingo'); edit(path.join(d, 'out/issues.json'), (o) => { o.issues[0].sayers.push({ ...o.issues[0].sayers[0] }); }); assert.match(run('issues', d).out, /算了兩次/);
});
test('沒有負責人同意就不能叫外部模型；會外流的字要被擋', () => {
  const d = sample('mini-game'); const g = run('gpt', d, '1'); assert.equal(g.code, 1); assert.match(g.out, /先問負責人/);
  edit(path.join(d, 'panel.json'), (o) => { o.background += ' http://10.0.0.1/x'; }); const c = run('check', d); assert.equal(c.code, 1); assert.match(c.out, /IP 位址/);
});
