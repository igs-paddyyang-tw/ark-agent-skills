"""ark-pixi-release 共用函式庫：檢查結果、退出碼、版本比對、設定載入、lockfile 讀取、報告輸出。

只用標準函式庫；所有檢查只讀不寫專案（三原則之二：不破壞專案）。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
MATRIX_PATH = SKILL_DIR / "config" / "compatibility-matrix.json"

# ---------------------------------------------------------------- 等級與退出碼
PASS, WARN, BLOCK, SKIP, INFO = "PASS", "WARN", "BLOCK", "SKIP", "INFO"

# 類別 → 退出碼（規格 §2）；8＝無法判斷（UNVERIFIED，Paddy 2026-12-09 定案）
EXIT_OK = 0
EXIT_CODES = {
    "general": 1,
    "project": 1,  # 專案本身設定（vite／capacitor／原生專案）不符；7 只留給 release-config
    "version": 2,
    "build": 3,
    "artifact": 4,
    "signing": 5,
    "store": 6,
    "config": 7,
}
EXIT_UNVERIFIED = 8
# 多個類別同時失敗時取優先序最高者：設定錯 > 版本 > 簽章 > 其他
EXIT_PRIORITY = ["config", "version", "signing", "build", "artifact", "store", "project", "general"]


@dataclass
class Finding:
    """單一檢查結果；fix 要寫「改成什麼」，不能只說錯了。"""

    id: str
    check: str
    level: str
    message: str
    category: str = "general"
    platform: str = "common"
    evidence: str = ""
    fix: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Context:
    """一次執行的共用狀態。"""

    config_path: Path
    config: dict
    root: Path
    matrix: dict
    findings: list[Finding] = field(default_factory=list)

    def add(self, *items: Finding) -> None:
        self.findings.extend(items)

    def platform_enabled(self, name: str) -> bool:
        return bool(self.config.get(name, {}).get("enabled", False))


# ---------------------------------------------------------------- 版本
_VER_RE = re.compile(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?")


def parse_version(text: str | None) -> tuple[int, int, int] | None:
    """從任意字串取出第一個 major.minor.patch；取不到回 None。"""
    if not text:
        return None
    m = _VER_RE.search(str(text))
    if not m:
        return None
    return tuple(int(g) if g else 0 for g in m.groups())  # type: ignore[return-value]


def version_satisfies(version: str | None, spec: str | int | None) -> bool | None:
    """判斷版本是否符合規格；spec 為空回 None（不檢查）。

    支援：`24.x`、`8.23.x`、`1.x`、精確 `8.4.1`、`^9.0.0`、`~8.4.1`、`>=36`、`>36`、`<=`、`<`、整數 `36`（視為 >=）。
    """
    if spec is None or spec == "":
        return None
    v = parse_version(version)
    if v is None:
        return False
    if isinstance(spec, int):
        return v[0] >= spec
    s = str(spec).strip()
    m = re.fullmatch(r"(>=|>|<=|<)\s*(.+)", s)
    if m:
        op, rhs = m.groups()
        r = parse_version(rhs) or (0, 0, 0)
        return {">=": v >= r, ">": v > r, "<=": v <= r, "<": v < r}[op]
    if s.startswith("^"):
        r = parse_version(s[1:]) or (0, 0, 0)
        return v[0] == r[0] and v >= r
    if s.startswith("~"):
        r = parse_version(s[1:]) or (0, 0, 0)
        return v[:2] == r[:2] and v >= r
    parts = s.split(".")
    for i, p in enumerate(parts[:3]):
        if p in ("x", "X", "*"):
            return True
        if not p.isdigit() or v[i] != int(p):
            return False
    return True


def is_range(spec: str) -> bool:
    """package.json 的宣告是否為範圍（^ ~ > < x *）。"""
    return bool(re.search(r"[\^~><*xX]|\|\|", spec or "")) and not spec.startswith(("workspace:", "link:", "file:"))


# ---------------------------------------------------------------- 外部指令
def run_cmd(args: list[str], cwd: Path | None = None, timeout: int = 30) -> tuple[int, str]:
    """執行指令並回 (rc, 合併輸出)；找不到指令回 (127, '')。"""
    if shutil.which(args[0]) is None:
        return 127, ""
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 124, str(e)
    return p.returncode, (p.stdout + p.stderr).strip()


# ---------------------------------------------------------------- 設定
REQUIRED_KEYS = {"project": ["name", "root"]}
SECRET_KEY_RE = re.compile(r"(password|passwd|secret|token|private[_-]?key|keystore[_-]?pass)", re.I)


def load_matrix() -> dict:
    return json.loads(MATRIX_PATH.read_text(encoding="utf-8"))


def validate_config(cfg: dict) -> list[Finding]:
    """設定檔守門：必填欄位、型別、禁止寫入秘密值、預設禁止上傳。"""
    out: list[Finding] = []
    for sect, keys in REQUIRED_KEYS.items():
        if not isinstance(cfg.get(sect), dict):
            out.append(Finding("CFG-001", "config", BLOCK, f"缺少 `{sect}` 區塊", "config",
                               fix=f"加上 \"{sect}\": {{{', '.join(f'\"{k}\": ...' for k in keys)}}}"))
            continue
        for k in keys:
            if not cfg[sect].get(k):
                out.append(Finding("CFG-002", "config", BLOCK, f"`{sect}.{k}` 必填", "config",
                                   fix=f"填入 `{sect}.{k}`（root 可用相對於設定檔的路徑）"))
    for plat in ("ios", "android", "web"):
        if plat in cfg and not isinstance(cfg[plat].get("enabled", False), bool):
            out.append(Finding("CFG-003", "config", BLOCK, f"`{plat}.enabled` 必須是 true／false", "config",
                               fix=f"改成 \"enabled\": true 或 false"))

    def walk(node, path=""):
        if isinstance(node, dict):
            for k, v in node.items():
                p = f"{path}.{k}" if path else k
                if SECRET_KEY_RE.search(k) and isinstance(v, str) and v and not k.lower().endswith("env"):
                    out.append(Finding("CFG-004", "config", BLOCK, f"`{p}` 看起來是秘密值，不可寫在設定檔", "config",
                                       evidence=f"{p}=（已遮蔽）",
                                       fix=f"改成環境變數名稱，例如 \"{k}Env\": \"{k.upper()}\"，值放 CI Secrets"))
                walk(v, p)

    walk(cfg)
    if cfg.get("release", {}).get("uploadToStores"):
        out.append(Finding("CFG-005", "config", WARN, "`release.uploadToStores` 為 true；Release Gate 不會上傳",
                           "config", fix="維持 false；上架由人在商店後台操作"))
    if not out:
        out.append(Finding("CFG-000", "config", PASS, "設定檔結構正確", "config"))
    return out


def load_context(config_path: str | Path) -> tuple[Context | None, list[Finding]]:
    """讀設定與基準；設定檔壞掉時回 (None, findings)。"""
    cp = Path(config_path).resolve()
    if not cp.is_file():
        return None, [Finding("CFG-010", "config", BLOCK, f"找不到設定檔 {cp}", "config",
                              fix="用 examples/release-config.example.json 複製一份並改成專案值")]
    try:
        cfg = json.loads(cp.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return None, [Finding("CFG-011", "config", BLOCK, f"設定檔不是合法 JSON：第 {e.lineno} 行", "config",
                              fix="修正 JSON 語法（逗號、引號）")]
    found = validate_config(cfg)
    if any(f.level == BLOCK for f in found):
        return None, found
    root = Path(cfg["project"]["root"])
    root = (cp.parent / root).resolve() if not root.is_absolute() else root
    if not (root / "package.json").is_file():
        return None, found + [Finding("CFG-012", "config", BLOCK, f"`project.root` 底下沒有 package.json：{root}",
                                      "config", fix="把 project.root 指到遊戲的 package.json 所在目錄")]
    return Context(cp, cfg, root, load_matrix()), found


def web_sources(ctx: Context) -> tuple[list[tuple[str, Context]], list[Finding]]:
    """`web.sources`：App 殼打包多個 Vite 專案（例如大廳＋多款遊戲）時，各自的目錄。

    每筆可寫字串（相對 project.root 的路徑）或 {"path": ..., "outputDir": "dist"}。
    回 ([(名稱, 子 Context)], 設定錯誤)；子 Context 的 root 換成該來源、web.outputDir 換成該來源的輸出目錄，
    其餘設定（compatibility、平台開關）沿用。沒設 `web.sources` 回 ([], [])＝單一專案模式。
    """
    raw = (ctx.config.get("web", {}) or {}).get("sources") or []
    out: list[tuple[str, Context]] = []
    errs: list[Finding] = []
    for i, item in enumerate(raw):
        rel = item.get("path") if isinstance(item, dict) else item
        if not isinstance(rel, str) or not rel:
            errs.append(Finding("CFG-013", "config", BLOCK, f"`web.sources[{i}]` 要是路徑字串或含 path 的物件", "config",
                                fix='改成 "../lobby" 或 {"path": "../lobby", "outputDir": "dist"}'))
            continue
        root = (ctx.root / rel).resolve()
        if not (root / "package.json").is_file():
            errs.append(Finding("CFG-013", "config", BLOCK, f"`web.sources[{i}]` 底下沒有 package.json：{root}", "config",
                                fix="路徑相對於 project.root，指到該遊戲／大廳的 package.json 所在目錄"))
            continue
        cfg = json.loads(json.dumps(ctx.config))
        cfg.setdefault("web", {})["outputDir"] = (item.get("outputDir") if isinstance(item, dict) else None) or "dist"
        cfg["web"].pop("sources", None)
        name = read_json(root / "package.json").get("name") or root.name
        out.append((name, Context(ctx.config_path, cfg, root, ctx.matrix)))
    return out, errs


def expected(ctx: Context, key: str):
    """取版本基準：設定檔 compatibility 優先，否則用 compatibility-matrix。"""
    v = ctx.config.get("compatibility", {}).get(key)
    if v not in (None, ""):
        return v
    return ctx.matrix.get("baseline", {}).get(key, {}).get("range")


# ---------------------------------------------------------------- package.json／lockfile
def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def package_json(ctx: Context) -> dict:
    return read_json(ctx.root / "package.json")


def declared_deps(pkg: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    for sect in ("dependencies", "devDependencies", "optionalDependencies"):
        out.update(pkg.get(sect, {}) or {})
    return out


def find_upward(start: Path, names: list[str]) -> Path | None:
    """從 start 往上找第一個存在的檔案（monorepo 的 lockfile 在 workspace 根）。"""
    for d in [start, *start.parents]:
        for n in names:
            if (d / n).is_file():
                return d / n
    return None


def package_manager(ctx: Context) -> str:
    """設定檔 > package.json packageManager 欄位 > lockfile 推斷 > npm。"""
    pm = ctx.config.get("project", {}).get("packageManager")
    if pm:
        return pm.split("@")[0]
    for d in [ctx.root, *ctx.root.parents]:
        field_pm = read_json(d / "package.json").get("packageManager") if (d / "package.json").is_file() else None
        if field_pm:
            return field_pm.split("@")[0]
    lock = find_upward(ctx.root, ["pnpm-lock.yaml", "package-lock.json", "yarn.lock"])
    if lock:
        return {"pnpm-lock.yaml": "pnpm", "package-lock.json": "npm", "yarn.lock": "yarn"}[lock.name]
    return "npm"


def lockfile(ctx: Context) -> Path | None:
    names = {"pnpm": ["pnpm-lock.yaml"], "npm": ["package-lock.json"], "yarn": ["yarn.lock"]}
    return find_upward(ctx.root, names.get(package_manager(ctx), ["package-lock.json"]))


def locked_versions(ctx: Context) -> dict[str, dict]:
    """回 {套件: {"specifier": 宣告, "version": lockfile 解析版本}}；讀不到回空 dict。

    pnpm：讀 importers.<相對路徑> 區塊；npm：讀 package-lock.json 的 packages["node_modules/<名>"]。
    """
    lock = lockfile(ctx)
    if lock is None:
        return {}
    if lock.name == "package-lock.json":
        data = read_json(lock)
        pkgs = data.get("packages", {})
        rel = os.path.relpath(ctx.root, lock.parent).replace(os.sep, "/")
        prefix = "" if rel == "." else f"{rel}/"
        out = {}
        for key, meta in pkgs.items():
            for base in (f"{prefix}node_modules/", "node_modules/"):
                if key.startswith(base) and "/node_modules/" not in key[len(base):]:
                    out.setdefault(key[len(base):], {"specifier": None, "version": meta.get("version")})
        return out
    if lock.name == "pnpm-lock.yaml":
        return _pnpm_importer(lock, ctx.root)
    return {}


def _pnpm_importer(lock: Path, root: Path) -> dict[str, dict]:
    """極簡 pnpm-lock v9 解析：只讀 importers.<rel> 底下的 specifier／version（不需要 PyYAML）。"""
    rel = os.path.relpath(root, lock.parent).replace(os.sep, "/")
    key = "." if rel == "." else rel
    lines = lock.read_text(encoding="utf-8").splitlines()
    out: dict[str, dict] = {}
    in_importers = in_block = False
    cur = None
    for line in lines:
        if line.startswith("importers:"):
            in_importers = True
            continue
        if in_importers and line and not line.startswith(" "):
            break
        if not in_importers:
            continue
        m = re.match(r"^  (\S.*):\s*$", line)
        if m:
            in_block = m.group(1).strip("'\"") == key
            continue
        if not in_block:
            continue
        m = re.match(r"^      (\S.*):\s*$", line)
        if m:
            cur = m.group(1).strip("'\"")
            out[cur] = {"specifier": None, "version": None}
            continue
        m = re.match(r"^        (specifier|version):\s*(.+)$", line)
        if m and cur:
            out[cur][m.group(1)] = m.group(2).strip().strip("'\"")
    return out


def resolved_version(ctx: Context, name: str) -> tuple[str | None, str]:
    """實際解析版本：lockfile 優先，其次 node_modules；回 (版本, 來源說明)。"""
    lv = locked_versions(ctx).get(name)
    if lv and lv.get("version"):
        ver = lv["version"]
        if ver.startswith("link:"):
            return None, f"lockfile：{ver}（workspace 連結）"
        return ver.split("(")[0], f"lockfile {lockfile(ctx).name}"
    pj = ctx.root / "node_modules" / name / "package.json"
    if pj.is_file():
        return read_json(pj).get("version"), "node_modules"
    return None, "未安裝"


# ---------------------------------------------------------------- 彙總與報告
def overall(findings: list[Finding], enabled_platforms: list[str]) -> tuple[str, int]:
    """整體狀態與退出碼：有 BLOCK → NOT READY；啟用平台有 SKIP → UNVERIFIED；否則 COMPATIBLE。

    🔴 部分成功不得 READY：任何一個啟用平台不過，整體就不過。
    """
    blocks = [f for f in findings if f.level == BLOCK]
    if blocks:
        cats = {f.category for f in blocks}
        for c in EXIT_PRIORITY:
            if c in cats:
                return "NOT READY", EXIT_CODES[c]
        return "NOT READY", EXIT_CODES["general"]
    if any(f.level == SKIP and f.platform in enabled_platforms for f in findings):
        return "UNVERIFIED", EXIT_UNVERIFIED
    return "COMPATIBLE", EXIT_OK


def platform_status(findings: list[Finding], platform: str, enabled: bool) -> str:
    if not enabled:
        return "DISABLED"
    fs = [f for f in findings if f.platform == platform]
    if any(f.level == BLOCK for f in fs):
        return "FAIL"
    if any(f.level == SKIP for f in fs):
        return "SKIPPED"
    if any(f.level == WARN for f in fs):
        return "PASS（有警告）"
    return "PASS" if fs else "NO CHECKS"


def write_reports(ctx: Context, out_dir: Path, mode: str = "check") -> tuple[str, int]:
    """寫 reports/compatibility.json 與 release-summary.md，回 (整體狀態, 退出碼)。"""
    enabled = [p for p in ("web", "ios", "android") if ctx.platform_enabled(p)]
    state, code = overall(ctx.findings, ["common", *enabled])
    rep = out_dir / "reports"
    rep.mkdir(parents=True, exist_ok=True)
    data = {
        "schema": "ark-pixi-release/compatibility@1",
        "mode": mode,
        "project": ctx.config["project"]["name"],
        "root": str(ctx.root),
        "overall": state,
        "exit_code": code,
        "platforms": {p: platform_status(ctx.findings, p, ctx.platform_enabled(p)) for p in ("web", "ios", "android")},
        "counts": {lv: sum(f.level == lv for f in ctx.findings) for lv in (PASS, WARN, BLOCK, SKIP, INFO)},
        "findings": [f.to_dict() for f in ctx.findings],
    }
    (rep / "compatibility.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    rows = "\n".join(f"| {p} | {s} |" for p, s in data["platforms"].items())
    lines = [
        f"# Release Summary — {data['project']}（{mode}）",
        "",
        "> V1 Compatibility Gate：只檢查、不建置、不修改專案。建置與產物驗證在 V2。",
        "",
        "| 項目 | 狀態 |",
        "|---|---|",
        f"| 共用（版本／依賴／Vite／Capacitor） | {platform_status(ctx.findings, 'common', True)} |",
        rows,
        f"| **Overall** | **{state}**（exit {code}） |",
        "",
        "## 需要處理（BLOCK）",
        "",
    ]
    blocks = [f for f in ctx.findings if f.level == BLOCK]
    lines += [f"- **{f.id}**［{f.platform}］{f.message}{'（' + f.evidence + '）' if f.evidence else ''} → {f.fix}" for f in blocks] or ["- 無"]
    lines += ["", "## 警告與無法判斷（WARN／SKIP）", ""]
    other = [f for f in ctx.findings if f.level in (WARN, SKIP)]
    lines += [f"- {f.level} **{f.id}**［{f.platform}］{f.message} → {f.fix}" for f in other] or ["- 無"]
    lines += ["", f"通過 {data['counts'][PASS]} 項；完整清單見 `reports/compatibility.json`。", ""]
    (rep / "release-summary.md").write_text("\n".join(lines), encoding="utf-8")
    return state, code


def cli_single(check_fn, description: str) -> int:
    """單一檢查腳本共用的命令列入口：--config、--out、--json。"""
    import argparse

    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default="release-output")
    ap.add_argument("--json", action="store_true", help="結果印成 JSON")
    a = ap.parse_args()
    ctx, found = load_context(a.config)
    if ctx is None:
        for f in found:
            print(f"{f.level} {f.id} {f.message} → {f.fix}")
        return EXIT_CODES["config"]
    ctx.add(*[f for f in found if f.level != PASS])
    ctx.add(*check_fn(ctx))
    if a.json:
        print(json.dumps([f.to_dict() for f in ctx.findings], ensure_ascii=False, indent=2))
    else:
        for f in ctx.findings:
            print(f"{f.level:5} {f.id:8} [{f.platform}] {f.message}" + (f" → {f.fix}" if f.level in (BLOCK, WARN, SKIP) else ""))
    enabled = [p for p in ("web", "ios", "android") if ctx.platform_enabled(p)]
    return overall(ctx.findings, ["common", *enabled])[1]
