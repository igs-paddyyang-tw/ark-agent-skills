"""Android 檢查（規格 §3E 的 V1 部分）：Gradle 設定靜態檢查＋SDK／JDK 工具鏈。

- 靜態：android/ 專案、applicationId、compileSdk／targetSdk／minSdk（含 Capacitor 的 variables.gradle）、
  Release 簽章設定（密碼不得寫死）、debuggable、明文流量
- 工具鏈：JDK、ANDROID_HOME、android-<compileSdk> 平台
🔴 Gradle 宣告只是 V1 預檢；Google Play 看的是**合併後 Manifest＋實際 AAB**，在 V2（IT-009）驗證。
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rg_lib import BLOCK, INFO, PASS, WARN, Context, Finding, cli_single, expected, run_cmd  # noqa: E402

P = "android"


def _f(id_, level, msg, cat="project", **kw) -> Finding:
    return Finding(id_, "android", level, msg, cat, platform=P, **kw)


def gradle_value(text: str, keys: list[str], variables: dict[str, str]) -> str | None:
    """取 `compileSdk 36`／`compileSdkVersion = 36`／`rootProject.ext.compileSdkVersion` 的實際值。"""
    for k in keys:
        m = re.search(rf"\b{k}\s*(?:=|\s)\s*([\w.\"']+)", text)
        if not m:
            continue
        raw = m.group(1).strip("\"'")
        ref = raw.split(".")[-1]
        if raw.startswith(("rootProject.ext.", "project.ext.")) or (not raw.isdigit() and ref in variables):
            return variables.get(ref)
        return raw
    return None


def check_static(ctx: Context) -> list[Finding]:
    out: list[Finding] = []
    acfg = ctx.config.get("android", {})
    adir = ctx.root / "android"
    if not adir.is_dir():
        return [_f("AND-001", BLOCK, "沒有 android/ 原生專案（還沒加 Android 平台）",
                   fix="接好 Capacitor 後 `npx cap add android`（Gate 不代執行），再重跑檢查")]
    app = next((adir / "app" / n for n in ("build.gradle", "build.gradle.kts") if (adir / "app" / n).is_file()), None)
    if app is None:
        return [_f("AND-002", BLOCK, "找不到 android/app/build.gradle", "project", fix="確認 android/ 是完整的 Gradle 專案")]
    out.append(_f("AND-001", PASS, f"Android 專案：{app.relative_to(ctx.root)}"))
    text = re.sub(r"//.*", "", app.read_text(encoding="utf-8"))
    variables: dict[str, str] = {}
    vg = adir / "variables.gradle"
    if vg.is_file():
        variables = dict(re.findall(r"(\w+)\s*=\s*['\"]?([\w.]+)['\"]?", vg.read_text(encoding="utf-8")))

    app_id = gradle_value(text, ["applicationId"], variables)
    want_id = acfg.get("applicationId")
    if not app_id:
        out.append(_f("AND-003", BLOCK, "applicationId 是空的", "project", fix="在 defaultConfig 設定 applicationId"))
    elif want_id and app_id != want_id:
        out.append(_f("AND-003", BLOCK, f"applicationId＝{app_id}，設定檔預期 {want_id}", "project",
                      fix=f"以商店登記為準，兩邊改成一致（{want_id}）"))
    else:
        out.append(_f("AND-003", PASS, f"applicationId＝{app_id}"))

    for key, gkeys, base_key in (("compileSdk", ["compileSdk", "compileSdkVersion"], "androidCompileSdk"),
                                 ("targetSdk", ["targetSdk", "targetSdkVersion"], "androidTargetSdk")):
        val = gradle_value(text, gkeys, variables)
        want = acfg.get(key) or expected(ctx, base_key)
        if val is None or not str(val).isdigit():
            out.append(_f(f"AND-{key}", BLOCK, f"讀不到 {key}（{val}）", "project", fix=f"在 Gradle 明確設定 {key} {want}"))
        elif int(val) < int(want):
            out.append(_f(f"AND-{key}", BLOCK, f"{key}＝{val}，低於 {want}", "version",
                          fix=f"改成 {want}（Capacitor 專案改 android/variables.gradle）；Google Play 門檻見規格 §1"))
        else:
            out.append(_f(f"AND-{key}", PASS, f"{key}＝{val} ≥ {want}（Gradle 宣告；合併後 Manifest 在 V2 驗）", "version"))
    mn = gradle_value(text, ["minSdk", "minSdkVersion"], variables)
    want_min = acfg.get("minSdk") or expected(ctx, "androidMinSdk")
    if mn and str(mn).isdigit() and want_min and int(mn) < int(want_min):
        out.append(_f("AND-minSdk", BLOCK, f"minSdk＝{mn}，低於 Capacitor 9 支援下限 {want_min}", "version",
                      fix=f"改成 {want_min} 以上"))
    elif mn:
        out.append(_f("AND-minSdk", PASS, f"minSdk＝{mn}", "version"))

    sign = re.search(r"signingConfigs\s*\{.*?\brelease\b\s*\{(.*?)\}", text, re.S)
    if not sign:
        out.append(_f("AND-010", WARN, "沒有 release 簽章設定（signingConfigs.release）", "signing",
                      fix="參考 templates/android-signing.gradle.example，密碼與金鑰路徑從環境變數讀"))
    else:
        body = sign.group(1)
        literal = re.findall(r"(storePassword|keyPassword)\s*=?\s*['\"]([^'\"$]+)['\"]", body)
        if literal:
            out.append(_f("AND-011", BLOCK, f"簽章密碼寫死在 Gradle（{', '.join(k for k, _ in literal)}）", "signing",
                          evidence="（值已遮蔽）", fix="改成 System.getenv(\"ANDROID_KEYSTORE_PASSWORD\") 之類，值放 CI Secrets"))
        else:
            out.append(_f("AND-010", PASS, "release 簽章設定存在，密碼不是寫死的", "signing"))
    rel = re.search(r"buildTypes\s*\{.*?\brelease\b\s*\{(.*?)\}", text, re.S)
    if rel and re.search(r"debuggable\s*(=\s*)?true", rel.group(1)):
        out.append(_f("AND-012", BLOCK, "release buildType 設了 debuggable true", "project", fix="拿掉 debuggable 或設 false"))

    mf = adir / "app" / "src" / "main" / "AndroidManifest.xml"
    if mf.is_file():
        m = mf.read_text(encoding="utf-8")
        if 'android:debuggable="true"' in m:
            out.append(_f("AND-013", BLOCK, "AndroidManifest 寫死 android:debuggable=\"true\"", "project", fix="移除這個屬性"))
        if 'android:usesCleartextTraffic="true"' in m:
            out.append(_f("AND-014", BLOCK, "允許明文流量（usesCleartextTraffic＝true）", "project", fix="移除，連線一律 HTTPS／WSS"))
    out.append(_f("AND-020", INFO, "Google Play 判斷依據＝合併後 Manifest＋實際 AAB（V2 IT-009），V1 只預檢 Gradle 宣告"))
    return out


def check_toolchain(ctx: Context) -> list[Finding]:
    out: list[Finding] = []
    rc, text = run_cmd(["java", "-version"])
    if rc == 127:
        out.append(_f("AND-101", BLOCK, "找不到 JDK（java）", "version",
                      fix="安裝 Android Gradle Plugin 相容的 JDK（Android Studio 內建 JBR 可用），設定 JAVA_HOME"))
    else:
        out.append(_f("AND-101", PASS, f"JDK：{text.splitlines()[0] if text else '?'}（相容性以 AGP 文件為準）", "version"))
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if not sdk or not Path(sdk).is_dir():
        out.append(_f("AND-102", BLOCK, "沒有 Android SDK（ANDROID_HOME／ANDROID_SDK_ROOT 未設定或不存在）", "version",
                      fix="安裝 Android SDK（Android Studio 或 cmdline-tools），設定 ANDROID_HOME"))
        return out
    want = ctx.config.get("android", {}).get("compileSdk") or expected(ctx, "androidCompileSdk")
    plat = Path(sdk) / "platforms" / f"android-{want}"
    out.append(_f("AND-103", PASS if plat.is_dir() else BLOCK, f"SDK platform android-{want}：{'已安裝' if plat.is_dir() else '未安裝'}",
                  "version", fix="" if plat.is_dir() else f"sdkmanager \"platforms;android-{want}\""))
    out.append(_f("AND-104", INFO, f"Android Studio 版本基準 {expected(ctx, 'androidStudio')}：CI 以 SDK／AGP／JDK 為準，不強制檢查 IDE"))
    return out


def run(ctx: Context) -> list[Finding]:
    if not ctx.platform_enabled("android"):
        return [_f("AND-000", INFO, "Android 停用（DISABLED）")]
    return check_static(ctx) + check_toolchain(ctx)


if __name__ == "__main__":
    sys.exit(cli_single(run, "ark-pixi-release Android 檢查"))
