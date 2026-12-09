"""ark-pixi-release V1 測試：純函式＋「好專案必綠、每條規則的壞樣本必紅」（守門反證）。

工具鏈指令（node／npm／java／xcodebuild…）一律打樁，不依賴本機環境。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_android  # noqa: E402
import check_capacitor  # noqa: E402
import check_dependencies  # noqa: E402
import check_ios  # noqa: E402
import check_versions  # noqa: E402
import check_vite  # noqa: E402
import preflight  # noqa: E402
import rg_lib  # noqa: E402
from rg_lib import BLOCK, SKIP, Finding, overall, version_satisfies  # noqa: E402

TOOLS = {
    "node": "v24.3.0", "npm": "12.0.1", "java": 'openjdk version "21.0.5"',
    "xcodebuild": "Xcode 27.0\nBuild version 27A100", "xcode-select": "/Applications/Xcode.app/Contents/Developer",
    "xcrun": "26.2", "git": "",
}


# ---------------------------------------------------------------- 純函式
@pytest.mark.parametrize("ver,spec,want", [
    ("v24.19.0", "24.x", True), ("11.17.0", "12.x", False), ("8.23.1", "8.23.x", True), ("8.6.6", "8.23.x", False),
    ("8.4.1", "8.4.1", True), ("8.4.0", "~8.4.1", False), ("9.2.0", "^9.0.0", True), ("10.0.0", "^9.0.0", False),
    ("36", ">=36", True), ("35", 36, False), ("16.0", "16.0", True), ("Xcode 26.4", ">=27.0", False),
    ("anything", None, None), ("", "1.x", False),
])
def test_version_satisfies(ver, spec, want):  # UT-001
    assert version_satisfies(ver, spec) is want


def test_overall_partial_success_is_not_ready():
    """🔴 iOS 過、Android 失敗 → 整體不得 READY。"""
    fs = [Finding("A", "ios", "PASS", "ok", platform="ios"), Finding("B", "android", BLOCK, "x", "version", platform="android")]
    assert overall(fs, ["common", "ios", "android"]) == ("NOT READY", 2)


def test_overall_skip_on_enabled_platform_is_unverified_not_pass():
    fs = [Finding("A", "ios", SKIP, "需要 macOS", platform="ios")]
    assert overall(fs, ["common", "ios"]) == ("UNVERIFIED", 8)
    assert overall(fs, ["common"])[0] == "COMPATIBLE"  # 平台停用時不影響


def test_exit_code_priority_config_over_version():
    fs = [Finding("A", "x", BLOCK, "v", "version"), Finding("B", "x", BLOCK, "c", "config")]
    assert overall(fs, ["common"])[1] == 7


def test_config_rejects_secret_values_and_missing_fields():  # UT-006
    bad = {"project": {"name": "g"}, "android": {"enabled": True, "keystorePassword": "hunter2"}}
    ids = {f.id for f in rg_lib.validate_config(bad)}
    assert {"CFG-002", "CFG-004"} <= ids
    ok = {"project": {"name": "g", "root": "."}, "android": {"enabled": True, "keystorePasswordEnv": "KS_PASS"}}
    assert all(f.level != BLOCK for f in rg_lib.validate_config(ok))


def test_pnpm_importer_parse(tmp_path):
    (tmp_path / "games" / "a").mkdir(parents=True)
    (tmp_path / "pnpm-lock.yaml").write_text(
        "lockfileVersion: '9.0'\n\nimporters:\n\n  .:\n    devDependencies:\n      vite:\n        specifier: 6.4.5\n        version: 6.4.5\n\n"
        "  games/a:\n    dependencies:\n      pixi.js:\n        specifier: 8.6.6\n        version: 8.6.6(x@1)\n\npackages:\n\n  vite@6.4.5:\n    resolution: {}\n",
        encoding="utf-8")
    got = rg_lib._pnpm_importer(tmp_path / "pnpm-lock.yaml", tmp_path / "games" / "a")
    assert got == {"pixi.js": {"specifier": "8.6.6", "version": "8.6.6(x@1)"}}


# ---------------------------------------------------------------- 好專案樣本
def make_project(root: Path) -> Path:
    """建一個符合基準的 Capacitor 9 專案（npm）；回設定檔路徑。"""
    deps = {"pixi.js": "8.23.1", "@capacitor/core": "9.0.2", "@capacitor/ios": "9.0.2", "@capacitor/android": "9.0.2"}
    dev = {"vite": "8.4.1", "@capacitor/cli": "9.0.2"}
    (root / "package.json").write_text(json.dumps({"name": "g", "dependencies": deps, "devDependencies": dev}), encoding="utf-8")
    lock = {"lockfileVersion": 3, "packages": {"": {}, **{f"node_modules/{k}": {"version": v} for k, v in {**deps, **dev}.items()}}}
    (root / "package-lock.json").write_text(json.dumps(lock), encoding="utf-8")
    (root / "vite.config.ts").write_text("export default { base: './', build: { outDir: 'dist', sourcemap: false } }\n", encoding="utf-8")
    (root / "capacitor.config.json").write_text(json.dumps({"appId": "com.ex.fish", "appName": "Fish", "webDir": "dist"}), encoding="utf-8")
    ios = root / "ios" / "App"
    (ios / "App.xcworkspace").mkdir(parents=True)
    (ios / "App.xcodeproj" / "xcshareddata" / "xcschemes").mkdir(parents=True)
    (ios / "App.xcodeproj" / "xcshareddata" / "xcschemes" / "App.xcscheme").write_text("<Scheme/>", encoding="utf-8")
    (ios / "App.xcodeproj" / "project.pbxproj").write_text(
        "IPHONEOS_DEPLOYMENT_TARGET = 16.0;\nPRODUCT_BUNDLE_IDENTIFIER = com.ex.fish;\nDEVELOPMENT_TEAM = ABCDE12345;\n", encoding="utf-8")
    (ios / "App").mkdir()
    (ios / "App" / "Info.plist").write_text("<plist><dict><key>CFBundleName</key><string>Fish</string></dict></plist>", encoding="utf-8")
    (ios / "App" / "PrivacyInfo.xcprivacy").write_text("<plist/>", encoding="utf-8")
    app = root / "android" / "app"
    (app / "src" / "main").mkdir(parents=True)
    (root / "android" / "variables.gradle").write_text(
        "ext {\n    minSdkVersion = 26\n    compileSdkVersion = 36\n    targetSdkVersion = 36\n}\n", encoding="utf-8")
    (app / "build.gradle").write_text(
        "android {\n  compileSdk rootProject.ext.compileSdkVersion\n  defaultConfig {\n    applicationId \"com.ex.fish\"\n"
        "    minSdkVersion rootProject.ext.minSdkVersion\n    targetSdkVersion rootProject.ext.targetSdkVersion\n  }\n"
        "  signingConfigs {\n    release {\n      storeFile file(System.getenv(\"KS\"))\n      storePassword System.getenv(\"KS_PASS\")\n    }\n  }\n"
        "  buildTypes {\n    release {\n      signingConfig signingConfigs.release\n    }\n  }\n}\n", encoding="utf-8")
    (app / "src" / "main" / "AndroidManifest.xml").write_text("<manifest><application/></manifest>", encoding="utf-8")
    cfg = {
        "project": {"name": "fish", "root": str(root), "packageManager": "npm"},
        "ios": {"enabled": True, "workspace": "ios/App/App.xcworkspace", "scheme": "App", "bundleId": "com.ex.fish", "deploymentTarget": "16.0"},
        "android": {"enabled": True, "applicationId": "com.ex.fish", "compileSdk": 36, "targetSdk": 36, "minSdk": 26},
        "web": {"enabled": True, "outputDir": "dist"},
        "release": {"uploadToStores": False},
    }
    cp = root.parent / f"{root.name}-release-config.json"
    cp.write_text(json.dumps(cfg), encoding="utf-8")
    return cp


@pytest.fixture
def env(tmp_path, monkeypatch):
    """打樁工具鏈：macOS＋全部工具在＋Android SDK 36。"""
    sdk = tmp_path / "sdk" / "platforms" / "android-36"
    sdk.mkdir(parents=True)
    monkeypatch.setenv("ANDROID_HOME", str(tmp_path / "sdk"))
    tools = dict(TOOLS)

    def fake(args, cwd=None, timeout=30):
        if args[0] not in tools:
            return 127, ""
        return 0, tools[args[0]]

    for mod in (rg_lib, check_versions, check_dependencies, check_ios, check_android):
        monkeypatch.setattr(mod, "run_cmd", fake)
    monkeypatch.setattr(check_ios.platform, "system", lambda: "Darwin")
    proj = tmp_path / "proj"
    proj.mkdir()
    return {"cfg": make_project(proj), "root": proj, "tools": tools, "tmp": tmp_path}


def gate(cfg_path, out):
    return preflight.main(["--config", str(cfg_path), "--out", str(out), "--quiet"])


def blocks(out) -> set[str]:
    data = json.loads((Path(out) / "reports" / "compatibility.json").read_text(encoding="utf-8"))
    return {f["id"] for f in data["findings"] if f["level"] == "BLOCK"}


def test_good_project_is_green(env, tmp_path):  # UT-008：報告兩種格式都要有
    code = gate(env["cfg"], tmp_path / "out")
    assert code == 0, blocks(tmp_path / "out")
    assert (tmp_path / "out" / "reports" / "release-summary.md").read_text(encoding="utf-8").count("COMPATIBLE") >= 1


# ---------------------------------------------------------------- 反證：每條規則改壞一處必紅
def _edit(path: Path, old: str, new: str) -> None:
    t = path.read_text(encoding="utf-8")
    assert old in t, f"樣本裡沒有 {old!r}"
    path.write_text(t.replace(old, new), encoding="utf-8")


BREAKS = [
    # (說明, 破壞動作, 預期 BLOCK id, 預期退出碼)
    ("Capacitor 主版不一", lambda r: _edit(r / "package-lock.json", '"node_modules/@capacitor/android": {"version": "9.0.2"}',
                                         '"node_modules/@capacitor/android": {"version": "8.1.0"}'), "VER-CAP-2", 2),  # UT-002
    ("PixiJS 不在測試線", lambda r: _edit(r / "package-lock.json", '"version": "8.23.1"', '"version": "8.6.6"'), "VER-PIXI-1", 2),
    ("lockfile 少依賴", lambda r: _edit(r / "package-lock.json", '"node_modules/vite": {"version": "8.4.1"}, ', ""), "DEP-002", 2),  # 同時讀不到 vite 解析版本 → 版本類優先
    ("server.url 殘留", lambda r: _edit(r / "capacitor.config.json", '"webDir": "dist"', '"webDir": "dist", "server": {"url": "http://192.168.1.5:5173"}'), "CAP-003", 1),
    ("webDir 錯", lambda r: _edit(r / "capacitor.config.json", '"webDir": "dist"', '"webDir": "www"'), "CAP-002", 1),
    ("base 不是相對路徑", lambda r: _edit(r / "vite.config.ts", "base: './'", "base: '/'"), "VITE-002", 1),
    ("開 sourcemap", lambda r: _edit(r / "vite.config.ts", "sourcemap: false", "sourcemap: true"), "VITE-003", 1),
    ("targetSdk 35", lambda r: _edit(r / "android" / "variables.gradle", "targetSdkVersion = 36", "targetSdkVersion = 35"), "AND-targetSdk", 2),
    ("applicationId 不符", lambda r: _edit(r / "android" / "app" / "build.gradle", 'applicationId "com.ex.fish"', 'applicationId "com.other"'), "AND-003", 1),
    ("簽章密碼寫死", lambda r: _edit(r / "android" / "app" / "build.gradle", 'storePassword System.getenv("KS_PASS")', 'storePassword "hunter2"'), "AND-011", 5),
    ("明文流量", lambda r: _edit(r / "android" / "app" / "src" / "main" / "AndroidManifest.xml", "<application/>",
                                 '<application android:usesCleartextTraffic="true"/>'), "AND-014", 1),
    ("Deployment Target 15", lambda r: _edit(r / "ios" / "App" / "App.xcodeproj" / "project.pbxproj", "= 16.0;", "= 15.0;"), "IOS-005", 2),
    ("Bundle ID 不符", lambda r: _edit(r / "ios" / "App" / "App.xcodeproj" / "project.pbxproj", "= com.ex.fish;", "= com.other;"), "IOS-006", 1),
    ("ATS 全關", lambda r: _edit(r / "ios" / "App" / "App" / "Info.plist", "</dict>", "<key>NSAllowsArbitraryLoads</key><true/></dict>"), "IOS-009", 1),
]


@pytest.mark.parametrize("label,breaker,want_id,want_code", BREAKS, ids=[b[0] for b in BREAKS])
def test_each_rule_turns_red(env, tmp_path, label, breaker, want_id, want_code):
    breaker(env["root"])
    code = gate(env["cfg"], tmp_path / "out")
    assert want_id in blocks(tmp_path / "out"), label
    assert code == want_code, (label, blocks(tmp_path / "out"))


def test_wrong_tool_version_blocks(env, tmp_path):
    env["tools"]["npm"] = "11.17.0"
    assert gate(env["cfg"], tmp_path / "out") == 2
    assert "VER-NPM-1" in blocks(tmp_path / "out")


def test_workspace_in_config_must_match_detected(env, tmp_path):
    cfg = json.loads(env["cfg"].read_text(encoding="utf-8"))
    cfg["ios"]["workspace"] = "ios/Other/Other.xcworkspace"
    env["cfg"].write_text(json.dumps(cfg), encoding="utf-8")
    gate(env["cfg"], tmp_path / "out")
    assert "IOS-002" in blocks(tmp_path / "out")


def test_linux_skips_xcode_and_is_unverified(env, tmp_path, monkeypatch):
    """非 macOS：iOS 工具鏈是 SKIP，整體 UNVERIFIED（8），不是通過。"""
    monkeypatch.setattr(check_ios.platform, "system", lambda: "Linux")
    assert gate(env["cfg"], tmp_path / "out") == 8


def test_disabled_platform_is_not_counted(env, tmp_path, monkeypatch):
    monkeypatch.setattr(check_ios.platform, "system", lambda: "Linux")
    cfg = json.loads(env["cfg"].read_text(encoding="utf-8"))
    cfg["ios"]["enabled"] = False
    env["cfg"].write_text(json.dumps(cfg), encoding="utf-8")
    assert gate(env["cfg"], tmp_path / "out") == 0
    data = json.loads((tmp_path / "out" / "reports" / "compatibility.json").read_text(encoding="utf-8"))
    assert data["platforms"]["ios"] == "DISABLED"


def test_broken_config_json_exit_7(tmp_path):
    p = tmp_path / "c.json"
    p.write_text("{ not json", encoding="utf-8")
    assert gate(p, tmp_path / "out") == 7


def test_gate_never_writes_into_project(env, tmp_path):
    """三原則之二：不修改專案（只寫 --out）。"""
    before = {p: p.stat().st_mtime_ns for p in env["root"].rglob("*") if p.is_file()}
    gate(env["cfg"], tmp_path / "out")
    after = {p: p.stat().st_mtime_ns for p in env["root"].rglob("*") if p.is_file()}
    assert before == after


# ---------------------------------------------------------------- web.sources：App 殼打包多個 Vite 專案（大廳＋多款遊戲）
def make_shell(env) -> Path:
    """把好專案改成「App 殼」：殼本身不依賴 pixi／vite、沒有 vite.config；遊戲與大廳在 web.sources。"""
    root, tmp = env["root"], env["tmp"]
    pkg = json.loads((root / "package.json").read_text(encoding="utf-8"))
    pkg["dependencies"].pop("pixi.js")
    pkg["devDependencies"].pop("vite")
    (root / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
    lock = json.loads((root / "package-lock.json").read_text(encoding="utf-8"))
    for k in ("node_modules/pixi.js", "node_modules/vite"):
        lock["packages"].pop(k)
    (root / "package-lock.json").write_text(json.dumps(lock), encoding="utf-8")
    (root / "vite.config.ts").unlink()
    for name, deps in (("game-a", {"pixi.js": "8.23.1"}), ("lobby", {})):
        d = tmp / name
        d.mkdir()
        (d / "package.json").write_text(json.dumps({"name": name, "dependencies": deps, "devDependencies": {"vite": "8.4.1"}}), encoding="utf-8")
        lock = {"lockfileVersion": 3, "packages": {"": {}, **{f"node_modules/{k}": {"version": v} for k, v in {**deps, "vite": "8.4.1"}.items()}}}
        (d / "package-lock.json").write_text(json.dumps(lock), encoding="utf-8")
        (d / "vite.config.ts").write_text("export default { base: './', build: { outDir: 'dist', sourcemap: false } }\n", encoding="utf-8")
    cfg = json.loads(env["cfg"].read_text(encoding="utf-8"))
    cfg["web"]["sources"] = ["../game-a", {"path": "../lobby", "outputDir": "dist"}]
    env["cfg"].write_text(json.dumps(cfg), encoding="utf-8")
    return tmp


def test_shell_without_sources_is_red(env, tmp_path):
    """反證：殼不設 web.sources → 和 0.1.1 一樣 BLOCK（殼本身沒有 pixi／vite）。"""
    make_shell(env)
    cfg = json.loads(env["cfg"].read_text(encoding="utf-8"))
    cfg["web"].pop("sources")
    env["cfg"].write_text(json.dumps(cfg), encoding="utf-8")
    gate(env["cfg"], tmp_path / "out")
    assert {"VER-PIXI-0", "VER-VITE-0", "VITE-001"} <= blocks(tmp_path / "out")


def test_shell_with_sources_is_green(env, tmp_path):
    make_shell(env)
    assert gate(env["cfg"], tmp_path / "out") == 0, blocks(tmp_path / "out")
    data = json.loads((tmp_path / "out" / "reports" / "compatibility.json").read_text(encoding="utf-8"))
    msgs = [f["message"] for f in data["findings"]]
    assert any(m.startswith("［game-a］pixi.js 8.23.1") for m in msgs)  # 真的逐一掃到來源
    assert any(m.startswith("［lobby］不用 PixiJS") for m in msgs)
    assert sum(m.startswith(("［game-a］vite 設定", "［lobby］vite 設定")) for m in msgs) == 2


SHELL_BREAKS = [
    ("來源 pixi 不在測試線", lambda t: _edit(t / "game-a" / "package-lock.json", '"version": "8.23.1"', '"version": "8.6.6"'), "VER-PIXI-1", 2),
    ("來源 vite 不在測試線", lambda t: _edit(t / "lobby" / "package-lock.json", '"version": "8.4.1"', '"version": "6.4.5"'), "VER-VITE-1", 2),
    ("來源開 sourcemap", lambda t: _edit(t / "lobby" / "vite.config.ts", "sourcemap: false", "sourcemap: true"), "VITE-003", 1),
    ("來源 base 絕對路徑", lambda t: _edit(t / "game-a" / "vite.config.ts", "base: './'", "base: '/'"), "VITE-002", 1),
    ("來源沒有 vite.config", lambda t: (t / "game-a" / "vite.config.ts").unlink(), "VITE-001", 1),
    ("來源只剩不用 pixi 的大廳", lambda t: _edit(t / "game-a" / "package.json", '"pixi.js": "8.23.1"', '"other": "1.0.0"')
        or _edit(t / "game-a" / "package-lock.json", '"node_modules/pixi.js"', '"node_modules/other"'), "VER-PIXI-0", 2),
    ("來源路徑不存在", lambda t: (t / "lobby" / "package.json").unlink(), "CFG-013", 7),
]


@pytest.mark.parametrize("label,breaker,want_id,want_code", SHELL_BREAKS, ids=[b[0] for b in SHELL_BREAKS])
def test_shell_source_rule_turns_red(env, tmp_path, label, breaker, want_id, want_code):
    breaker(make_shell(env))
    code = gate(env["cfg"], tmp_path / "out")
    assert want_id in blocks(tmp_path / "out"), label
    assert code == want_code, (label, blocks(tmp_path / "out"))
