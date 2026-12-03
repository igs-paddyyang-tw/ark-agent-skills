"""2.6.1（本機）：qt_verify —— 自有快測引擎（qt_route: existing-report）驗既有 rtp-report.json。"""
from __future__ import annotations
import json, pathlib, subprocess, sys
import pytest

pytest.importorskip("yaml")
SCRIPTS = pathlib.Path(__file__).resolve().parent.parent


def cli(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "qt_verify.py"), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout.strip().splitlines()[-1]) | {"rc": r.returncode}


def make(tmp: pathlib.Path, yaml_text: str, rep: dict | None) -> pathlib.Path:
    q = tmp / "g" / "quicktest"
    (q / "qt-report").mkdir(parents=True)
    (q / "quicktest.yaml").write_text(yaml_text, encoding="utf-8")
    if rep is not None:
        (q / "qt-report" / "rtp-report.json").write_text(json.dumps(rep), encoding="utf-8")
    return q


REP = {"spins": 10_000_000, "rtp_total": 0.9998, "games": {"Free": {"freq": 293.2}, "Total": {"rtp": 0.9998}}}


def test_pass_inconclusive_without_feel(tmp_path):
    r = cli("--dir", make(tmp_path, "qt_route: existing-report\ntarget_rtp: 1.0\nrtp_tolerance: 0.005\n", REP))
    assert r["rc"] == 0 and r["data"]["verdict"] == "inconclusive"


def test_rtp_out_of_tolerance_blocks(tmp_path):
    r = cli("--dir", make(tmp_path, "qt_route: existing-report\ntarget_rtp: 0.95\nrtp_tolerance: 0.005\n", REP))
    assert r["rc"] == 3 and any(e["rule"] == "QV-GATE" for e in r["data"]["errors"])


def test_route_and_schema_required(tmp_path):
    r = cli("--dir", make(tmp_path, "target_rtp: 1.0\n", None))
    rules = {e["rule"] for e in r["data"]["errors"]}
    assert r["rc"] == 3 and rules == {"QV-ROUTE", "QV-SCHEMA"}


def test_total_rtp_fallback_and_small_sample_warns(tmp_path):
    rep = {"spins": 1000, "games": {"Total": {"rtp": 1.0}}}
    r = cli("--dir", make(tmp_path, "qt_route: existing-report\ntarget_rtp: 1.0\n", rep))
    assert r["rc"] == 0 and any(w["rule"] == "QV-SAMPLE" for w in r["data"]["warnings"])
