"""依賴與工作樹檢查（規格 §3A）：lockfile 存在與一致、版本範圍、Release 相關設定是否有未提交變更。

不執行安裝；`npm ci` 可重現性屬 V2（建置）。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rg_lib import BLOCK, PASS, WARN, Context, Finding, cli_single, declared_deps, is_range  # noqa: E402
from rg_lib import locked_versions, lockfile, package_json, package_manager, run_cmd  # noqa: E402

KEY_PKGS = ["pixi.js", "vite", "@capacitor/core", "@capacitor/cli", "@capacitor/ios", "@capacitor/android"]
RELEASE_FILES = ["package.json", "capacitor.config.json", "capacitor.config.ts", "vite.config.ts", "vite.config.js",
                 "ios/App/App/Info.plist", "ios/App/App.xcodeproj/project.pbxproj",
                 "android/app/build.gradle", "android/variables.gradle", "android/app/src/main/AndroidManifest.xml"]


def run(ctx: Context) -> list[Finding]:
    out: list[Finding] = []
    pm = package_manager(ctx)
    lock = lockfile(ctx)
    if lock is None:
        out.append(Finding("DEP-001", "dependencies", BLOCK, f"找不到 {pm} 的 lockfile", "general",
                           fix=f"在專案（或 workspace 根）執行一次 {pm} install 並提交 lockfile"))
        return out
    out.append(Finding("DEP-001", "dependencies", PASS, f"lockfile：{lock}", "general"))

    deps = declared_deps(package_json(ctx))
    locked = locked_versions(ctx)
    if lock.name == "pnpm-lock.yaml":
        # pnpm importer 有 specifier，可直接比對宣告與 lockfile 是否同步
        for name, spec in deps.items():
            lv = locked.get(name)
            if lv is None:
                out.append(Finding("DEP-002", "dependencies", BLOCK, f"`{name}` 在 package.json 但不在 lockfile", "general",
                                   evidence=f"宣告 {spec}", fix=f"{pm} install 後提交 lockfile"))
            elif lv.get("specifier") and lv["specifier"] != spec:
                out.append(Finding("DEP-002", "dependencies", BLOCK, f"`{name}` 宣告 {spec}，lockfile 記 {lv['specifier']}", "general",
                                   fix=f"{pm} install 讓 lockfile 與 package.json 一致後提交"))
    else:
        missing = [n for n in deps if n not in locked]
        if missing:
            out.append(Finding("DEP-002", "dependencies", BLOCK, f"{len(missing)} 個依賴不在 lockfile", "general",
                               evidence=", ".join(missing[:8]), fix=f"{pm} install 後提交 lockfile"))
    if not any(f.id == "DEP-002" for f in out):
        out.append(Finding("DEP-002", "dependencies", PASS, "package.json 與 lockfile 一致", "general"))

    ranged = [f"{n}@{deps[n]}" for n in KEY_PKGS if n in deps and is_range(deps[n])]
    if ranged:
        out.append(Finding("DEP-003", "dependencies", WARN, "關鍵依賴用版本範圍宣告", "general",
                           evidence=", ".join(ranged), fix="Release 依賴改成精確版本（拿掉 ^／~），升級另開變更"))

    rc, text = run_cmd(["git", "-C", str(ctx.root), "status", "--porcelain", "--", *RELEASE_FILES])
    if rc == 0 and text:
        out.append(Finding("DEP-004", "dependencies", BLOCK, "Release 相關設定有未提交變更", "general",
                           evidence=text.replace("\n", "；")[:300], fix="先提交或還原這些檔案，Release 只從乾淨的 commit 建"))
    elif rc == 0:
        out.append(Finding("DEP-004", "dependencies", PASS, "Release 相關設定沒有未提交變更", "general"))
    else:
        out.append(Finding("DEP-004", "dependencies", WARN, "不是 git 工作樹，無法確認未提交變更", "general",
                           fix="Release 應從 git commit 建置，才能追溯"))
    return out


if __name__ == "__main__":
    sys.exit(cli_single(run, "ark-pixi-release 依賴與工作樹檢查"))
