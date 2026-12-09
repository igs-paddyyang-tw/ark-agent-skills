"""V1 Compatibility Gate 總入口（mode=check）：依序跑全部檢查，寫報告，回統一退出碼。

不建置、不安裝、不修改專案；輸出只寫到 --out（預設 release-output/）。
退出碼：0 COMPATIBLE、1 一般、2 版本、5 簽章、6 上架、7 設定、8 無法判斷（UNVERIFIED，規格 Q-7 待定）。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_android  # noqa: E402
import check_capacitor  # noqa: E402
import check_dependencies  # noqa: E402
import check_ios  # noqa: E402
import check_versions  # noqa: E402
import check_vite  # noqa: E402
from rg_lib import EXIT_CODES, PASS, load_context, write_reports  # noqa: E402

CHECKS = [check_versions, check_dependencies, check_vite, check_capacitor, check_ios, check_android]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ark-pixi-release V1 Compatibility Gate（只檢查）")
    ap.add_argument("--config", required=True, help="release-config.json")
    ap.add_argument("--out", default="release-output", help="報告輸出目錄（不要放在專案裡）")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    ctx, found = load_context(a.config)
    if ctx is None:
        for f in found:
            print(f"{f.level} {f.id} {f.message} → {f.fix}")
        print(f"Overall: NOT READY（設定檔錯誤，exit {EXIT_CODES['config']}）")
        return EXIT_CODES["config"]
    ctx.add(*[f for f in found if f.level != PASS])
    for mod in CHECKS:
        ctx.add(*mod.run(ctx))
    out = Path(a.out).resolve()
    state, code = write_reports(ctx, out, mode="check")
    if not a.quiet:
        print((out / "reports" / "release-summary.md").read_text(encoding="utf-8"))
    print(f"Overall: {state}（exit {code}）報告：{out / 'reports'}")
    return code


if __name__ == "__main__":
    sys.exit(main())
