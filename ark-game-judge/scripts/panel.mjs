#!/usr/bin/env node
// 遊戲畫面評審團（ark-game-judge）的指令列。零相依，Node 18 以上。
// 原作 guanwenwang 1.0.0；改版：評審預設只有 Claude 三位、GPT 要先記下負責人同意、報告樣式；1.2.0 起題目原文移到 references、依遊戲類型開場。拍圖由各專案自己的腳本負責
// 題目原文都在 ../references/question-bank.md 的 ```text 區塊；這支程式只負責填空、叫 GPT、數票、排盲評、出報告。
//
//   node panel.mjs new    <資料夾> [bingo|mini-game]                建資料夾與 panel.json（有給類型就帶入 examples/<類型>/panel.template.json）
//   node panel.mjs check  <資料夾>                                  開評前檢查：圖、說明、題目、不該外流的字
//   node panel.mjs prompt <資料夾> <1|2|blind>                      出每位評審的題目，印出 Claude 三位的派工指示
//   node panel.mjs prompt <資料夾> <merge|facts|plan|doubt>         出整理、查證、計畫、挑毛病的題目
//   node panel.mjs gpt    <資料夾> <1|2|blind> [junior senior art]  叫 Codex CLI 跑 GPT 三位（同時跑，失敗重試一次）
//   node panel.mjs tally  <資料夾>                                  平均分、上市水準、表態、票數、盲評結果
//   node panel.mjs issues <資料夾>                                  檢查合併後的問題清單：人名、條號、引文、有沒有漏
//   node panel.mjs blind  <資料夾>                                  把 old/、new/ 排成甲乙兩組
//   node panel.mjs report <資料夾>                                  出一頁報告 report.html
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const [cmd, dirArg, ...rest] = process.argv.slice(2);
const die = (s) => { console.error('✗ ' + s); process.exit(1); };
if (!cmd || !dirArg) die('用法：node panel.mjs new|check|prompt|gpt|tally|issues|blind|report <資料夾> …（說明見 SKILL.md）');

const D = path.resolve(dirArg);
const at = (...p) => path.join(D, ...p);
const has = (...p) => fs.existsSync(at(...p));
const read = (...p) => fs.readFileSync(at(...p), 'utf8');
const json = (...p) => { try { return JSON.parse(read(...p)); } catch (e) { return die(`${path.join(...p)} 讀不到或格式不對：${e.message}`); } };
const put = (f, s) => { fs.mkdirSync(path.dirname(at(f)), { recursive: true }); fs.writeFileSync(at(f), s); };
const pics = (d) => (has(d) ? fs.readdirSync(at(d)).filter((f) => /\.(png|jpe?g|webp)$/i.test(f)).sort() : []);

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const BANK = fs.readFileSync(path.join(ROOT, 'references', 'question-bank.md'), 'utf8').replace(/\r\n/g, '\n');
const block = (name) => BANK.match(new RegExp('^```\\w+ ' + name.replace('.', '\\.') + '\\n([\\s\\S]*?)^```', 'm'))?.[1].trim() ?? die(`question-bank.md 裡找不到題目區塊「${name}」`);
const fill = (s, v) => s.replace(/\{\{(\w+)\}\}/g, (_, k) => v[k] ?? die(`題目裡的 {{${k}}} 沒有值`));

const ROLES = ['junior', 'senior', 'art'];
const P = cmd === 'new' ? null : json('panel.json');
const JUDGES = ['claude', ...(P?.gpt_ok ? ['gpt'] : [])].flatMap((m) => ROLES.map((r) => `${m}-${r}`));
const roleOf = (j) => j.split('-')[1];
const kindOf = (j) => (roleOf(j) === 'art' ? 'art' : 'player');
const nameOf = (j) => ({ claude: 'Claude', gpt: 'GPT' })[j.split('-')[0]] + ' ' + { junior: '資淺玩家', senior: '資深玩家', art: '美術顧問' }[roleOf(j)];
const PLAYER = { look: '好看', clear: '看得懂', comfy: '舒服', again: '想再玩', bigwin: '大獎爽度' };
const ART = { composition: '構圖與主次', light: '光影與材質', color: '色彩', type: '字與數字', motion: '演出與節奏' };
const BLIND = { first: '第一眼', board: '盤面好認', stage: '換階段有感', bigwin: '大獎爽度', texture: '質感', again: '想玩' };
const ROUNDS = ['1', '2', 'blind'];

const answer = (j, round) => (has('out', `${j}-${round}.json`) ? json('out', `${j}-${round}.json`) : null);
const avg = (l) => (l.length ? l.reduce((a, b) => a + b, 0) / l.length : NaN);
const f1 = (v) => (Number.isFinite(v) ? v.toFixed(1) : '—');
const lines = (l, f = (s) => `- ${s}`) => (l?.length ? l.map(f).join('\n') : '（沒有）');

// ── 答案格式。Codex 的 --output-schema 規定每個欄位都要 required、不能有多的欄位 ──
const S = (p) => ({ type: 'object', additionalProperties: false, required: Object.keys(p), properties: p });
const str = { type: 'string' }, num = { type: 'number' }, int = { type: 'integer' };
const arr = (items) => ({ type: 'array', items });
const oneOf = (...v) => ({ type: 'string', enum: v });
const each = (keys, v) => S(Object.fromEntries(keys.map((k) => [k, v])));

function schema(round, kind) {
  const score = S({ score: num, why: str }), refs = P.refs.map((r) => r.id), art = kind === 'art';
  if (round === '1') {
    const base = {
      one_line: str, first_look: arr(str), story: str,
      problems: arr(S({ title: str, images: arr(str), where: str, why: str, fix: str, severity: oneOf('高', '中', '低') })),
      keep: arr(str), big_change: str, scores: each(Object.keys(art ? ART : PLAYER), score),
    };
    return S(art ? { ...base, market: each(['ours', ...refs], score) } : base);
  }
  if (round === '2') {
    const base = {
      points: arr(S({ no: int, stance: oneOf('同意', '部分同意', '不同意', '看不出來'), why: str, how: str })),
      votes: arr(S({ id: str, pick: str, why: str })), missing: str,
    };
    return S(art ? { ...base, specs: arr(S({ id: str, spec: str })), layout: arr(S({ screen: str, item: str, x: num, y: num, w: num, h: num, note: str })) } : base);
  }
  const marks = each(Object.keys(BLIND), num);
  const base = { pick: oneOf('甲', '乙', '一樣'), why: str, a: marks, b: marks, a_problems: arr(str), b_problems: arr(str), lost: str };
  return S(art ? { ...base, market: each(['a', 'b', ...refs], num) } : base);
}

// ── 出題 ──
const points = () => lines(P.points, (s, i) => `${i + 1}. ${s}`);
const listed = (j, round) => pics('img').filter((f) => round !== 'blind' || (kindOf(j) === 'art' && f.startsWith('ref-'))); // 盲評只有美術顧問要看參考機台
const imagesOf = (j, round) => [...(round === 'blind' ? pics(path.join('blind', j)).map((f) => at('blind', j, f)) : []), ...listed(j, round).map((f) => at('img', f))];

function question(j, round) {
  const role = roleOf(j), kind = kindOf(j);
  const refs = P.refs.map((r) => `「${r.name}」（${r.id}）`).join('、') || '（這次沒有參考機台）';
  const who = fill(block(`role-${role}`), { genre: P.genre, senior: P.senior });
  const know = role !== 'junior' && has('KNOWLEDGE.md') ? `## 你本來就知道的事（公司掛測筆記整理，是事實，不是對這款的評語）\n${read('KNOWLEDGE.md').trim()}` : '';
  const list = listed(j, round);
  const images = list.length ? `## ${round === 'blind' ? '參考機台的圖' : '圖片清單（檔名開頭的數字就是編號，回答時寫編號）'}\n${list.map((f) => `- ${f}：${P.images[f] ?? die(`panel.json 的 images 少了 ${f}`)}`).join('\n')}` : '';
  const ignore = P.ignore ? `不用評的東西：${P.ignore}` : '';
  const body = {
    1: () => [block('round1'), fill(block(`scores-${kind}`), { refs }), images, ignore],
    2: () => [
      fill(block('round2'), {
        background: P.background, facts: lines(P.facts), points: points(), npoints: P.points.length,
        votes: lines(P.votes, (v) => `- ${v.id} ${v.q}：${v.options.join('／')}`), nvotes: P.votes.length,
      }),
      kind === 'art' ? fill(block('round2-art'), { specs: lines(P.specs, (s) => `- ${s.id}：${s.ask}`) }) : '',
      images, ignore, `## 你的第一輪意見\n${read('out', `${j}-1.json`).trim()}`,
    ],
    blind: () => [fill(block(`blind-${kind}`), { refs }), `## 這款是什麼\n${P.background}`, images, ignore],
  }[round]();
  return [who, know, ...body, `## 交答案\n只輸出一個 JSON 物件，欄位照 schema-${round}-${kind}.json，不要加說明文字。`].filter(Boolean).join('\n\n') + '\n';
}

function writeQuestions(round) {
  for (const kind of ['player', 'art']) put(`prompts/schema-${round}-${kind}.json`, JSON.stringify(schema(round, kind), null, 1));
  return JUDGES.filter((j) => {
    if (round === '2' && !answer(j, '1')) { console.log(`△ ${nameOf(j)} 還沒有第一輪答案，先不出第二輪的題目`); return false; }
    put(`prompts/${j}-${round}.md`, question(j, round));
    return true;
  });
}

function writeJob(job) {
  const answers = (round) => JUDGES.filter((j) => answer(j, round)).map((j) => at('out', `${j}-${round}.json`)).join('\n');
  const T = () => { const t = tally(); return JSON.stringify({ 玩家平均: t.player, 美術: t.art, 上市水準: t.market, 表態: t.points, 投票: t.votes }); };
  const issues = () => { const e = issueErrors(); if (e.length) die('問題清單還沒過檢查，先跑 issues：' + e[0]); return JSON.stringify(ranked().map(({ title, plain, severity, points: p, n, sayers }) => ({ title, plain, severity, points: p, n, who: sayers.map((s) => s.judge) }))); };
  const text = {
    merge: () => fill(block('merge'), { files: answers('1'), out: at('out', 'issues.json'), points: points() }),
    facts: () => fill(block('facts'), { source: P.source, img: at('img'), claims: lines(P.claims, (s, i) => `${i + 1}. ${s}`), out: at('out', 'facts.json') }),
    plan: () => fill(block('plan'), {
      issues: issues(), checked: has('out', 'facts.json') ? JSON.stringify(json('out', 'facts.json').facts) : '（這次沒有查證）', tally: T(),
      files2: answers('2'), facts: lines(P.facts), points: points(), decided: lines(P.decided), out: at('out', 'plan.json'),
    }),
    doubt: () => fill(block('doubt'), { plan: at('out', 'plan.json'), issues: issues(), tally: T(), points: points(), decided: lines(P.decided), files2: answers('2'), out: at('out', 'doubt.json') }),
  }[job]();
  put(`prompts/${job}.md`, text + '\n');
  console.log(`題目：${at('prompts', job + '.md')}\n開一個全新的子代理，叫它讀這份檔照做。${job === 'merge' ? `做完跑 issues ${dirArg} 檢查。` : ''}${job === 'doubt' ? '挑出的毛病請 PM 逐條處理，整份改好存回 out/plan.json。' : ''}`);
}

// ── 叫 GPT（Codex CLI）：每位一個自己的空資料夾、唯讀、不留工作階段 ──
function askGpt(j, round) {
  return new Promise((done) => {
    const cwd = at('gpt', `${j}-${round}`), tmp = path.join(cwd, 'answer.json'), files = imagesOf(j, round);
    fs.mkdirSync(cwd, { recursive: true });
    fs.rmSync(tmp, { force: true });
    const q = (s) => (/[\s&()]/.test(s) ? `"${s}"` : s);
    const args = ['exec', '-s', 'read-only', '--ephemeral', '--skip-git-repo-check', '-c', `model_reasoning_effort=${P.effort ?? 'high'}`, '-C', q(cwd),
      ...files.flatMap((f) => ['-i', q(f)]), '--output-schema', q(at('prompts', `schema-${round}-${kindOf(j)}.json`)), '-o', q(tmp), '-'];
    const t0 = Date.now(), p = spawn(['codex', ...args].join(' '), { shell: true, windowsHide: true });
    const timer = setTimeout(() => p.kill(), 420000);
    let log = '';
    p.stdout.on('data', (d) => (log += d));
    p.stderr.on('data', (d) => (log += d));
    p.on('error', (e) => (log += e.message));
    p.stdin.on('error', () => {});
    p.stdin.end(`${read('prompts', `${j}-${round}.md`)}\n圖片已依序附上：${files.map((f) => path.basename(f)).join('、')}。只看附上的圖，不要讀其他檔案、不要上網。\n`);
    p.on('close', () => {
      clearTimeout(timer);
      fs.writeFileSync(path.join(cwd, 'run.log'), log);
      let ok = false;
      try { JSON.parse(fs.readFileSync(tmp, 'utf8')); fs.mkdirSync(at('out'), { recursive: true }); fs.copyFileSync(tmp, at('out', `${j}-${round}.json`)); ok = true; } catch { /* 沒有合格的答案 */ }
      console.log(`${nameOf(j)}　${round === 'blind' ? '盲評' : `第 ${round} 輪`}：${ok ? '有答案' : `沒有答案，看 ${path.join(cwd, 'run.log')}`}（${Math.round((Date.now() - t0) / 1000)} 秒）`);
      done(ok);
    });
  });
}

// ── 數票 ──
function tally() {
  const T = { missing: [], player: {}, art: {}, market: {}, points: [], votes: [], blind: null };
  const got = (round, f = () => true) => JUDGES.filter((j) => f(j) && answer(j, round));
  for (const round of ['1', '2']) for (const j of JUDGES) if (!answer(j, round)) T.missing.push(`${nameOf(j)}第 ${round} 輪`);
  const players = got('1', (j) => kindOf(j) === 'player'), artists = got('1', (j) => kindOf(j) === 'art');
  for (const [k, name] of Object.entries(PLAYER)) { const l = players.map((j) => answer(j, '1').scores[k].score); T.player[k] = { name, each: l, avg: avg(l) }; }
  for (const [k, name] of Object.entries(ART)) T.art[k] = { name, each: artists.map((j) => answer(j, '1').scores[k].score) };
  for (const r of [{ id: 'ours', name: '我們' }, ...P.refs]) T.market[r.id] = { name: r.name, each: artists.map((j) => answer(j, '1').market[r.id].score) };
  const two = got('2');
  P.points.forEach((text, i) => T.points.push({ no: i + 1, text, stance: Object.fromEntries(two.map((j) => [j, answer(j, '2').points.find((p) => p.no === i + 1)?.stance ?? '沒答'])) }));
  for (const v of P.votes) {
    const by = {};
    for (const j of two) (by[(answer(j, '2').votes.find((x) => x.id === v.id)?.pick ?? '沒答').trim().slice(0, 1)] ??= []).push(j);
    T.votes.push({ id: v.id, q: v.q, options: v.options, by });
  }
  const b = has('out', 'blind-key.json') ? got('blind') : [];
  if (b.length) {
    const key = json('out', 'blind-key.json'), side = (j, w) => ((key[j].new === '甲') === (w === 'new') ? 'a' : 'b');
    const B = { n: b.length, new: 0, old: 0, same: 0, who: {}, scores: {}, market: {} };
    for (const j of b) {
      const a = answer(j, 'blind'), pick = a.pick === '一樣' ? 'same' : a.pick === key[j].new ? 'new' : 'old';
      B[pick]++;
      B.who[j] = { pick, why: a.why, still: a[side(j, 'new') + '_problems'], lost: a.lost };
      if (kindOf(j) === 'art') for (const [k, v] of [['new', a.market[side(j, 'new')]], ['old', a.market[side(j, 'old')]], ...P.refs.map((r) => [r.id, a.market[r.id]])]) (B.market[k] ??= []).push(v);
    }
    for (const [k, name] of Object.entries(BLIND)) B.scores[k] = { name, old: avg(b.map((j) => answer(j, 'blind')[side(j, 'old')][k])), new: avg(b.map((j) => answer(j, 'blind')[side(j, 'new')][k])) };
    T.blind = B;
  }
  return T;
}

function printTally(T) {
  const say = (...s) => console.log(...s);
  if (T.missing.length) say('△ 還缺：' + T.missing.join('、'));
  say('\n玩家平均（滿分 10）'); for (const v of Object.values(T.player)) say(`  ${v.name}　${f1(v.avg)}　（${v.each.join('、')}）`);
  say('美術顧問（各一欄）'); for (const v of Object.values(T.art)) say(`  ${v.name}　${v.each.join('、')}`);
  say('上市水準'); for (const v of Object.values(T.market)) say(`  ${v.name}　${v.each.join('、')}`);
  if (T.points.length) say('負責人的意見');
  for (const p of T.points) { const c = (s) => Object.values(p.stance).filter((x) => x === s).length; say(`  ${p.no}. 同意 ${c('同意')}、部分同意 ${c('部分同意')}、不同意 ${c('不同意')}、看不出來 ${c('看不出來')}　${p.text.slice(0, 28)}`); }
  if (T.votes.length) say('投票');
  for (const v of T.votes) say(`  ${v.id} ${v.q.slice(0, 22)}：${Object.entries(v.by).sort((a, b) => b[1].length - a[1].length).map(([k, l]) => `${v.options.find((o) => o.startsWith(k)) ?? k} ${l.length} 票`).join('、')}`);
  if (!T.blind) return;
  say(`\n新舊盲評：${T.blind.n} 人，選新版 ${T.blind.new}、選舊版 ${T.blind.old}、一樣 ${T.blind.same}`);
  for (const v of Object.values(T.blind.scores)) say(`  ${v.name}　舊 ${f1(v.old)} → 新 ${f1(v.new)}`);
  for (const [j, w] of Object.entries(T.blind.who)) if (w.pick !== 'new') say(`  ${nameOf(j)} 沒選新版：${w.why}`);
}

// ── 合併後的問題清單：檢查每個人名、條號、引文都對得上，而且一條都沒漏 ──
const flat = (s) => s.replace(/[\s，。、；：「」『』（）()！？!?,.;:"'“”…／/]/g, '');
function issueErrors() {
  if (!has('out', 'issues.json')) return ['還沒有 out/issues.json（先跑 prompt … merge）'];
  const errors = [], used = {};
  for (const it of json('out', 'issues.json').issues) {
    const who = new Set();
    for (const s of it.sayers) {
      const a = JUDGES.includes(s.judge) ? answer(s.judge, '1') : null;
      if (!a) { errors.push(`「${it.title}」：沒有 ${s.judge} 這位評審的答案`); continue; }
      if (who.has(s.judge)) errors.push(`「${it.title}」：${nameOf(s.judge)} 算了兩次`);
      who.add(s.judge);
      const p = a.problems[s.idx - 1];
      if (!p) { errors.push(`「${it.title}」：${nameOf(s.judge)} 沒有第 ${s.idx} 條`); continue; }
      (used[s.judge] ??= new Set()).add(s.idx);
      if (!flat(Object.values(p).flat().join('')).includes(flat(s.quote))) errors.push(`「${it.title}」：${nameOf(s.judge)} 第 ${s.idx} 條的引文不是原文「${s.quote}」`);
    }
  }
  for (const j of JUDGES) (answer(j, '1')?.problems ?? []).forEach((p, i) => { if (!used[j]?.has(i + 1)) errors.push(`漏掉 ${nameOf(j)} 第 ${i + 1} 條「${p.title}」`); });
  return errors;
}
const ranked = () => json('out', 'issues.json').issues.map((it) => ({ ...it, n: new Set(it.sayers.map((s) => s.judge)).size })).sort((a, b) => b.n - a.n);

// ── 一頁報告 ──
const CSS = fs.readFileSync(path.join(ROOT, 'assets', 'report.css'), 'utf8');
const PHASES = { 已完成: ['d', '已完成'], 直接做: ['a', '這輪做'], 先看示意圖: ['c', '先看示意圖'], 之後再談: ['g', '之後再談'] };
const STANCE = { 同意: 'y', 部分同意: 'h', 不同意: 'n', 看不出來: 'n' };

function report() {
  const errors = issueErrors();
  if (errors.length) die('問題清單還沒過檢查，先跑 issues：' + errors[0]);
  const T = tally(), B = T.blind, merged = json('out', 'issues.json');
  const plan = has('out', 'plan.json') ? json('out', 'plan.json') : {};
  const items = plan.items ?? [], n = JUDGES.filter((j) => answer(j, '1')).length;
  const e = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const list = (v) => (Array.isArray(v) ? v : v ? [v] : []);
  const pic = (f) => { const p = path.resolve(D, 'img', f); if (!p.startsWith(at('img') + path.sep) || !fs.existsSync(p)) die(`plan.json 的 figs 寫了 ${f}，img/ 沒有這張`); return `data:image/${path.extname(f).slice(1).replace('jpg', 'jpeg')};base64,${fs.readFileSync(p).toString('base64')}`; };
  const sb = (name, v) => `<div class="sb${v < 5 ? ' on' : ''}"><span>${e(name)}</span><i><b style="width:${(Number.isFinite(v) ? v * 10 : 0).toFixed(1)}%"></b></i><em>${f1(v)}</em></div>`;
  const tag = (phase) => { const [c, name] = PHASES[phase] ?? ['g', phase]; return `<span class="tag ${c}">${e(name)}</span>`; };
  const table = (head, rows) => `<table><tr>${head.map((h) => `<th>${e(h)}</th>`).join('')}</tr>${rows.map((r) => `<tr>${r.map((c) => `<td>${e(c)}</td>`).join('')}</tr>`).join('')}</table>`;
  const out = [], add = (s) => out.push(s);

  add(`<h1>${e(P.game)} 修正計畫</h1><p class="by">${e([P.date, P.version && `對象：${P.version}`, P.gpt_ok ? `Claude 與 GPT 共 ${n} 位評審` : `Claude 扮演的 ${n} 位評審`].filter(Boolean).join('　'))}，互相看不到意見</p>`);
  if (plan.headline) add(`<p class="lead">${e(plan.headline)}</p>`);
  const figs = list(plan.figs).slice(0, 2);
  if (figs.length) add(`<div class="figs${figs.length === 1 ? ' one' : ''}">${figs.map((f) => `<figure><img src="${pic(f.img)}" alt="${e(f.caption)}"><figcaption>${e(f.caption)}</figcaption></figure>`).join('')}</div>`);
  add(`<div class="scores"><div><h3>${Object.values(T.player)[0].each.length} 位玩家平均（滿分 10）</h3>${Object.values(T.player).map((v) => sb(v.name, v.avg)).join('')}</div><div><h3>美術顧問評分（滿分 10）</h3>${Object.values(T.art).map((v) => sb(v.name, avg(v.each))).join('')}${Object.values(T.market).map((v) => sb(`上市水準${P.refs.length ? `・${v.name}` : ''}`, avg(v.each))).join('')}</div></div><p class="note">紅色是不到 5 分。看的是靜態圖和逐格圖，改之前打的。</p>`);

  if (T.points.length) add(`<h2>負責人的 ${T.points.length} 點，怎麼改</h2><p class="note"><span class="dots"><i class="y"></i></span> 同意　<span class="dots"><i class="h"></i></span> 部分同意　<span class="dots"><i class="n"></i></span> 不同意，一位評審一點</p>` + T.points.map((p) => {
    const mine = items.filter((i) => list(i.points).includes(p.no)), clash = list(plan.conflicts).filter((c) => c.point === p.no);
    const dots = Object.values(p.stance).map((s) => STANCE[s]).filter(Boolean).sort((a, b) => 'yhn'.indexOf(a) - 'yhn'.indexOf(b));
    return `<div class="row pt"><b>${p.no}</b><div><div class="t">${e(p.text)}</div>${mine.map((i) => `<p>${e(i.short ?? i.change)}</p>`).join('')}${clash.map((c) => `<p class="g">${e(c.judges_say)}　建議：${e(c.suggest)}</p>`).join('')}</div><div class="side">${[...new Set(mine.map((i) => i.phase))].map(tag).join('<br>')}<br><span class="dots">${dots.map((c) => `<i class="${c}"></i>`).join('')}</span></div></div>`;
  }).join(''));

  const extra = ranked().filter((i) => !list(i.points).length), shown = extra.filter((i) => i.n >= 2), rest1 = extra.filter((i) => i.n < 2);
  const fixOf = (title) => items.find((i) => list(i.issues).includes(title));
  add(`<h2>${T.points.length ? '評審另外抓到的' : '評審抓到的'}</h2><p class="note">評審自己講出來的，沒有人提示。紅格是 ${n} 人裡有幾人講到。</p>` + shown.map((i) => { const f = fixOf(i.title); return `<div class="row fd"><div class="n"><span class="six">${JUDGES.slice(0, n).map((_, k) => `<i${k < i.n ? ' class="o"' : ''}></i>`).join('')}</span>${i.n} 人</div><div><div class="t">${e(i.title)}</div><p class="g">${e(i.plain)}</p></div><p>${f ? e(f.short ?? f.change) : '<span class="g">這輪沒排</span>'}</p></div>`; }).join('')
    + (rest1.length ? `<p class="note only">只有一人講到：${rest1.map((i) => e(i.title)).join('、')}。</p>` : ''));

  const times = list(plan.timings);
  if (times.length) {
    const top = Math.max(...times.flatMap((x) => [x.now, x.after])) || 1, w = (v) => `${((v / top) * 84).toFixed(1)}%`;
    add(`<h2>每段演出多長</h2><p class="note">灰色是現在，紅色是建議，單位秒，從按下算到可以再按。</p><div class="row cl hd"><span>情況</span><span>長度</span><span>怎麼改</span></div>` + times.map((x) => `<div class="row cl"><div><b>${e(x.name)}</b>${x.note ? `<br><span class="g">${e(x.note)}</span>` : ''}</div><div class="bars"><div><u style="width:${w(x.now)}"></u>${f1(x.now)}</div><div class="af"><u style="width:${w(x.after)}"></u>${f1(x.after)}</div></div><div class="x">${e(x.how)}</div></div>`).join(''));
  }
  const steps = Object.keys(PHASES).map((ph) => [ph, items.filter((i) => i.phase === ph)]).filter(([, l]) => l.length);
  if (steps.length) add(`<h2>做的順序</h2><div class="steps">${[...steps.map(([ph, l]) => [ph, l.map((i) => i.title).join('、')]), ['新舊盲評', '同樣的評審，不說哪個是新的；再照意見改一輪']].map(([h, s], i) => `<div><h3>${i + 1} ${e(h)}</h3><p>${e(s)}</p></div>`).join('')}</div>`);
  if (list(plan.decisions).length) add(`<h2>要你決定的 ${plan.decisions.length} 題</h2><p class="note">紅點是建議。</p>` + plan.decisions.map((d, i) => `<div class="q"><h3>${i + 1}　${e(d.question)}</h3><ul>${d.options.map((o) => `<li${o === d.recommend ? ' class="ok"' : ''}>${e(o)}</li>`).join('')}</ul>${d.note ? `<p class="g">${e(d.note)}</p>` : ''}</div>`).join(''));
  const refused = list(plan.conflicts).filter((c) => !T.points.some((x) => x.no === c.point));
  if (refused.length) add(`<h2>評審講了，但不建議照做的</h2>${table(['題目', '評審說', '跟什麼衝突', '建議'], refused.map((c) => [c.topic, c.judges_say, c.owner_wants, c.suggest]))}`);
  if (list(plan.confirm).length) add(`<h2>原本就有、要動到的東西</h2><p class="note">你點頭才會動。</p>${table(['東西', '現在', '改成', '為什麼'], plan.confirm.map((c) => [c.item, c.now, c.after, c.why]))}`);
  if (B) add(`<h2>新舊盲評：${B.n} 人有 ${B.new} 人選新的</h2><p class="note">不說哪組是新的。選舊版 ${B.old} 人、一樣 ${B.same} 人。</p>${table(['平均分（滿分 10）', '舊版', '新版'], [...Object.values(B.scores).map((v) => [v.name, f1(v.old), f1(v.new)]), ['上市水準', f1(avg(B.market.old ?? [])), f1(avg(B.market.new ?? []))]])}${Object.entries(B.who).filter(([, x]) => x.pick !== 'new').map(([j, x]) => `<p>${nameOf(j)}沒選新版：${e(x.why)}</p>`).join('')}${list(P.after).length ? `<h3>評完又改的</h3><ul>${P.after.map((s) => `<li>${e(s)}</li>`).join('')}</ul>` : ''}`);
  const keep = list(plan.keep).length ? plan.keep : list(merged.keep);
  if (keep.length) add(`<h2>不能弄丟的</h2><p>${keep.map((k) => e(k.what ?? k)).join('；')}。</p>`);
  if (items.length) add(`<details><summary>完整 ${items.length} 項（含數字和驗收標準）</summary>${items.map((i, k) => `<div class="full"><h4>${k + 1}　${e(i.title)}（${e(PHASES[i.phase]?.[1] ?? i.phase)}，${i.said_by} 人講到）</h4><p><b>改</b>${e(i.change)}</p><p><b>數字</b>${e(i.numbers)}</p><p><b>驗收</b>${e(i.accept)}</p></div>`).join('')}${list(plan.later).length ? `<div class="full"><h4>之後再談</h4><p>${plan.later.map((x) => e(x.what ?? x)).join('\n')}</p></div>` : ''}</details>`);
  add('<p class="note end">評審是 AI 扮演的，不是真人玩家；看的是截圖和逐格圖，沒有實際操作，也沒有聽聲音。</p>');
  put('report.html', `<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${e(P.game)} 修正計畫</title><style>\n${CSS}</style><main>\n${out.join('\n')}\n</main></html>\n`);
  console.log('報告：' + at('report.html'));
}

// ── 指令 ──
const needRound = () => (ROUNDS.includes(rest[0]) ? rest[0] : die('輪次只有 1、2、blind'));
const commands = {
  new() {
    if (has('panel.json')) die('這個資料夾已經有 panel.json');
    const kind = rest[0] ?? '', kinds = fs.readdirSync(path.join(ROOT, 'examples')).filter((d) => fs.existsSync(path.join(ROOT, 'examples', d, 'panel.template.json')));
    if (kind && !kinds.includes(kind)) die(`沒有「${kind}」的範本，現有：${kinds.join('、')}（別的類型不給名稱，用空白範本）`);
    for (const d of ['img', 'old', 'new', 'out', 'prompts']) fs.mkdirSync(at(d), { recursive: true });
    put('panel.json', fs.readFileSync(path.join(ROOT, ...(kind ? ['examples', kind, 'panel.template.json'] : ['assets', 'panel.template.json'])), 'utf8'));
    console.log(`建好 ${D}\n下一步：圖放 img/（檔名 01-…、02-…，參考機台 ref-…），填 panel.json，需要的話寫 KNOWLEDGE.md，再跑 check`);
  },
  check() {
    const bad = [], warn = [], images = pics('img');
    if (!images.length) bad.push('img/ 沒有圖');
    for (const f of images) {
      if (!P.images[f]) bad.push(`${f} 沒有說明（panel.json 的 images）`);
      if (!/^(\d\d|ref)-/.test(f)) warn.push(`${f} 檔名不是「兩位數-」或「ref-」開頭，評審不好引用`);
      if (fs.statSync(at('img', f)).size > 4e6) warn.push(`${f} 超過 4 MB，先縮小`);
    }
    for (const f of Object.keys(P.images)) if (!images.includes(f)) bad.push(`panel.json 寫了 ${f}，但 img/ 沒有這張`);
    for (const k of ['game', 'genre', 'senior', 'background']) if (!P[k] || P[k].startsWith('（')) bad.push(`panel.json 的 ${k} 還沒填`);
    if (P.facts.some((s) => s.startsWith('（'))) bad.push('facts 還是範本的字；沒量到就刪掉那一條，不要留著');
    if (!P.decided.length) warn.push('decided 是空的：產品紅線（機率、演出、用詞）沒寫，計畫可能排進不能做的事');
    if (P.points.some((s) => s.startsWith('（'))) bad.push('points 還是範本的字；沒有負責人意見就清成空陣列');
    if (!P.points.length && !P.votes.length) warn.push('沒有負責人意見也沒有投票題，第二輪可以不做');
    for (const v of P.votes) if (!/^V\d+$/.test(v.id) || v.options.length < 2 || new Set(v.options.map((o) => o[0])).size !== v.options.length) bad.push(`投票題 ${v.id}：代號要是 V 加數字，選項至少兩個、開頭代號不能重複`);
    const leaks = [[/[A-Za-z]:[\\/]/, '檔案路徑或網址'], [/\b\d{1,3}(\.\d{1,3}){3}\b/, 'IP 位址'], [/[\w.]+@[\w.]+\.\w+/, '電子郵件'], [/\b(token|secret|password)\b|密碼|金鑰/i, '憑證字樣'], [/run[-_ ]?\d{6,}/i, '執行編號']];
    const outgoing = { 'KNOWLEDGE.md': has('KNOWLEDGE.md') ? read('KNOWLEDGE.md') : '', 'panel.json': JSON.stringify({ ...P, source: '', claims: [], decided: [], after: [] }, null, 1) };
    for (const [f, text] of Object.entries(outgoing)) text.split('\n').forEach((l) => { for (const [re, name] of leaks) if (re.test(l)) bad.push(`${f} 有${name}，不能送給 GPT：${l.trim().slice(0, 40)}`); });
    warn.forEach((s) => console.log('△ ' + s));
    bad.forEach((s) => console.log('✗ ' + s));
    console.log(bad.length ? `${bad.length} 項要先處理` : `可以開始：${images.length} 張圖、${P.points.length} 點意見、${P.votes.length} 題投票。圖裡有沒有別人的暱稱或帳號，程式看不出來，要自己每張打開看`);
    process.exit(bad.length ? 1 : 0);
  },
  prompt() {
    if (['merge', 'facts', 'plan', 'doubt'].includes(rest[0])) return writeJob(rest[0]);
    const round = needRound(), done = writeQuestions(round).filter((j) => j.startsWith('claude'));
    console.log(`題目在 ${at('prompts')}\nClaude ${done.length} 位各開一個全新的子代理，同時跑，指示照抄：`);
    for (const j of done) console.log(`\n【${nameOf(j)}】\n讀 ${at('prompts', `${j}-${round}.md`)}，照裡面的身分與工作執行。用 Read 把下面每一張圖都打開看過再回答：\n${imagesOf(j, round).join('\n')}\n答案寫成 JSON 存到 ${at('out', `${j}-${round}.json`)}，欄位照 ${at('prompts', `schema-${round}-${kindOf(j)}.json`)}。\n除了以上列的檔案，其他一律不要讀，也不要用專案說明裡的背景替遊戲解釋。`);
  },
  async gpt() {
    if (!P.gpt_ok) die('給 GPT 的圖和題目會離開公司。先問負責人，同意了才在 panel.json 的 gpt_ok 寫「誰、哪一天同意」');
    const round = needRound(), only = rest.slice(1), ready = writeQuestions(round);
    const who = ready.filter((j) => j.startsWith('gpt') && (!only.length || only.includes(roleOf(j))));
    const ok = await Promise.all(who.map(async (j) => (await askGpt(j, round)) || askGpt(j, round)));
    process.exit(who.length && ok.every(Boolean) ? 0 : 1);
  },
  tally() { const T = tally(); printTally(T); put('out/tally.json', JSON.stringify(T, null, 1)); },
  issues() {
    const errors = issueErrors();
    if (errors.length) { errors.forEach((s) => console.log('✗ ' + s)); die(`${errors.length} 處要修，把上面這幾行貼回去請整理的子代理重做`); }
    for (const it of ranked()) console.log(`${it.n} 人　${it.title}`);
  },
  blind() {
    const o = pics('old'), n = pics('new'), stem = (f) => path.parse(f).name;
    if (!o.length || o.length !== n.length || o.some((f, i) => stem(f) !== stem(n[i]))) die(`old/（${o.length} 張）和 new/（${n.length} 張）要一樣多、檔名一一對應（同一個時刻同一個名字，建議 4 張）`);
    if (has('out', 'blind-key.json')) die('已經排過了；真的要重排，先自己移走 out/blind-key.json');
    const key = {}, flip = Math.random() < 0.5;
    // 新版當甲、當乙要平均：同身分的 Claude 和 GPT 相反；只有 Claude 時三位交錯
    ROLES.forEach((r, i) => { const first = P.gpt_ok ? Math.random() < 0.5 : (i % 2 === 0) === flip; key[`claude-${r}`] = { new: first ? '甲' : '乙' }; if (P.gpt_ok) key[`gpt-${r}`] = { new: first ? '乙' : '甲' }; });
    for (const j of JUDGES) {
      fs.rmSync(at('blind', j), { recursive: true, force: true });
      fs.mkdirSync(at('blind', j), { recursive: true });
      for (const [src, list] of [['old', o], ['new', n]]) list.forEach((f, i) => fs.copyFileSync(at(src, f), at('blind', j, `${(src === 'new') === (key[j].new === '甲') ? 'a' : 'b'}${i + 1}${path.extname(f)}`)));
    }
    put('out/blind-key.json', JSON.stringify(key, null, 1));
    console.log(`排好了：每位 ${o.length * 2} 張，a＝甲、b＝乙。對照表在 out/blind-key.json，評完才打開。下一步：prompt、gpt 都用 blind`);
  },
  report,
};
await (commands[cmd] ?? (() => die('沒有這個指令：' + cmd)))();
