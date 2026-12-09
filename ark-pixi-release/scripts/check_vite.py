"""Vite 設定靜態檢查（規格 §3C 的 V1 部分）：base、sourcemap、server.fs.allow、輸出目錄。

只讀 vite.config 文字，不執行建置；實際 dist 靜態伺服測試在 V2。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rg_lib import BLOCK, INFO, PASS, SKIP, WARN, Context, Finding, cli_single, web_sources  # noqa: E402

NAMES = ["vite.config.ts", "vite.config.mts", "vite.config.js", "vite.config.mjs"]


def run(ctx: Context) -> list[Finding]:
    if not ctx.platform_enabled("web") and not (ctx.platform_enabled("ios") or ctx.platform_enabled("android")):
        return [Finding("VITE-000", "vite", SKIP, "沒有啟用任何平台", "general", platform="web")]
    sources, _ = web_sources(ctx)  # 設定錯誤由 check_versions 回報，這裡不重複
    if not sources:
        return check_one(ctx)
    out: list[Finding] = []
    for name, sub in sources:
        for f in check_one(sub):
            f.message = f"［{name}］{f.message}"
            out.append(f)
    return out


def check_one(ctx: Context) -> list[Finding]:
    """單一 Vite 專案（ctx.root）的設定檢查；輸出目錄對 ctx.config.web.outputDir。"""
    out: list[Finding] = []
    cfg = next((ctx.root / n for n in NAMES if (ctx.root / n).is_file()), None)
    if cfg is None:
        return [Finding("VITE-001", "vite", BLOCK, "找不到 vite.config", "project", platform="web",
                        fix="在遊戲目錄建立 vite.config.ts（Vite 預設值不保證符合 App 打包）；App 殼本身不用 Vite 時，改用 web.sources 列出各遊戲目錄")]
    text = cfg.read_text(encoding="utf-8")
    code = re.sub(r"//.*", "", text)
    out.append(Finding("VITE-001", "vite", PASS, f"vite 設定：{cfg.name}", "project", platform="web"))

    native = ctx.platform_enabled("ios") or ctx.platform_enabled("android")
    m = re.search(r"\bbase\s*:\s*(['\"`])(.*?)\1", code)
    base = m.group(2) if m else None
    if native and base not in ("./", ""):
        out.append(Finding("VITE-002", "vite", BLOCK, f"原生 App 需要相對路徑 base，目前是 {base!r}（未設定＝'/'）" if base is not None
                           else "原生 App 需要相對路徑 base，目前未設定（預設 '/'）", "project", platform="web",
                           evidence=cfg.name, fix="App 建置改用 base: './'（Web 部署路徑可用環境變數分開）"))
    else:
        out.append(Finding("VITE-002", "vite", PASS if base is not None or not native else INFO,
                           f"base＝{base if base is not None else '（預設 /）'}", "project", platform="web"))

    if re.search(r"sourcemap\s*:\s*(true|['\"](inline|hidden)['\"])", code):
        out.append(Finding("VITE-003", "vite", BLOCK, "正式建置開了 sourcemap", "project", platform="web",
                           fix="build.sourcemap 設 false（防覆刻 pl-050：正式版不得有 sourcemap）"))
    elif re.search(r"sourcemap\s*:\s*(process\.env|import\.meta\.env)", code):
        out.append(Finding("VITE-003", "vite", WARN, "sourcemap 由環境變數控制", "project", platform="web",
                           evidence=re.search(r"sourcemap\s*:\s*([^,}]+)", code).group(1).strip()[:80],
                           fix="正式建置確認該變數未開啟；V2 會在 dist 掃 .map 與 sourceMappingURL"))
    else:
        out.append(Finding("VITE-003", "vite", PASS, "未開 sourcemap", "project", platform="web"))

    allow = re.search(r"fs\s*:\s*\{[^}]*allow\s*:\s*\[([^\]]*)\]", code, re.S)
    if allow and re.search(r"['\"](\.\./\.\./|/|~)", allow.group(1)):
        out.append(Finding("VITE-004", "vite", WARN, "server.fs.allow 放寬到專案外", "project", platform="web",
                           evidence=allow.group(1).strip()[:120], fix="只允許專案（或 workspace）內的路徑"))

    want = ctx.config.get("web", {}).get("outputDir", "dist")
    m = re.search(r"outDir\s*:\s*(['\"`])(.*?)\1", code)
    got = m.group(2) if m else "dist"
    if got.rstrip("/") != want.rstrip("/"):
        out.append(Finding("VITE-005", "vite", BLOCK, f"vite outDir＝{got}，設定檔 web.outputDir＝{want}", "project", platform="web",
                           fix=f"兩邊改成一致（Capacitor webDir 也要指向同一個目錄）"))
    else:
        out.append(Finding("VITE-005", "vite", PASS, f"輸出目錄＝{got}", "project", platform="web"))

    if re.search(r"https?://(localhost|127\.0\.0\.1)", code):
        out.append(Finding("VITE-006", "vite", WARN, "vite 設定含 localhost 網址", "project", platform="web",
                           fix="只放在 server（dev）區塊；確認不會進正式建置的 define／env"))
    return out


if __name__ == "__main__":
    sys.exit(cli_single(run, "ark-pixi-release Vite 設定靜態檢查"))
