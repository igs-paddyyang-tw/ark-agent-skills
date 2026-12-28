"""wiki_query.py — Wiki 四層搜尋（v3 executor）

    python wiki_query.py --wiki_dir knowledge/hoyeah/wiki --query "留存口徑"
    python wiki_query.py --knowledge_root knowledge --domains hoyeah,shared --query "DAU 定義"
    python wiki_query.py --wiki_dir ... --query ... --top_k 3 --full --max_chars 6000
    python wiki_query.py --wiki_dir ... --query ... --trust deterministic --approved-only
    python wiki_query.py --wiki_dir ... --query ... --layers L0,L1,L3
    python wiki_query.py --wiki_dir ... --query ... --format text      # 給人看（v2 相容）

## 四層與降級（每一層可缺，兜底永不掛零）

| 層 | 資料來源            | 缺失時                                   |
|----|--------------------|------------------------------------------|
| L0 | .index/metadata    | 現場掃 frontmatter，`index_used:false`   |
| L1 | .index/bm25        | 記憶體重算 BM25                          |
| L2 | .index/embeddings  | 跳過，記 `layers_skipped.L2`             |
| L3 | .index/graph.json  | 現場解析 [[wikilink]]                    |
| 兜底 | wiki/ 全文子字串   | 永遠可用                                 |

## 兩個刻意的行為（D-4 / D-5）

- **多 domain 必須顯式 `--domains`**（D-4）—— 不預設把所有 domain 掃進來，
  避免 A 專案的口徑污染 B 專案的回答。
- **索引過期只警告，不自動重建**（D-5）—— 15 個 instance 併發時自動重建
  會撞 build lock 並拖慢查詢。要重建請顯式 `--rebuild-if-stale`。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _wikilib import (  # noqa: E402
    ErrorCode,
    content_hash,
    emit_error,
    emit_json,
    extract_wikilinks,
    index_dir,
    iter_pages,
    load_manifest,
    page_id,
    parse_frontmatter,
    resolve_tokenizer,
    strip_frontmatter,
    tokenize,
)

RRF_K = 60
ALL_LAYERS = ("L0", "L1", "L2", "L3")


# ── 資料載入 ─────────────────────────────────────────────────

def _read_index(wiki_dir: Path) -> dict:
    """讀 .index/。任一檔缺就當該層沒有索引，不拋例外。"""
    idx = index_dir(wiki_dir)
    out: dict = {"manifest": load_manifest(wiki_dir)}
    for key, rel in (("metadata", "metadata.json"), ("graph", "graph.json"),
                     ("postings", "bm25/postings.json")):
        p = idx / rel
        try:
            out[key] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
        except Exception:
            out[key] = None
    out["embeddings"] = (idx / "embeddings").is_dir()
    out["userdict"] = idx / "userdict.txt"
    return out


def _scan_pages(wiki_dir: Path) -> dict[str, dict]:
    """現場掃 wiki/（索引缺失時的來源）。"""
    pages: dict[str, dict] = {}
    idx = index_dir(wiki_dir)
    for f in iter_pages(wiki_dir):
        if idx in f.parents:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        fm = parse_frontmatter(text)
        aliases = fm.get("aliases", [])
        if isinstance(aliases, str):
            aliases = [aliases]
        tags = fm.get("tags", [])
        if isinstance(tags, str):
            tags = [tags]
        pid = page_id(wiki_dir, f)
        pages[pid] = {
            "slug": f.stem, "title": str(fm.get("title", f.stem)), "aliases": aliases,
            "tags": tags, "type": fm.get("type", ""), "status": fm.get("status", ""),
            "trust": fm.get("trust", ""), "approved": fm.get("approved", None),
            "path": str(f.relative_to(wiki_dir)), "_text": text,
            "_body": strip_frontmatter(text),
        }
    return pages


def _page_text(wiki_dir: Path, meta: dict) -> str:
    p = wiki_dir / meta["path"]
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


# ── 各層 ─────────────────────────────────────────────────────

def layer0(query: str, metadata: dict[str, dict]) -> list[tuple[str, float]]:
    """metadata 精確層：slug / title 相等 1.0、alias 相等 0.95、title 包含 0.8。"""
    q = query.strip().lower()
    hits: dict[str, float] = {}
    for pid, m in metadata.items():
        cands_exact = {str(m.get("slug", "")).lower(), str(m.get("title", "")).lower(), pid.lower()}
        aliases = [str(a).lower() for a in (m.get("aliases") or [])]
        if q in cands_exact:
            hits[pid] = max(hits.get(pid, 0), 1.0)
        elif q in aliases:
            hits[pid] = max(hits.get(pid, 0), 0.95)
        elif q and (q in str(m.get("title", "")).lower()
                    or any(q in a for a in aliases)):
            hits[pid] = max(hits.get(pid, 0), 0.8)
    return sorted(hits.items(), key=lambda kv: -kv[1])


def _bm25(query_tokens: list[str], df: dict, docs: dict, n_docs: int, avg_dl: float,
          k1: float = 1.5, b: float = 0.75) -> list[tuple[str, float]]:
    if not docs or avg_dl <= 0:
        return []
    scored: list[tuple[str, float]] = []
    for pid, d in docs.items():
        tf, dl, s = d["tf"], d["len"], 0.0
        for qt in query_tokens:
            f = tf.get(qt)
            if not f:
                continue
            n_q = df.get(qt, 0)
            idf = math.log((n_docs - n_q + 0.5) / (n_q + 0.5) + 1.0)
            s += idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * dl / avg_dl))
        if s > 0:
            scored.append((pid, s))
    return sorted(scored, key=lambda kv: -kv[1])


def _corpus(postings: dict | None, pages: dict[str, dict] | None,
            tokenizer: str, userdict: Path | None) -> tuple[dict, dict, bool]:
    """一櫃的 (docs, df, 是否用了持久索引)；沒有索引就現場算。"""
    if postings and postings.get("docs"):
        return postings["docs"], postings["df"], True
    docs, df = {}, {}
    for pid, m in (pages or {}).items():
        toks = tokenize(f"{m['title']} {' '.join(m['aliases'])}\n{m['_body']}", tokenizer, userdict)
        c = Counter(toks)
        docs[pid] = {"len": len(toks), "tf": dict(c)}
        for t in c:
            df[t] = df.get(t, 0) + 1
    return docs, df, False


def layer1(query: str, shelves: list["Shelf"]) -> list[tuple[tuple[int, str], float]]:
    """BM25 層：所有櫃子當成同一批文件計分，分數才能互比。同分照櫃子順序。"""
    n = sum(len(s.docs) for s in shelves)
    avg = sum(d["len"] for s in shelves for d in s.docs.values()) / (n or 1)
    hits: list[tuple[tuple[int, str], float]] = []
    for i, s in enumerate(shelves):
        qt = tokenize(query, s.tokenizer, s.userdict)
        df = {t: sum(o.df.get(t, 0) for o in shelves) for t in set(qt)}
        hits += [((i, pid), v) for pid, v in _bm25(qt, df, s.docs, n, avg)]
    return sorted(hits, key=lambda kv: -kv[1])


def _parse_graph(wiki_dir: Path, metadata: dict[str, dict]) -> dict:
    """沒有 graph.json 時現場解析 wikilink。"""
    out: dict[str, list[str]] = {}
    inn: dict[str, list[str]] = {p: [] for p in metadata}
    slug_to_pid = {m["slug"]: p for p, m in metadata.items()}
    for pid, m in metadata.items():
        links = extract_wikilinks(_page_text(wiki_dir, m))
        resolved = [l if l in metadata else slug_to_pid.get(l) for l in links]
        resolved = [r for r in resolved if r and r != pid]
        out[pid] = resolved
        for r in resolved:
            inn.setdefault(r, []).append(pid)
    return {"out": out, "in": inn}


def layer3(seed_pids: list[str], graph: dict | None,
           wiki_dir: Path, metadata: dict[str, dict]) -> list[tuple[str, float]]:
    """圖譜擴散：種子（依原名次，排最前）＋ seed 的 1-hop 出/入鄰居。graph.json 缺就現場解析。"""
    if graph is None:
        graph = _parse_graph(wiki_dir, metadata)
    # 🔴 3.3.0（fish-bot 回報）：種子自己也進 L3，且排在所有鄰居前面。
    # 舊版種子不進 L3 → 種子只拿 L1 一層 RRF 分數，鄰居（L1 有名次就）拿兩層，k=60 把名次差壓平，
    # 兩層必勝一層 → 最相關的頁輸給樞紐頁（knowledge-map 等），等於懲罰 related 寫得認真的頁。
    out_l3: dict[str, float] = {pid: 2.0 + 1.0 / (rank + 1) for rank, pid in enumerate(seed_pids)}
    for rank, pid in enumerate(seed_pids):
        w = 1.0 / (rank + 1)
        for nb in (graph.get("out", {}).get(pid, []) + graph.get("in", {}).get(pid, [])):
            if nb not in out_l3 or out_l3[nb] < 2.0:
                out_l3[nb] = max(out_l3.get(nb, 0.0), w)
    return sorted(out_l3.items(), key=lambda kv: -kv[1])


def fallback_layer(query: str, wiki_dir: Path, metadata: dict[str, dict],
                   texts: dict[str, str]) -> list[tuple[str, float]]:
    """兜底：全文子字串。永遠可用，分數固定 0.4。"""
    q = query.strip().lower()
    if not q:
        return []
    hits = []
    for pid, m in metadata.items():
        t = texts.get(pid) or _page_text(wiki_dir, m)
        texts[pid] = t
        if q in t.lower():
            hits.append((pid, 0.4))
    return hits


# ── 融合與輸出 ───────────────────────────────────────────────

def rrf(layer_results: dict[str, list[tuple[str, float]]]) -> dict[str, dict]:
    """Reciprocal Rank Fusion：score = Σ 1/(k+rank)。"""
    fused: dict[str, dict] = {}
    for layer, results in layer_results.items():
        for rank, (pid, _score) in enumerate(results):
            e = fused.setdefault(pid, {"score": 0.0, "layers": []})
            e["score"] += 1.0 / (RRF_K + rank + 1)
            if layer not in e["layers"]:
                e["layers"].append(layer)
    return fused


def _is_heading_only(para: str) -> bool:
    """整段都是 markdown 標題／引言符號 → 不能當摘要。"""
    lines = [l.strip() for l in para.splitlines() if l.strip()]
    return bool(lines) and all(l.startswith(("#", ">", "<!--")) for l in lines)


def best_paragraph(body: str, query: str, tokenizer: str, limit: int = 200) -> str:
    """取含最多查詢詞的段落（段落 = 連續非空行）。

    **跳過純標題段落** —— H1 通常就是 title，命中查詢詞的機率最高，
    但拿它當 summary 等於把已經顯示的東西再說一次（實測 wiki_context
    三筆摘要全是 `# 標題`，對注入端毫無資訊）。
    同分時取較長的段落（資訊量較高）。
    """
    qt = set(tokenize(query, tokenizer)) or {query.lower()}
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    candidates = [p for p in paras if not _is_heading_only(p)] or paras
    if not candidates:
        return ""
    def hit(p: str) -> int:
        low = p.lower()
        return sum(1 for t in qt if t in low)
    best = max(candidates, key=lambda p: (hit(p), len(p)))
    one = " ".join(best.split())
    return one[:limit]


@dataclass
class Shelf:
    """一個知識櫃載入後的狀態。"""
    wiki_dir: Path
    domain: str
    metadata: dict[str, dict]
    docs: dict
    df: dict
    graph: dict | None
    texts: dict[str, str]
    userdict: Path | None
    tokenizer: str
    index_used: bool
    index_fresh: bool
    has_embeddings: bool
    manifest: dict
    warnings: list[str]
    hints: list[str]


def _load_shelf(wiki_dir: Path, args, domain: str, need_docs: bool) -> Shelf:
    idx = _read_index(wiki_dir)
    mf = idx["manifest"] or {}
    warnings: list[str] = []
    hints: list[str] = []

    metadata = idx["metadata"]
    pages = None
    if not metadata:
        pages = _scan_pages(wiki_dir)
        metadata = {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")}
                    for k, v in pages.items()}
        if idx["manifest"] is None:
            warnings.append(ErrorCode.INDEX_MISSING)

    # tokenizer 一致性：manifest 記的 mode 與本機能力不符 → 警告 + 記憶體重算
    want = mf.get("tokenizer") or args.tokenizer
    have = resolve_tokenizer(args.tokenizer if args.tokenizer != "auto" else "auto")
    tokenizer = want if want in ("jieba", "bigram") else have
    postings = idx["postings"]
    if want and have != want:
        warnings.append(ErrorCode.TOKENIZER_MISMATCH)
        tokenizer = have
        postings = None                      # 索引用別的分詞建的，不能拿來查
        # 🔴 F-5（aidev-agent 回報）：訊息要可行動 —— 只報 code 等於要使用者自己猜怎麼修。
        hints.append(
            f"索引用 '{want}' 分詞建立，本機查詢用 '{have}' → 已改記憶體重算（較慢）。"
            f"請用 `wiki_index.py build --wiki_dir <dir> --tokenizer {have}` 重建索引，"
            f"或 ingest 時加 `--tokenizer {want}` 鎖定一致。")

    # freshness（D-5：只警告）
    index_fresh = True
    if idx["manifest"]:
        index_fresh = mf.get("content_hash") == content_hash(wiki_dir)
        if not index_fresh:
            warnings.append(ErrorCode.INDEX_STALE)

    docs, df, index_used = {}, {}, False
    userdict = idx["userdict"] if idx["userdict"].exists() else None
    if need_docs:
        if pages is None and not (postings and postings.get("docs")):
            pages = _scan_pages(wiki_dir)
        docs, df, index_used = _corpus(postings, pages, tokenizer, userdict)
    return Shelf(wiki_dir=wiki_dir, domain=domain, metadata=metadata, docs=docs, df=df, graph=idx["graph"],
                 texts={pid: m["_text"] for pid, m in (pages or {}).items()}, userdict=userdict,
                 tokenizer=tokenizer, index_used=index_used, index_fresh=index_fresh,
                 has_embeddings=idx["embeddings"], manifest=mf, warnings=warnings, hints=hints)


def run_query(wiki_dir: Path, query: str, args, domain: str = "") -> tuple[list[dict], dict]:
    """查單一櫃。"""
    return run_queries([(domain, wiki_dir)], query, args)


def run_queries(targets: list[tuple[str, Path]], query: str, args) -> tuple[list[dict], dict]:
    """查一到多櫃，排序跨櫃可比。

    🔴 3.4.0（game-team 回報）：舊版每櫃各查各的，再用櫃內名次做一次 RRF → 每櫃第一名同分，
    前 N 筆等於照 --domains 順序各拿一筆。現在所有櫃子一起計分，domain 順序只決定同分時的先後。
    """
    want_layers = [l.strip().upper() for l in args.layers.split(",")] if args.layers else list(ALL_LAYERS)
    shelves = [_load_shelf(wd, args, d, "L1" in want_layers) for d, wd in targets]
    skipped: dict[str, str] = {}
    lr: dict[str, list[tuple[tuple[int, str], float]]] = {}

    if "L0" in want_layers:
        l0 = sorted((((i, p), v) for i, s in enumerate(shelves) for p, v in layer0(query, s.metadata)),
                    key=lambda kv: -kv[1])
        if l0:
            lr["L0"] = l0
    if "L1" in want_layers:
        l1 = layer1(query, shelves)
        if l1:
            lr["L1"] = l1
    if "L2" in want_layers:
        skipped["L2"] = "not_implemented" if any(s.has_embeddings for s in shelves) else "no_embeddings"
    if "L3" in want_layers:
        seeds = list(dict.fromkeys(p for p, _ in (lr.get("L0", []) + lr.get("L1", []))))[:3]   # 去重（同頁可能同時在 L0、L1）
        if seeds:
            # 連結只在自己那一櫃內有效，所以只需要種子所在的櫃子
            graph: dict[str, dict] = {"out": {}, "in": {}}
            for i in {i for i, _ in seeds}:
                g = shelves[i].graph or _parse_graph(shelves[i].wiki_dir, shelves[i].metadata)
                for side in ("out", "in"):
                    graph[side].update({(i, p): [(i, q) for q in qs] for p, qs in g.get(side, {}).items()})
            lr["L3"] = layer3(seeds, graph, shelves[0].wiki_dir, {})

    if not lr:
        fb = [((i, p), v) for i, s in enumerate(shelves)
              for p, v in fallback_layer(query, s.wiki_dir, s.metadata, s.texts)]
        if fb:
            lr["fallback"] = fb

    fused = rrf(lr)
    # L0 命中 1.0 固定置頂（避免 alias 精確命中被 RRF 稀釋）
    exact = {p for p, s in lr.get("L0", []) if s >= 1.0}
    ranked = sorted(fused.items(), key=lambda kv: (kv[0] not in exact, -kv[1]["score"]))

    results: list[dict] = []
    for (i, pid), info in ranked:
        shelf = shelves[i]
        m = shelf.metadata.get(pid)
        if not m:
            continue
        if args.type and m.get("type") != args.type:
            continue
        if args.status and m.get("status") != args.status:
            continue
        if args.trust and m.get("trust") != args.trust:
            continue
        if args.approved_only and m.get("approved") is not True:
            continue
        if args.tags:
            want_tags = [t.strip() for t in args.tags.split(",") if t.strip()]
            if not any(t in (m.get("tags") or []) for t in want_tags):
                continue
        body = strip_frontmatter(shelf.texts.get(pid) or _page_text(shelf.wiki_dir, m))
        row = {
            "page": f"{shelf.domain}/{pid}" if shelf.domain else pid,
            "slug": m.get("slug", ""), "title": m.get("title", ""),
            "score": round(info["score"], 6), "layers": info["layers"],
            "type": m.get("type", ""), "status": m.get("status", ""),
            "trust": m.get("trust", ""), "approved": m.get("approved", None),
            "tags": m.get("tags") or [],
            "summary": best_paragraph(body, query, shelf.tokenizer),
        }
        if args.full:
            row["content"] = body
        results.append(row)
        if len(results) >= args.top_k:
            break

    meta = {
        "total": len(fused), "top_k": args.top_k, "truncated": False, "out_file": None,
        "domains": [s.domain for s in shelves if s.domain],
        "index_used": all(s.index_used for s in shelves),
        "index_version": next((s.manifest["index_version"] for s in shelves if s.manifest.get("index_version")), None),
        "index_fresh": all(s.index_fresh for s in shelves),
        "layers_used": list(lr), "layers_skipped": skipped,
        "tokenizer": shelves[0].tokenizer, "bm25_backend": shelves[0].manifest.get("bm25_backend", "purepy"),
        "warnings": sorted({w for s in shelves for w in s.warnings}),
        "hints": list(dict.fromkeys(h for s in shelves for h in s.hints)),
    }
    return results, meta


def _apply_budget(rows: list[dict], max_chars: int, out: str, meta: dict) -> None:
    """--full 時保護 context window：超預算就落盤，不硬塞。"""
    if not rows or "content" not in rows[0]:
        return
    total = sum(len(r.get("content") or "") for r in rows)
    if out:
        Path(out).write_text(
            "\n\n---\n\n".join(f"# {r['title']}\n\n{r.get('content','')}" for r in rows),
            encoding="utf-8")
        meta["out_file"] = out
        for r in rows:
            r.pop("content", None)
        meta["truncated"] = False
        return
    if total > max_chars:
        budget = max_chars
        for r in rows:
            c = r.get("content") or ""
            if len(c) <= budget:
                budget -= len(c)
            else:
                r["content"] = c[:max(budget, 0)]
                budget = 0
        meta["truncated"] = True


def _print_text(query: str, rows: list[dict], meta: dict) -> None:
    """v2 的人類可讀輸出（相容用）。"""
    if not rows:
        print(f"（找不到包含「{query}」的頁面）")
        return
    print(f"🔍 查詢：{query}  找到 {len(rows)} 筆"
          f"{'' if meta['index_fresh'] else '  ⚠️ 索引過期'}\n")
    for i, r in enumerate(rows, 1):
        tags = f" [{', '.join(r['tags'])}]" if r["tags"] else ""
        flag = "" if r.get("approved") is not False else " ⚠未審核"
        print(f"[{i}] {r['title']}{tags} ({r['status']}){flag}")
        print(f"    {r['page']}  score={r['score']:.4f}  layers={'+'.join(r['layers'])}")
        print(f"    {r['summary']}\n")


def main() -> None:
    p = argparse.ArgumentParser(description="Wiki 四層搜尋（v3 executor）")
    p.add_argument("--wiki_dir", default="")
    p.add_argument("--knowledge_root", default="")
    p.add_argument("--domains", default="", help="逗號分隔；與 --knowledge_root 併用（D-4：必須顯式）")
    p.add_argument("--query", required=True)
    p.add_argument("--top_k", type=int, default=5)
    p.add_argument("--type", default="")
    p.add_argument("--tags", default="")
    p.add_argument("--status", default="")
    p.add_argument("--trust", default="", choices=["", "deterministic", "llm-distilled"])
    p.add_argument("--approved-only", dest="approved_only", action="store_true")
    p.add_argument("--layers", default="", help="顯式指定層，如 L0,L1,L3")
    p.add_argument("--full", action="store_true")
    p.add_argument("--max_chars", type=int, default=8000)
    p.add_argument("--out", default="")
    p.add_argument("--tokenizer", default="auto", choices=["auto", "jieba", "bigram"])
    p.add_argument("--rebuild-if-stale", dest="rebuild_if_stale", action="store_true",
                   help="索引過期時先重建（D-5：預設只警告）")
    p.add_argument("--format", default="json", choices=["json", "text"])
    args = p.parse_args()

    t0 = time.time()
    if bool(args.wiki_dir) == bool(args.knowledge_root):
        emit_error(ErrorCode.BAD_ARGUMENTS,
                   "--wiki_dir 與 --knowledge_root/--domains 二擇一（不可同時給或都不給）")

    targets: list[tuple[str, Path]] = []
    if args.wiki_dir:
        targets = [("", Path(args.wiki_dir))]
    else:
        root = Path(args.knowledge_root)
        if not root.exists():
            emit_error(ErrorCode.WIKI_DIR_NOT_FOUND, f"knowledge_root 不存在：{root}")
        doms = [d.strip() for d in args.domains.split(",") if d.strip()]
        if not doms:
            emit_error(ErrorCode.BAD_ARGUMENTS,
                       "--knowledge_root 必須搭配 --domains（D-4：不預設掃全部 domain）")
        for d in doms:
            targets.append((d, root / d / "wiki"))

    for _d, wd in targets:
        if not wd.exists():
            emit_error(ErrorCode.WIKI_DIR_NOT_FOUND, f"目錄不存在：{wd}")

    if args.rebuild_if_stale:
        for _d, wd in targets:
            mf = load_manifest(wd)
            if mf is None or mf.get("content_hash") != content_hash(wd):
                subprocess.run([sys.executable, str(Path(__file__).parent / "wiki_index.py"),
                                "build", "--wiki_dir", str(wd)],
                               capture_output=True, check=False)

    rows, meta = run_queries(targets, args.query, args)

    _apply_budget(rows, args.max_chars, args.out, meta)
    meta["elapsed_ms"] = int((time.time() - t0) * 1000)

    if args.format == "text":
        _print_text(args.query, rows, meta)
        return
    emit_json({"ok": True, "query": args.query, "results": rows, "meta": meta})


if __name__ == "__main__":
    main()
