"""Capacitor 設定檢查（規格 §3C2）：設定檔存在、webDir、正式版不得有 server.url／cleartext、appId 一致。

capacitor.config.ts 用文字比對（不執行 TypeScript）。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rg_lib import BLOCK, PASS, SKIP, Context, Finding, cli_single  # noqa: E402

NAMES = ["capacitor.config.json", "capacitor.config.ts", "capacitor.config.js"]


def _read(path: Path) -> dict:
    """回 {appId, webDir, server_url, cleartext}；ts／js 用正規表示式取值。"""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        try:
            d = json.loads(text)
        except json.JSONDecodeError:
            return {"_error": "JSON 格式錯誤"}
        srv = d.get("server", {}) or {}
        return {"appId": d.get("appId"), "webDir": d.get("webDir"), "server_url": srv.get("url"), "cleartext": srv.get("cleartext")}
    code = re.sub(r"//.*", "", text)

    def get(key):
        m = re.search(rf"\b{key}\s*:\s*(['\"`])(.*?)\1", code)
        return m.group(2) if m else None

    srv = re.search(r"server\s*:\s*\{(.*?)\}", code, re.S)
    srv_text = srv.group(1) if srv else ""
    url = re.search(r"\burl\s*:\s*(['\"`])(.*?)\1", srv_text)
    clear = re.search(r"cleartext\s*:\s*(true|false)", srv_text)
    return {"appId": get("appId"), "webDir": get("webDir"), "server_url": url.group(2) if url else None,
            "cleartext": (clear.group(1) == "true") if clear else None}


def run(ctx: Context) -> list[Finding]:
    if not (ctx.platform_enabled("ios") or ctx.platform_enabled("android")):
        return [Finding("CAP-000", "capacitor", SKIP, "iOS／Android 都停用，不檢查 Capacitor 設定", "project", platform="web")]
    cfg = next((ctx.root / n for n in NAMES if (ctx.root / n).is_file()), None)
    if cfg is None:
        return [Finding("CAP-001", "capacitor", BLOCK, "找不到 capacitor.config（專案還沒接 Capacitor）", "project",
                        fix="在遊戲目錄 `npx cap init <名稱> <appId> --web-dir <outputDir>`（Gate 不代執行）")]
    d = _read(cfg)
    if "_error" in d:
        return [Finding("CAP-001", "capacitor", BLOCK, f"{cfg.name}：{d['_error']}", "project", fix="修正 JSON 語法")]
    out = [Finding("CAP-001", "capacitor", PASS, f"Capacitor 設定：{cfg.name}", "project")]
    want_dir = ctx.config.get("web", {}).get("outputDir", "dist")
    if (d.get("webDir") or "").rstrip("/") != want_dir.rstrip("/"):
        out.append(Finding("CAP-002", "capacitor", BLOCK, f"webDir＝{d.get('webDir')}，應指向 Vite 輸出 {want_dir}", "project",
                           fix=f"webDir 改成 '{want_dir}'"))
    if d.get("server_url"):
        out.append(Finding("CAP-003", "capacitor", BLOCK, "設定了 server.url（live reload 用，正式版不得存在）", "project",
                           evidence=d["server_url"], fix="正式建置移除 server.url（改用環境變數只在開發時加）"))
    if d.get("cleartext"):
        out.append(Finding("CAP-004", "capacitor", BLOCK, "server.cleartext＝true（允許明文 HTTP）", "project",
                           fix="正式版拿掉 cleartext，連線一律 HTTPS／WSS"))
    want_ids = {ctx.config.get("android", {}).get("applicationId"), ctx.config.get("ios", {}).get("bundleId")} - {None}
    if not d.get("appId"):
        out.append(Finding("CAP-005", "capacitor", BLOCK, "appId 是空的", "project", fix="填入商店登記的 appId"))
    elif want_ids and d["appId"] not in want_ids:
        out.append(Finding("CAP-005", "capacitor", BLOCK, f"appId＝{d['appId']}，與設定檔預期 {sorted(want_ids)} 不一致", "project",
                           fix="以商店登記的 ID 為準，兩邊改成一致"))
    if len(out) == 1:
        out.append(Finding("CAP-002", "capacitor", PASS, f"webDir／server／appId 正確（appId＝{d.get('appId')}）", "project"))
    return out


if __name__ == "__main__":
    sys.exit(cli_single(run, "ark-pixi-release Capacitor 設定檢查"))
