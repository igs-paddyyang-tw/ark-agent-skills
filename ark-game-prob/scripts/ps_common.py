"""ps_common — ark-game-prob 共用：envelope、路徑、yaml、sha。不呼叫 LLM。"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sys

CONTRACT = "1"
EXIT = {"BAD_INPUT": 2, "GATE_BLOCKED": 3, "QUERY_FAILED": 6, "MISSING_DEP": 8}
HERE = pathlib.Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
MD_REPORT = SKILL_DIR.parent / "ark-md-report" / "scripts"


def _skill_version() -> str:
    """從 SKILL.md frontmatter 讀 version（不再寫死）。"""
    try:
        for line in (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").splitlines()[:40]:
            m = re.match(r'\s*version:\s*"?([0-9][^"\s]*)"?', line)
            if m:
                return m.group(1)
    except OSError:
        pass
    return "0.0.0"


SKILL_VERSION = _skill_version()

LEGACY_OUT = "data/prob"  # ARK_GAME_ROOT 未設時的舊預設（相容一版，G-2）


def game_root() -> pathlib.Path | None:
    """G-2：環境變數 ARK_GAME_ROOT（例 data/slot）→ 一款遊戲的家 = <root>/<slug>/；未設回 None。"""
    v = os.environ.get("ARK_GAME_ROOT", "").strip()
    return pathlib.Path(v) if v else None


def slug_of(p: pathlib.Path) -> str:
    """從目錄推 slug：`<game>/quicktest`、`<game>/prob` 這類規範子目錄取上一層名，其餘取本身名。"""
    p = pathlib.Path(p)
    return p.parent.name if p.name in ("quicktest", "prob", "spec") else p.name


def resolve_out(out: str | None, dest: str | None, slug: str) -> tuple[pathlib.Path, bool]:
    """決定 prob 產物落點，回 (目錄, 是否 dest 落法)。
    優先序：--dest > --out（<out>/<slug>）> ARK_GAME_ROOT（<root>/<slug>/prob）> 舊預設 data/prob/<slug>。"""
    if dest:
        return pathlib.Path(dest), True
    if not out and (root := game_root()):
        return root / slug / "prob", True
    base = pathlib.Path(out or LEGACY_OUT)
    return (base if base.name == slug else base / slug), False


PCT_RE = re.compile(r"^-?\d+(?:\.\d+)?%$")


def _utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass


def emit(data, meta=None) -> None:
    _utf8()
    print(json.dumps({"success": True, "contract": CONTRACT, "data": data, "meta": {"skill_version": SKILL_VERSION, **(meta or {})}}, ensure_ascii=False))


def fail(code: str, message: str, hint: str = "", data=None) -> None:
    _utf8()
    print(json.dumps({"success": False, "contract": CONTRACT, "error": {"code": code, "message": message, "hint": hint}, "data": data}, ensure_ascii=False))
    sys.exit(EXIT.get(code, 1))


def yaml_load(p: pathlib.Path):
    try:
        import yaml  # type: ignore
    except ImportError:
        fail("MISSING_DEP", "需要 pyyaml")
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def yaml_dump(o) -> str:
    import yaml  # type: ignore
    return yaml.safe_dump(o, allow_unicode=True, sort_keys=False, width=200)


def _sha_bytes(p: pathlib.Path) -> bytes:
    """要算 sha 的位元組：文字檔（不含 NUL）先把 CRLF 統一成 LF，二進位檔原樣。

    戳記與來源 sha 要跨作業系統一致：同一份 md 在 Windows（CRLF）與 Linux（LF）checkout 必須得到同一個 sha
    （2026-11-19 aidev 盤點：Windows 算的戳記在 Linux 一律判「來源已變更」，內容其實沒變）。
    """
    b = p.read_bytes()
    return b if b"\0" in b else b.replace(b"\r\n", b"\n")


def sha16(p: pathlib.Path) -> str:
    """檔案 sha256 前 16 碼（文字檔換行正規化，見 _sha_bytes）。"""
    return hashlib.sha256(_sha_bytes(p)).hexdigest()[:16]


def sha16_variants(p: pathlib.Path) -> set[str]:
    """這個檔案可接受的 sha16：換行正規化值，加上舊版（未正規化的原始位元組、以及 LF→CRLF）——讓舊戳記在任一平台照樣通過。"""
    b = p.read_bytes()
    out = {sha16(p), hashlib.sha256(b).hexdigest()[:16]}
    if b"\0" not in b:
        lf = b.replace(b"\r\n", b"\n")
        out.add(hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest()[:16])
    return out


def sha16_ok(p: pathlib.Path, stamp: str | None) -> bool:
    """戳記是否吻合（接受正規化值與舊版 CRLF／LF 值）。"""
    return bool(stamp) and stamp in sha16_variants(p)


def atomic_write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    tmp.replace(path)


def num(s: str):
    """'59.4492%' → 0.594492；'101.76' → 101.76；'-' / 'NaN%' / '+Inf' → None。"""
    s = (s or "").strip()
    if s in ("", "-", "—", "NaN", "NaN%", "+Inf", "Inf", "-Inf"):
        return None
    if s.endswith("%"):
        try:
            return float(s[:-1]) / 100.0
        except ValueError:
            return None
    try:
        return float(s)
    except ValueError:
        return None


# ── ⓪ ref 層來源（1.8：meta.sources[].path 可寫 ref:<id>）──
REF_PREFIX = "ref:"


def ref_roots(man: dict) -> list[pathlib.Path]:
    """原檔所在的根目錄：環境變數 ARK_REF_ROOTS（os.pathsep 分隔，優先）＋ 清冊 source_roots。"""
    roots = [pathlib.Path(x).expanduser() for x in os.environ.get("ARK_REF_ROOTS", "").split(os.pathsep) if x.strip()]
    sr = man.get("source_roots")
    if isinstance(sr, dict):
        roots += [pathlib.Path(str(v)).expanduser() for v in sr.values()]
    return roots


def locate_ref(d: pathlib.Path, ref: str, stamp: str | None) -> tuple[pathlib.Path | None, str]:
    """解 ref:<id>：查 <遊戲>/ref/manifest.json 的 sources[id]，在根目錄找原檔。
    回傳 (路徑, "")；找不到時 (None, 訊息)，訊息以 ! 開頭＝error（清冊沒有／sha 對不上），否則＝warning（本機沒有原檔，以清冊 sha 為準）。"""
    man, ent, err = ref_entry(d, ref)
    if err:
        return None, err
    msha = str(ent.get("sha256") or "")
    if stamp and msha and not msha.startswith(stamp):
        return None, f"!{ref}：清冊 sha256 與 meta 戳記不符（來源已換版，請重產 prob-spec）"
    for r in ref_roots(man):
        sp = r / str(ent.get("path") or "")
        if ent.get("path") and sp.is_file():
            return sp, ""
    if not msha:
        return None, f"!{ref}：本機找不到原檔，清冊也沒有 sha256 可對"
    return None, f"{ref}：本機找不到原檔（設 ARK_REF_ROOTS 或清冊 source_roots），以 ref 清冊 sha 為準"


def ref_entry(d: pathlib.Path, ref: str) -> tuple[dict, dict, str]:
    """查 <遊戲>/ref/manifest.json（d 或 d 的上一層）裡 ref:<id> 的來源；回傳 (清冊, 條目, 錯誤訊息)；錯誤訊息以 ! 開頭。"""
    sid = ref[len(REF_PREFIX):].strip()
    man_p = next((b / "ref" / "manifest.json" for b in (d, d.parent) if (b / "ref" / "manifest.json").is_file()), None)
    if man_p is None:
        return {}, {}, f"!{ref}：找不到 ref/manifest.json"
    try:
        man = json.loads(man_p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return {}, {}, f"!{ref}：ref/manifest.json 無法解析（{e}）"
    ent = next((x for x in man.get("sources") or [] if x.get("id") == sid), None)
    if ent is None:
        return man, {}, f"!{ref}：ref/manifest.json 沒有這個 id"
    return man, ent, ""
