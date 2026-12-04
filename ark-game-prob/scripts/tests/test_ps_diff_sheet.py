"""ps_diff 1.9.0 sheet[] 選擇器：自由排版的設定頁（⓪ ref 層轉錄 CSV）逐格對設定檔；值改了要抓到（SG-005b）。"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
import ps_diff  # noqa: E402

CSV = "\n".join([
    ",,,,,",
    ",次數,R1,R2,R3,",
    ",0,1,5,10,",
    ",1,0,35,35,",
    ",5+,7,,9,",
    ",combo0,1,,,",
    ",combo1,2,,,",
])
MAP = """sheets: sheets
rules:
  - {id: times, xlsx: "sheet[S].B3:B4", config: times}
  - {id: w, xlsx: "sheet[S].C3:E4", transform: T, config: w.0}
  - {id: pick, xlsx: "sheet[S].B5:E5@B,C,E", transform: num, config: pick}
  - {id: combo, xlsx: "sheet[S].B6:C7", transform: "num|reverse", config: combo}
  - {id: sl, xlsx: "sheet[S].C3:C4", config: arr, config_transform: "slice:1:3"}
"""


def _run(tmp: pathlib.Path, cfg: dict):
    (tmp / "sheets").mkdir(exist_ok=True)
    (tmp / "sheets" / "S.csv").write_text(CSV, encoding="utf-8")
    (tmp / "map.yaml").write_text(MAP, encoding="utf-8")
    (tmp / "prob-data.json").write_text(json.dumps({"game": "t", "source": {"name": "t.xlsx", "sha256_16": "0" * 16}, "known": {}}), encoding="utf-8")
    (tmp / "cfg.json").write_text(json.dumps(cfg), encoding="utf-8")
    p = subprocess.run([sys.executable, str(SCRIPTS / "ps_diff.py"), "--data", str(tmp / "prob-data.json"), "--config", str(tmp / "cfg.json"),
                        "--map", str(tmp / "map.yaml"), "--out", str(tmp)], capture_output=True, text=True)
    return p.returncode, json.loads((tmp / "config-diff.json").read_text(encoding="utf-8"))


GOOD = {"times": [0, 1], "w": [[[1, 0], [5, 35], [10, 35]]], "pick": [5, 7, 9], "combo": [[1, 2], [0, 1]], "arr": [9, 1, 0, 9]}


def test_sheet_rules_all_match(tmp_path):
    rc, rep = _run(tmp_path, GOOD)
    assert rc == 0, rep
    assert rep["summary"] == {"rules": 5, "match": 5, "mismatch": 0, "missing": 0, "ruled": 0}


def test_changed_value_is_caught(tmp_path):
    """反證：設定檔改一格（35→36）就要 mismatch 擋下"""
    bad = json.loads(json.dumps(GOOD))
    bad["w"][0][2][1] = 36
    rc, rep = _run(tmp_path, bad)
    assert rc == 3 and rep["summary"]["mismatch"] == 1
    assert [r["rule"] for r in rep["rows"] if r["status"] == "mismatch"] == ["w"]


def test_missing_sheet_is_missing_xlsx(tmp_path):
    (tmp_path / "sheets").mkdir()
    rc, rep = _run(tmp_path, GOOD)
    (tmp_path / "sheets" / "S.csv").unlink()
    p = subprocess.run([sys.executable, str(SCRIPTS / "ps_diff.py"), "--data", str(tmp_path / "prob-data.json"), "--config", str(tmp_path / "cfg.json"),
                        "--map", str(tmp_path / "map.yaml"), "--out", str(tmp_path), "--warn-only"], capture_output=True, text=True)
    rep = json.loads((tmp_path / "config-diff.json").read_text(encoding="utf-8"))
    assert p.returncode == 0 and rep["summary"]["missing"] == 5


def test_range_helpers():
    assert ps_diff._col("A") == 0 and ps_diff._col("AA") == 26
    assert ps_diff.transform([[1, 2], [3, 4]], "T") == [[1, 3], [2, 4]]
    assert ps_diff.transform(["5+", "combo3", 2], "num") == [5, 3, 2]
