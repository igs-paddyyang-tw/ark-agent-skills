#!/usr/bin/env python3
"""qt_verify — 自有快測引擎（還原件）的既有報告驗證：不跑範本 Go 引擎，只驗已正規化的 rtp-report.json。

適用：quicktest.yaml 宣告 `qt_route: existing-report` 的款（還原已上線件，有自己的 Python／舊 Go／C++ 快測引擎，
     ④ 走「正規化既有報告成標準 rtp-report.json」，見 references/restore-stages-sop.md）。
檢查（不改任何檔）：
  QV-SCHEMA   rtp-report.json 可讀、有 spins、rtp_total（或 games.Total.rtp）、games → 缺則 error
  QV-ROUTE    quicktest.yaml 沒宣告 qt_route: existing-report → error（範本款請走 qt_lint／qt_run）
  QV-GATE     以 qt_report 同一套三向規則重算（rtp 對 target_rtp±tolerance、feel、config-spec 第③向）
              → verdict rejected 為 error；inconclusive 只提醒（照 qt_run 慣例，回報數值不下結論）
  QV-SAMPLE   spins < 1e7 → warning（P2）
  QV-STALE    報告內記錄的 verdict 與重算不同 → warning（報告是舊規則或舊目標算的）
用法: python qt_verify.py --dir data/slot/<slug>/quicktest [--report qt-report/rtp-report.json] [--targets quicktest.yaml] [--config-spec …]
exit: 0 通過（含 inconclusive）／2 BAD_INPUT／3 GATE_BLOCKED（error）
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qt_common as C  # noqa: E402
import qt_report as R  # noqa: E402

ROUTE = "existing-report"
MIN_SPINS = 10_000_000


def main() -> None:
    ap = argparse.ArgumentParser(description="自有快測引擎：驗證既有 rtp-report.json（不跑範本）")
    ap.add_argument("--dir", required=True, help="data/slot/<slug>/quicktest")
    ap.add_argument("--report", default="qt-report/rtp-report.json", help="相對 --dir")
    ap.add_argument("--targets", default="quicktest.yaml", help="相對 --dir")
    ap.add_argument("--config-spec", help="預設往上找 spec/config-spec.yaml")
    a = ap.parse_args()
    d = pathlib.Path(a.dir)
    rp, tp = d / a.report, d / a.targets
    if not tp.is_file():
        C.fail("BAD_INPUT", f"找不到 {tp}")
    targets = C.yaml_load(tp)
    errors, warnings = [], []
    if str(targets.get("qt_route") or "") != ROUTE:
        errors.append({"rule": "QV-ROUTE", "msg": f"quicktest.yaml 沒宣告 qt_route: {ROUTE}；範本款請走 qt_lint／qt_run"})
    rep = None
    if not rp.is_file():
        errors.append({"rule": "QV-SCHEMA", "msg": f"缺 {rp}（自有引擎要先正規化成標準 rtp-report.json）"})
    else:
        try:
            rep = json.loads(rp.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            errors.append({"rule": "QV-SCHEMA", "msg": f"rtp-report.json 無法解析：{e}"})
    data: dict = {"report": rp.as_posix(), "targets": tp.as_posix(), "route": targets.get("qt_route")}
    if rep is not None:
        games = rep.get("games") or {}
        if rep.get("rtp_total") is None and (games.get("Total") or {}).get("rtp") is not None:
            rep["rtp_total"] = games["Total"]["rtp"]
        miss = [k for k in ("spins", "rtp_total") if rep.get(k) is None] + ([] if games else ["games"])
        if miss:
            errors.append({"rule": "QV-SCHEMA", "msg": "rtp-report.json 缺 " + "、".join(miss)})
        else:
            rep.setdefault("games", games)
            found = R.discover(rp)
            cs_p = pathlib.Path(a.config_spec) if a.config_spec else found.get("config_spec")
            cfg = C.yaml_load(cs_p) if cs_p else None
            g = R.gate(rep, targets, cfg, config_spec_dir=cs_p.resolve().parent if cs_p else None)
            data.update(verdict=g["verdict"], checks=[{"id": c["id"], "status": c["status"], "msg": c.get("msg", "")} for c in g["checks"]],
                        rtp_total=rep["rtp_total"], spins=rep["spins"], config_spec=cs_p.as_posix() if cs_p else None,
                        engine=rep.get("engine") or targets.get("engine"))
            if g["verdict"] == "rejected":
                bad = [c for c in g["checks"] if c["status"] == "FAIL"]
                errors.append({"rule": "QV-GATE", "msg": "三向 rejected：" + "；".join(c.get("msg", c["id"]) for c in bad)})
            elif g["verdict"] == "inconclusive":
                warnings.append({"rule": "QV-GATE", "msg": "三向 inconclusive：" + "；".join(c.get("msg", c["id"]) for c in g["checks"] if c["status"] == "SKIP")})
            if int(rep["spins"]) < MIN_SPINS:
                warnings.append({"rule": "QV-SAMPLE", "msg": f"樣本 {rep['spins']:,} < 1e7（P2）"})
            old = (rep.get("gate") or {}).get("verdict")
            if old and old != g["verdict"]:
                warnings.append({"rule": "QV-STALE", "msg": f"報告內記錄 verdict={old}，以現行目標重算為 {g['verdict']}"})
    data.update(errors=errors, warnings=warnings)
    if errors:
        C.fail("GATE_BLOCKED", f"qt_verify：{len(errors)} 個 error", "見 data.errors", data)
    data["delivery"] = f"既有報告驗證｜verdict {data.get('verdict')}｜RTP {data.get('rtp_total'):.4%}｜{data.get('spins'):,} 局｜warning {len(warnings)}"
    C.emit(data, {"stage": "qt_verify"})


if __name__ == "__main__":
    main()
