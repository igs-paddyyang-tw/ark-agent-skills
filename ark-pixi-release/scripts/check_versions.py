"""版本檢查（規格 §1、§3A）：工具鏈（Node／套件管理器）與依賴（PixiJS／Vite／Capacitor）對基準。

🔴 依賴版本只認 lockfile 的實際解析版本，不只看 package.json 宣告。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rg_lib import BLOCK, INFO, PASS, SKIP, WARN, Context, Finding, cli_single, declared_deps, expected  # noqa: E402
from rg_lib import package_json, package_manager, resolved_version, run_cmd, version_satisfies, web_sources  # noqa: E402

CAP_PKGS = ["@capacitor/core", "@capacitor/cli", "@capacitor/ios", "@capacitor/android"]


def check_tools(ctx: Context) -> list[Finding]:
    """Node 與套件管理器版本。"""
    out: list[Finding] = []
    pm = package_manager(ctx)
    for tool in ("node", pm):
        want = expected(ctx, tool)
        rc, text = run_cmd([tool, "--version"])
        if rc == 127:
            hint = "安裝 Node 24（建議用 nvm／fnm）" if tool == "node" else f"安裝 {tool}（corepack enable 後 `corepack prepare {tool}@<版本> --activate`）"
            out.append(Finding(f"VER-{tool.upper()}-0", "versions", BLOCK, f"找不到 `{tool}` 指令", "version",
                               evidence=f"專案套件管理器＝{pm}" if tool == pm else "", fix=hint))
            continue
        ok = version_satisfies(text, want)
        if ok is None:
            out.append(Finding(f"VER-{tool.upper()}-1", "versions", PASS, f"{tool} {text}（未設定基準，不比對）", "version"))
        elif ok:
            out.append(Finding(f"VER-{tool.upper()}-1", "versions", PASS, f"{tool} {text} 符合 {want}", "version"))
        else:
            out.append(Finding(f"VER-{tool.upper()}-1", "versions", BLOCK, f"{tool} {text} 不符合基準 {want}", "version",
                               evidence=f"{tool} --version → {text}", fix=f"改用 {tool} {want}"))
    return out


def _pixi_vite(ctx: Context, label: str = "", optional_pixi: bool = False) -> list[Finding]:
    """單一專案的 PixiJS／Vite 解析版本；label＝多來源模式的來源名稱（寫進訊息）。"""
    out: list[Finding] = []
    deps = declared_deps(package_json(ctx))
    gate = (ctx.config.get("gates", {}) or {}).get("pixiVite", "block").lower()
    level_pv = WARN if gate == "warning" else BLOCK
    tag = f"［{label}］" if label else ""
    for key, pkg in (("pixi", "pixi.js"), ("vite", "vite")):
        want = expected(ctx, key)
        ver, src = resolved_version(ctx, pkg)
        if pkg not in deps and ver is None:
            if key == "pixi" and optional_pixi:
                out.append(Finding("VER-PIXI-0", "versions", INFO, f"{tag}不用 PixiJS（不檢查）", "version"))
                continue
            out.append(Finding(f"VER-{key.upper()}-0", "versions", BLOCK, f"{tag}專案沒有依賴 `{pkg}`", "version",
                               fix=f"確認 project.root 指到遊戲目錄；App 殼打包多個專案時改用 web.sources 列出各遊戲目錄；或在 package.json 加上 {pkg}"))
            continue
        if ver is None:
            out.append(Finding(f"VER-{key.upper()}-0", "versions", BLOCK, f"{tag}`{pkg}` 宣告 {deps.get(pkg)}，但 lockfile／node_modules 讀不到解析版本", "version",
                               evidence=src, fix="執行一次乾淨安裝（npm ci／pnpm install --frozen-lockfile）讓 lockfile 落地"))
            continue
        ok = version_satisfies(ver, want)
        if ok is False:
            out.append(Finding(f"VER-{key.upper()}-1", "versions", level_pv, f"{tag}{pkg} {ver} 不在相容性測試線 {want}", "version",
                               evidence=f"來源：{src}；宣告 {deps.get(pkg, '—')}",
                               fix=f"另開升級變更把 {pkg} 升到 {want} 並跑回歸測試（Gate 不自動升級）"))
        else:
            out.append(Finding(f"VER-{key.upper()}-1", "versions", PASS, f"{tag}{pkg} {ver} 符合 {want}", "version", evidence=src))
    return out


def check_deps(ctx: Context) -> list[Finding]:
    """PixiJS／Vite（單一專案或 web.sources 逐一）＋ Capacitor（App 殼＝project.root）實際解析版本。"""
    sources, errs = web_sources(ctx)
    if sources:
        out: list[Finding] = list(errs)
        for name, sub in sources:
            out += _pixi_vite(sub, name, optional_pixi=True)
        if not any(f.id == "VER-PIXI-1" for f in out):
            out.append(Finding("VER-PIXI-0", "versions", BLOCK, "web.sources 裡沒有任何一個依賴 `pixi.js`", "version",
                               fix="確認 web.sources 列的是遊戲目錄（不是只有大廳）"))
    else:
        out = list(errs) + _pixi_vite(ctx)

    native = ctx.platform_enabled("ios") or ctx.platform_enabled("android")
    want_cap = expected(ctx, "capacitor")
    need = ["@capacitor/core", "@capacitor/cli"]
    need += ["@capacitor/ios"] if ctx.platform_enabled("ios") else []
    need += ["@capacitor/android"] if ctx.platform_enabled("android") else []
    majors = {}
    for pkg in CAP_PKGS:
        ver, src = resolved_version(ctx, pkg)
        if ver is None:
            if native and pkg in need:
                out.append(Finding(f"VER-CAP-0-{pkg.split('/')[1]}", "versions", BLOCK, f"未安裝 `{pkg}`（啟用了原生平台）", "version",
                                   platform="ios" if pkg.endswith("ios") else "android" if pkg.endswith("android") else "common",
                                   fix=f"安裝 {pkg}@{want_cap}（Gate 不代裝；`npm i {pkg}@{want_cap}` 後 `npx cap add`）"))
            continue
        majors[pkg] = ver
        if version_satisfies(ver, want_cap) is False:
            out.append(Finding("VER-CAP-1", "versions", BLOCK, f"{pkg} {ver} 不符合 Capacitor 基準 {want_cap}", "version",
                               evidence=src, fix=f"把所有 @capacitor/* 統一到 {want_cap}"))
    if len({(v.split('.')[0]) for v in majors.values()}) > 1:
        out.append(Finding("VER-CAP-2", "versions", BLOCK, "@capacitor/* 主版本不一致", "version",
                           evidence=", ".join(f"{k}={v}" for k, v in majors.items()),
                           fix=f"全部統一到 {want_cap}"))
    if not native and not majors:
        out.append(Finding("VER-CAP-9", "versions", SKIP, "iOS／Android 都停用，不檢查 Capacitor", "version", platform="web"))
    return out


def run(ctx: Context) -> list[Finding]:
    return check_tools(ctx) + check_deps(ctx)


if __name__ == "__main__":
    sys.exit(cli_single(run, "ark-pixi-release 版本檢查（工具鏈＋依賴）"))
