#!/usr/bin/env python3
"""ps_diff — 規格 ⇄ 設定檔對照：`prob-data.json`（xlsx 參數）vs 快測設定檔 JSON（ProbSetting 外部化 / odds_<ver>.json）。

目的：抓「規格書寫 300、設定檔是 200」這種不一致（彌勒佛 ReviveThreshold 實例），在跑快測前就擋下來。
對照規則寫在 YAML map（預設 references/config-map.fasttest.yaml），每條 = {xlsx: <選擇器>, config: <鍵路徑>, transform?: <名稱>}。
選擇器（對 prob-data.known）：
  board.<項目>                      基本資訊鍵值            reelsets.weight / reelsets.flags
  weights[<表>].weight              權重表的權重序列          weights[<表>].label
  dual[<表>].<i>.values / .weights  SC/SS 雙欄第 i 欄         yesno[<表>]      → [[是,否],…]
  scalars[<表>]                     單值                      series[<表>].<列標籤>
  matrix[<表>].<小標前綴>            組別×欄矩陣 → 每組 values  paytable.<符號>  → [x3,x4,x5]
  strips.<key>.<組>.lens            輪帶長度
  sheet[<分頁>].<A1>:<B9>[@C,E,G]   直接讀分頁儲存格（1.9.0，SG-005b）：自由排版的設定頁（MG_Setting 之類）ps_extract 讀不到時用。
                                    分頁來源＝⓪ ref 層轉錄的 CSV（`--sheets <目錄>` 或 map 頂層 `sheets:`，相對 map 檔）；
                                    回傳逐列 2D；只有一列或一欄時攤平成 1D；@ 只取列出的欄。
transform：star_to_neg（*2 → -2）、pct（×100）、int、first、drop_last、drop_lead2、lens（子陣列長度）、drop_zero_tail（去尾端 0）、ways_to_lines、
  T（轉置）、num（字串取第一個數字：「5+」→5、「combo3」→3）、reverse（反序）、slice:<起>:<迄>（取子陣列，config_transform 常用）。
裁定（1.5.2）：規則可帶 ruling: {id: R-8, winner: config|xlsx, by: <人>, date: <日>, pin: {xlsx: <sha16>, config: <sha16>}}；
  兩邊值的 sha16（norm 後 JSON）與 pin 相同時狀態 = ruled（已知差異、已裁定，不算 mismatch、不擋）；值一變 pin 失效 → 回到 mismatch。
  pin 由 --print-pins 印出（只印、不寫 map）。
用法: python ps_diff.py --data data/prob/<slug>/prob-data.json --config <config.json> [--map <map.yaml>] [--out <dir>]
交付格式：ps_diff <N> 條規則｜一致 a｜不一致 b｜缺 c → <out>/config-diff.md / .json；不一致 exit 3（--warn-only 降為 0）
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ps_common as C  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_MAP = HERE.parent / "references" / "config-map.fasttest.yaml"


def by_block(items, block):
    for x in items or []:
        if x.get("block") == block or x.get("block", "").upper() == block.upper():
            return x
    return None


def _col(s: str) -> int:
    n = 0
    for ch in s.upper():
        n = n * 26 + ord(ch) - 64
    return n - 1


def _cell(v: str):
    s = str(v).strip()
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    try:
        f = float(s)
        return int(f) if f.is_integer() else f
    except ValueError:
        return s


def sheet_range(sheets_dir, name: str, rng: str):
    """讀 ⓪ ref 層轉錄的分頁 CSV：A1:B9[@C,E] → 逐列 2D；單列／單欄攤平成 1D（1.9.0）"""
    import csv
    if not sheets_dir:
        raise ValueError("sheet 選擇器要 --sheets 或 map 的 sheets:（⓪ ref 層轉錄 CSV 目錄）")
    f = pathlib.Path(sheets_dir) / f"{name}.csv"
    if not f.exists():
        return None
    rows = list(csv.reader(f.open(encoding="utf-8-sig")))
    rng, _, pick = rng.partition("@")
    m = re.fullmatch(r"([A-Za-z]+)(\d+):([A-Za-z]+)(\d+)", rng.strip())
    if not m:
        raise ValueError(f"bad range {rng}")
    c0, r0, c1, r1 = _col(m.group(1)), int(m.group(2)) - 1, _col(m.group(3)), int(m.group(4)) - 1
    cols = [_col(c) for c in pick.split(",")] if pick else list(range(c0, c1 + 1))
    out = [[_cell(rows[r][c]) if r < len(rows) and c < len(rows[r]) else "" for c in cols] for r in range(r0, r1 + 1)]
    if len(out) == 1:
        return out[0]
    if len(cols) == 1:
        return [r[0] for r in out]
    return out


SHEETS = {"dir": None}


def select(K: dict, data: dict, sel: str):
    m = re.match(r"^(\w+)(?:\[([^\]]+)\])?(?:\.(.+))?$", sel.strip())
    if not m:
        raise ValueError(f"bad selector {sel}")
    kind, key, rest = m.group(1), m.group(2), m.group(3)
    if kind == "sheet":
        return sheet_range(SHEETS["dir"], key, rest)
    if kind == "board":
        return (K.get("board") or {}).get(rest)
    if kind == "paytable":
        for p in K.get("paytable") or []:
            if str(p["sym"]) == rest:
                return [p["odds"][k] for k in sorted(p["odds"], key=lambda s: int(s))]
        return None
    if kind == "reelsets":
        rs = K.get("reelsets")
        if not rs:
            return None
        if rest == "weight":
            return [s["weight"] for s in rs["sets"]]
        if rest == "flags":
            return [s["flags"] for s in rs["sets"]]
        return None
    if kind == "weights":
        w = by_block(K.get("weights"), key)
        if not w:
            return None
        return [i["weight"] for i in w["items"]] if rest == "weight" else [i["label"] for i in w["items"]]
    if kind == "dual":
        d = by_block(K.get("dual"), key)
        if not d:
            return None
        idx, what = rest.split(".", 1)
        col = d["columns"][int(idx)]
        return [p[0] for p in col["pairs"]] if what == "values" else [p[1] for p in col["pairs"]]
    if kind == "yesno":
        y = by_block(K.get("yesno"), key)
        return [[r["yes"], r["no"]] for r in y["rows"]] if y else None
    if kind == "scalars":
        s = by_block(K.get("scalars"), key)
        return s["value"] if s else None
    if kind == "series":
        for s in K.get("series") or []:
            if s["block"] == key:
                for r in s["rows"]:
                    if r["label"] == rest:
                        return r["values"]
                # 以第一列標籤辨識整張（如 保留金龍 → 第二列權重）
        for s in K.get("series") or []:
            if s["block"] == key and s["rows"] and s["rows"][0]["label"] == rest.split(".")[0]:
                lab2 = rest.split(".")[1] if "." in rest else "權重"
                for r in s["rows"]:
                    if r["label"] == lab2:
                        return r["values"]
        return None
    if kind == "matrix":
        for x in K.get("matrix") or []:
            if x["block"] == key and (x.get("caption") or "").startswith(rest):
                nums = [i for i, h in enumerate(x["head"]) if re.fullmatch(r"\d+(\.\d+)?", str(h))]
                return [[(g["values"][i] if i < len(g["values"]) else None) or 0 for i in nums] for g in x["groups"]]
        return None
    if kind == "matrix_head":
        for x in K.get("matrix") or []:
            if x["block"] == key and (x.get("caption") or "").startswith(rest):
                return [float(h) if "." in str(h) else int(h) for h in x["head"] if re.fullmatch(r"\d+(\.\d+)?", str(h))]
        return None
    if kind == "strips":
        parts = rest.split(".")
        g = (data.get("strips") or {}).get(key, {}).get(parts[0])
        if g and parts[-1] == "lens":
            return [len(r) for r in g["reels"]]
        return None
    raise ValueError(f"unknown selector kind {kind}")


def get_path(cfg: dict, path: str):
    cur = cfg
    for part in path.split("."):
        if isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except (IndexError, ValueError):       # 1.5.1：路徑對不到（例：設定檔陣列較短）→ 視為缺 config，不讓整支崩潰
                return None
        elif isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
        if cur is None:
            return None
    return cur


def transform(v, name: str | None):
    if v is None or not name:
        return v
    for t in [t.strip() for t in name.split("|")]:
        if t == "star_to_neg":
            v = [(-int(str(x)[1:]) if isinstance(x, str) and x.startswith("*") else x) for x in v]
        elif t == "pct":
            v = [x * 100 for x in v] if isinstance(v, list) else v * 100
        elif t == "int":
            v = [int(x) for x in v] if isinstance(v, list) else int(v)
        elif t == "first":
            v = v[0] if isinstance(v, list) and v else v
        elif t == "drop_zero_tail":
            if isinstance(v, list):
                if v and isinstance(v[0], list):
                    v = [drop_tail(r) for r in v]
                else:
                    v = drop_tail(v)
        elif t == "drop_last":
            v = v[:-1] if isinstance(v, list) else v
        elif t == "drop_lead2":
            v = v[2:] if isinstance(v, list) else v
        elif t == "lens":
            v = [len(x) for x in v] if isinstance(v, list) else v
        elif t == "ways_to_lines":
            v = 243 if str(v).lower().replace(" ", "") == "allways" else v
        elif t == "T":
            v = [list(r) for r in zip(*v)] if isinstance(v, list) and v and isinstance(v[0], list) else v
        elif t == "num":
            v = _num_all(v)
        elif t == "reverse":
            v = list(reversed(v)) if isinstance(v, list) else v
        elif t.startswith("slice:"):
            a, _, b = t[6:].partition(":")
            v = v[int(a) if a else None:int(b) if b else None] if isinstance(v, list) else v
    return v


def _num_all(v):
    if isinstance(v, list):
        return [_num_all(x) for x in v]
    if isinstance(v, str):
        m = re.search(r"-?\d+(?:\.\d+)?", v)
        if m:
            return _cell(m.group(0))
    return v


def drop_tail(seq):
    seq = list(seq)
    while seq and not seq[-1]:
        seq.pop()
    return seq


def norm(v):
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, list):
        return [norm(x) for x in v]
    return v


def vsha(v) -> str:
    import hashlib
    return hashlib.sha256(json.dumps(norm(v), ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--config", required=True, help="快測設定檔 JSON（ProbSetting 外部化或 odds_<ver>.json）")
    ap.add_argument("--map", default=str(DEFAULT_MAP))
    ap.add_argument("--out", help="輸出目錄（預設 prob-data.json 所在目錄）")
    ap.add_argument("--warn-only", action="store_true")
    ap.add_argument("--print-pins", action="store_true", help="印出每條不一致規則的 ruling.pin（供人裁定後寫回 map）")
    ap.add_argument("--sheets", help="sheet[] 選擇器讀的分頁 CSV 目錄（⓪ ref 層轉錄，如 <遊戲>/ref/prob-table/main）；預設用 map 的 sheets:")
    a = ap.parse_args()
    dp, cp, mp = pathlib.Path(a.data), pathlib.Path(a.config), pathlib.Path(a.map)
    for p in (dp, cp, mp):
        if not p.exists():
            C.fail("BAD_INPUT", f"找不到 {p}")
    data = json.loads(dp.read_text(encoding="utf-8"))
    cfg = json.loads(cp.read_text(encoding="utf-8"))
    M = C.yaml_load(mp) or {}
    rules = M.get("rules") or []
    if a.sheets:
        SHEETS["dir"] = pathlib.Path(a.sheets)
    elif M.get("sheets"):
        SHEETS["dir"] = (mp.parent / M["sheets"]).resolve()
    K = data.get("known") or {}
    rows, n_ok = [], 0
    for r in rules:
        try:
            xv = transform(select(K, data, r["xlsx"]), r.get("transform"))
        except Exception as e:  # noqa: BLE001
            xv, err = None, str(e)
        cv = get_path(cfg, r["config"])
        if r.get("config_transform"):
            cv = transform(cv, r["config_transform"])
        if xv is None and cv is None:
            status = "missing-both"
        elif xv is None:
            status = "missing-xlsx"
        elif cv is None:
            status = "missing-config"
        else:
            status = "match" if norm(xv) == norm(cv) else "mismatch"
        ruling = r.get("ruling") or None
        pin = {"xlsx": vsha(xv), "config": vsha(cv)}
        if status == "mismatch" and ruling:
            want = ruling.get("pin") or {}
            status = "ruled" if (want.get("xlsx") == pin["xlsx"] and want.get("config") == pin["config"]) else "mismatch"
            if status == "mismatch":
                r = {**r, "note": (r.get("note", "") + f"｜裁定 {ruling.get('id', '?')} pin 失效（值已變，需重新裁定）").lstrip("｜")}
        if status == "match":
            n_ok += 1
        rows.append({"rule": r.get("id") or r["config"], "xlsx": r["xlsx"], "config": r["config"], "status": status,
                     "xlsx_value": xv, "config_value": cv, "note": r.get("note", ""),
                     **({"ruling": ruling, "pin": pin} if ruling or status == "mismatch" else {})})
    mism = [r for r in rows if r["status"] == "mismatch"]
    miss = [r for r in rows if r["status"].startswith("missing")]
    ruled = [r for r in rows if r["status"] == "ruled"]
    out = pathlib.Path(a.out) if a.out else dp.parent
    rep = {"contract": "1", "kind": "config-diff", "data": {"path": str(dp), "sha256_16": C.sha16(dp)}, "config": {"path": str(cp), "sha256_16": C.sha16(cp)},
           "map": str(mp), "summary": {"rules": len(rows), "match": n_ok, "mismatch": len(mism), "missing": len(miss), "ruled": len(ruled)}, "rows": rows}
    C.atomic_write(out / "config-diff.json", json.dumps(rep, ensure_ascii=False, indent=1, default=str))

    def short(v):
        s = json.dumps(v, ensure_ascii=False, default=str)
        return s if len(s) <= 60 else s[:57] + "…"
    md = [f"# 規格 ⇄ 設定檔 對照（{data.get('game')}）", "", f"- xlsx：`{data['source']['name']}`（{data['source']['sha256_16']}）", f"- config：`{cp.name}`（{C.sha16(cp)}）", f"- map：`{mp.name}`",
          f"- 結果：{len(rows)} 條規則｜一致 {n_ok}｜**不一致 {len(mism)}**｜缺 {len(miss)}｜已裁定 {len(ruled)}", "",
          "| 規則 | xlsx 選擇器 | config 鍵 | 狀態 | xlsx 值 | config 值 | 備註 |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        flag = {"match": "✅", "mismatch": "🔴", "missing-xlsx": "⚪ 缺 xlsx", "missing-config": "⚪ 缺 config", "missing-both": "⚪", "ruled": "🟦 已裁定"}[r["status"]]
        note = r["note"]
        if r["status"] == "ruled":
            g = r["ruling"]
            note = f"{g.get('id', '')} 以 {g.get('winner', '?')} 為準（{g.get('by', '')} {g.get('date', '')}）｜{note}"
        md.append(f"| {r['rule']} | `{r['xlsx']}` | `{r['config']}` | {flag} | {short(r['xlsx_value'])} | {short(r['config_value'])} | {note} |")
    md += ["", "> 不一致項請回規格或設定檔改，不要只改本報告；改完重跑 ps_extract（xlsx 變了）或直接重跑 ps_diff（config 變了）。"]
    C.atomic_write(out / "config-diff.md", "\n".join(md) + "\n")
    deliver = f"ps_diff {len(rows)} 條規則｜一致 {n_ok}｜不一致 {len(mism)}｜缺 {len(miss)}｜已裁定 {len(ruled)} → {out / 'config-diff.md'}"
    if a.print_pins:
        for r in mism:
            print(f"# {r['rule']}: ruling.pin = {json.dumps(r['pin'])}", file=sys.stderr)
    if mism and not a.warn_only:
        C.fail("GATE_BLOCKED", f"{len(mism)} 條規格 ⇄ 設定檔不一致", deliver, {"mismatch": mism})
    C.emit({**rep["summary"], "mismatch_rules": [r["rule"] for r in mism], "delivery": deliver}, {"stage": "ps_diff"})


if __name__ == "__main__":
    main()
