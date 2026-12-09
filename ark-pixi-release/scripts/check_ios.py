"""iOS 檢查（規格 §3D 的 V1 部分）：專案結構與設定靜態檢查＋Xcode 工具鏈。

- 靜態（任何系統都能跑）：ios/ 專案、workspace／scheme 偵測、Deployment Target、Bundle ID、Team、
  Info.plist、PrivacyInfo.xcprivacy、ATS
- 工具鏈（只在 macOS）：Xcode 版本、xcode-select、iPhoneOS SDK；非 macOS 回 SKIP（不是通過）
Archive／IPA／簽章驗證屬 V2。
"""
from __future__ import annotations

import platform
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rg_lib import BLOCK, INFO, PASS, SKIP, WARN, Context, Finding, cli_single, expected, run_cmd, version_satisfies  # noqa: E402

P = "ios"


def _f(id_, level, msg, cat="project", **kw) -> Finding:
    return Finding(id_, "ios", level, msg, cat, platform=P, **kw)


def detect_workspace(ios_dir: Path) -> list[Path]:
    """找 .xcworkspace（排除 .xcodeproj 裡面的 project.xcworkspace）。"""
    return sorted(p for p in ios_dir.rglob("*.xcworkspace") if ".xcodeproj" not in str(p) and "Pods" not in p.parts)


def detect_schemes(ios_dir: Path) -> list[str]:
    """macOS 用 xcodebuild -list；其他系統讀共享 scheme 檔名。"""
    return sorted({p.stem for p in ios_dir.rglob("xcshareddata/xcschemes/*.xcscheme") if "Pods" not in p.parts})


def pbx_values(pbx: str, key: str) -> list[str]:
    return [v.strip().strip('"') for v in re.findall(rf"\b{key}\s*=\s*([^;]+);", pbx)]


def check_static(ctx: Context) -> list[Finding]:
    out: list[Finding] = []
    icfg = ctx.config.get("ios", {})
    ios_dir = ctx.root / "ios"
    if not ios_dir.is_dir():
        return [_f("IOS-001", BLOCK, "沒有 ios/ 原生專案（還沒加 iOS 平台）",
                   fix="接好 Capacitor 後 `npx cap add ios`（Gate 不代執行），再重跑檢查")]
    out.append(_f("IOS-001", PASS, "有 ios/ 原生專案"))

    ws = detect_workspace(ios_dir)
    want_ws = icfg.get("workspace")
    rels = [str(p.relative_to(ctx.root)) for p in ws]
    if not ws:
        out.append(_f("IOS-002", BLOCK, "偵測不到 .xcworkspace", "project", fix="`npx cap sync ios`（會跑 pod install 產生 workspace）"))
    elif want_ws and want_ws not in rels:
        out.append(_f("IOS-002", BLOCK, f"設定檔 workspace＝{want_ws}，實際偵測到 {rels}", "project",
                      fix=f"ios.workspace 改成 {rels[0]}（或設 null 讓 Gate 自動偵測）"))
    else:
        out.append(_f("IOS-002", PASS, f"workspace＝{want_ws or rels[0]}"))

    schemes = detect_schemes(ios_dir)
    want_sc = icfg.get("scheme")
    if schemes and want_sc and want_sc not in schemes:
        out.append(_f("IOS-003", BLOCK, f"設定檔 scheme＝{want_sc}，共享 scheme 只有 {schemes}", "project",
                      fix=f"ios.scheme 改成 {schemes[0]}，或在 Xcode 把 scheme 勾成 Shared"))
    elif not schemes:
        out.append(_f("IOS-003", WARN, "找不到共享 scheme（CI 需要 Shared scheme）", "project",
                      fix="Xcode → Manage Schemes → 勾 Shared，並提交 xcshareddata"))
    else:
        out.append(_f("IOS-003", PASS, f"scheme＝{want_sc or schemes[0]}"))

    pbx_files = [p for p in ios_dir.rglob("project.pbxproj") if "Pods" not in p.parts]
    if not pbx_files:
        out.append(_f("IOS-004", BLOCK, "找不到 project.pbxproj", "project", fix="確認 ios/ 是完整的 Xcode 專案"))
        return out
    pbx = pbx_files[0].read_text(encoding="utf-8", errors="replace")

    want_dt = icfg.get("deploymentTarget") or expected(ctx, "iosDeploymentTarget")
    dts = pbx_values(pbx, "IPHONEOS_DEPLOYMENT_TARGET")
    low = [d for d in dts if version_satisfies(d, f">={want_dt}") is False]
    if not dts:
        out.append(_f("IOS-005", WARN, "pbxproj 沒有 IPHONEOS_DEPLOYMENT_TARGET", "project", fix=f"設成 {want_dt}"))
    elif low:
        out.append(_f("IOS-005", BLOCK, f"Deployment Target 有低於 {want_dt} 的設定：{sorted(set(low))}", "version",
                      fix=f"全部 build configuration 改成 {want_dt}（Capacitor 9 基準）"))
    else:
        out.append(_f("IOS-005", PASS, f"Deployment Target {sorted(set(dts))} ≥ {want_dt}"))

    bids = sorted(set(pbx_values(pbx, "PRODUCT_BUNDLE_IDENTIFIER")))
    want_bid = icfg.get("bundleId")
    if not bids:
        out.append(_f("IOS-006", BLOCK, "沒有 PRODUCT_BUNDLE_IDENTIFIER", "project", fix="在 Xcode 設定 Bundle Identifier"))
    elif not want_bid:
        out.append(_f("IOS-006", WARN, f"設定檔沒寫 ios.bundleId，無法比對（專案是 {bids}）", "project",
                      fix=f"ios.bundleId 填商店登記的 ID（例如 {bids[0]}）"))
    elif want_bid not in bids:
        out.append(_f("IOS-006", BLOCK, f"Bundle ID {bids} 不含預期 {want_bid}", "project", fix=f"改成 {want_bid}"))
    else:
        out.append(_f("IOS-006", PASS, f"Bundle ID＝{want_bid}"))

    teams = sorted(set(t for t in pbx_values(pbx, "DEVELOPMENT_TEAM") if t))
    if not teams:
        out.append(_f("IOS-007", WARN, "pbxproj 沒有 DEVELOPMENT_TEAM（Release 簽章需要）", "signing",
                      fix="CI 以 `DEVELOPMENT_TEAM=$IOS_TEAM_ID` 傳入，或在 Xcode 設定 Team；Team ID 不寫進設定檔"))
    else:
        out.append(_f("IOS-007", PASS, f"已設定 Signing Team（{len(teams)} 組）", "signing"))

    plists = [p for p in ios_dir.rglob("Info.plist") if "Pods" not in p.parts and "build" not in p.parts]
    if not plists:
        out.append(_f("IOS-008", BLOCK, "找不到 App 的 Info.plist", "project", fix="確認 ios/App/App/Info.plist 存在"))
    else:
        txt = plists[0].read_text(encoding="utf-8", errors="replace")
        if re.search(r"<key>NSAllowsArbitraryLoads</key>\s*<true/>", txt):
            out.append(_f("IOS-009", BLOCK, "Info.plist 全域關閉 ATS（NSAllowsArbitraryLoads＝true）", "project",
                          fix="拿掉 NSAllowsArbitraryLoads，連線一律 HTTPS／WSS"))
        usage = re.findall(r"<key>(NS\w+UsageDescription)</key>", txt)
        out.append(_f("IOS-008", INFO if usage else PASS,
                      f"Info.plist 權限描述：{usage}（人工確認都有實際用到）" if usage else "Info.plist 沒有權限描述"))
    if not [p for p in ios_dir.rglob("PrivacyInfo.xcprivacy") if "Pods" not in p.parts]:
        out.append(_f("IOS-010", WARN, "沒有 App 的 PrivacyInfo.xcprivacy（Apple 上架需要）", "store",
                      fix="在 App target 加 PrivacyInfo.xcprivacy，列出用到的 API 原因"))
    return out


def check_toolchain(ctx: Context) -> list[Finding]:
    if platform.system() != "Darwin":
        return [_f("IOS-100", SKIP, f"目前在 {platform.system()}；Xcode／iPhoneOS SDK／簽章只能在 macOS 檢查",
                   fix="在 macOS runner 重跑 `check_ios.py`（V1 其餘靜態檢查已完成）")]
    out: list[Finding] = []
    want = expected(ctx, "xcode")
    rc, text = run_cmd(["xcodebuild", "-version"])
    if rc != 0:
        return [_f("IOS-101", BLOCK, "xcodebuild 無法執行", "version", evidence=text[:200],
                   fix="安裝 Xcode 並 `sudo xcode-select -s /Applications/Xcode.app`")]
    ok = version_satisfies(text, want)
    out.append(_f("IOS-101", PASS if ok is not False else BLOCK, f"{text.splitlines()[0]}（基準 {want}）", "version",
                  fix="" if ok is not False else f"升級到 Xcode {want}"))
    rc, path = run_cmd(["xcode-select", "-p"])
    out.append(_f("IOS-102", PASS if rc == 0 else BLOCK, f"xcode-select：{path or '未設定'}", "version",
                  fix="" if rc == 0 else "sudo xcode-select -s /Applications/Xcode.app"))
    rc, sdk = run_cmd(["xcrun", "--sdk", "iphoneos", "--show-sdk-version"])
    want_sdk = expected(ctx, "iosSdk")
    ok = version_satisfies(sdk, want_sdk) if rc == 0 else False
    out.append(_f("IOS-103", PASS if ok is not False else BLOCK, f"iPhoneOS SDK {sdk or '讀不到'}（基準 {want_sdk}）", "store",
                  fix="" if ok is not False else f"改用含 iOS {want_sdk} SDK 的 Xcode（Apple 現行提交要求）"))
    return out


def run(ctx: Context) -> list[Finding]:
    if not ctx.platform_enabled("ios"):
        return [_f("IOS-000", INFO, "iOS 停用（DISABLED）")]
    return check_static(ctx) + check_toolchain(ctx)


if __name__ == "__main__":
    sys.exit(cli_single(run, "ark-pixi-release iOS 檢查"))
