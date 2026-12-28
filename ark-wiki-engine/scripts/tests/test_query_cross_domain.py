"""回歸測試 —— 跨 domain 排序要看相關度，不是輪流各出一筆（3.4.0，game-team 2026-12-28 回報）

舊 _merge_domains() 只拿各櫃的櫃內名次再做一次 RRF → 每櫃第一名同分，前 N 筆就是照 --domains 順序各拿一筆，
真正相關的頁若在後面的櫃子就掉出前三。wiki_context 也一樣（直接比各櫃自己的 RRF 分數）。
修正：把所有 domain 當成同一批文件統一算 BM25；同分才照 --domains 順序。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent


def _page(root: Path, dom: str, name: str, body: str) -> None:
    d = root / dom / "wiki"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.md").write_text(
        f"---\ntitle: \"{name}\"\ntype: concept\ntags: [a]\nsources: [raw/x.md]\nrelated: []\ncreated: 2026-12-28\n"
        f"updated: 2026-12-28\nstatus: seedling\ntrust: deterministic\napproved: false\n---\n\n# {name}\n\n{body}\n",
        encoding="utf-8")


def _kb(root: Path) -> None:
    """d1～d3 各有一頁只沾到一點邊；答案兩頁都在最後一櫃。"""
    for d in ("d1", "d2", "d3"):
        _page(root, d, f"{d}-weak", "parity mentioned once " + "filler " * 40)
        _page(root, d, f"{d}-noise", "unrelated topic " * 10)
    _page(root, "d4", "answer", "parity reconcile parity reconcile report")
    _page(root, "d4", "answer2", "parity reconcile summary")


def _run(script: str, root: Path, doms: str, query: str, *extra: str) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / script), "--knowledge_root", str(root), "--domains", doms,
                        "--query", query, "--top_k", "3", "--format", "json", *extra],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _pages(out: dict) -> list[str]:
    return [r["page"] for r in out["results"]]


def test_best_match_wins_regardless_of_domain_order(tmp_path):
    _kb(tmp_path)
    for doms in ("d1,d2,d3,d4", "d4,d3,d2,d1"):
        assert _pages(_run("wiki_query.py", tmp_path, doms, "parity reconcile"))[:2] == ["d4/answer", "d4/answer2"]


def test_context_uses_the_same_ranking(tmp_path):
    _kb(tmp_path)
    assert _run("wiki_context.py", tmp_path, "d1,d2,d3,d4", "parity reconcile")["pages"][:2] == ["d4/answer", "d4/answer2"]


def test_ties_follow_domain_order(tmp_path):
    """team MCP 的 knowledge_search_order 靠這個行為：同分才照順序。"""
    for d in ("d1", "d2"):
        _page(tmp_path, d, "same", "parity reconcile")
        _page(tmp_path, d, "noise", "unrelated topic")
    assert _pages(_run("wiki_query.py", tmp_path, "d1,d2", "parity"))[:2] == ["d1/same", "d2/same"]
    assert _pages(_run("wiki_query.py", tmp_path, "d2,d1", "parity"))[:2] == ["d2/same", "d1/same"]


def test_index_and_scan_agree(tmp_path):
    """有的櫃子有索引、有的沒有，排序要跟全部現場掃一樣。"""
    _kb(tmp_path)
    before = _pages(_run("wiki_query.py", tmp_path, "d1,d2,d3,d4", "parity reconcile"))
    subprocess.run([sys.executable, str(SCRIPTS / "wiki_index.py"), "build", "--wiki_dir", str(tmp_path / "d1/wiki")],
                   check=True, capture_output=True)
    out = _run("wiki_query.py", tmp_path, "d1,d2,d3,d4", "parity reconcile")
    assert _pages(out) == before
    assert out["meta"]["index_used"] is False          # 不是每一櫃都用到索引


def test_same_slug_in_two_domains_does_not_cross_link(tmp_path):
    """圖譜擴散只走自己那一櫃；別櫃同名頁不能沾光。"""
    _page(tmp_path, "d1", "seed", "parity reconcile [[hub]]")
    _page(tmp_path, "d1", "hub", "nothing here")
    _page(tmp_path, "d2", "hub", "nothing here either")
    assert _pages(_run("wiki_query.py", tmp_path, "d1,d2", "parity")) == ["d1/seed", "d1/hub"]
