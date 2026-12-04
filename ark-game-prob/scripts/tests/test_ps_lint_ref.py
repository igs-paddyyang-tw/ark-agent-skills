"""ps_lint 1.8：來源寫 ref:<id>（⓪ ref 層清冊），不寫死別台機器的路徑。"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import ps_lint as L  # noqa: E402


def _game(tmp: pathlib.Path, data: bytes, roots: dict | None = None) -> tuple[pathlib.Path, str]:
    """建 <遊戲>/ref/manifest.json 與 <遊戲>/prob/；回傳 (prob 目錄, sha16)。"""
    sha = hashlib.sha256(data).hexdigest()
    (tmp / "ref").mkdir(parents=True)
    (tmp / "prob").mkdir()
    man = {"sources": [{"id": "msq-1", "path": "SLOT/a.xls", "sha256": sha}]}
    if roots is not None:
        man["source_roots"] = roots
    (tmp / "ref" / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    return tmp / "prob", sha[:16]


def test_ref_found_in_env_root(tmp_path, monkeypatch):
    d, s16 = _game(tmp_path / "g", b"xls-bytes")
    root = tmp_path / "msq"
    (root / "SLOT").mkdir(parents=True)
    (root / "SLOT" / "a.xls").write_bytes(b"xls-bytes")
    monkeypatch.setenv("ARK_REF_ROOTS", str(root))
    p, why = L.locate_ref(d, "ref:msq-1", s16)
    assert p == root / "SLOT" / "a.xls" and why == ""


def test_ref_found_in_manifest_root(tmp_path, monkeypatch):
    monkeypatch.delenv("ARK_REF_ROOTS", raising=False)
    root = tmp_path / "msq"
    (root / "SLOT").mkdir(parents=True)
    (root / "SLOT" / "a.xls").write_bytes(b"xls-bytes")
    d, s16 = _game(tmp_path / "g", b"xls-bytes", {"msq": str(root)})
    p, _ = L.locate_ref(d, "ref:msq-1", s16)
    assert p == root / "SLOT" / "a.xls"


def test_ref_missing_file_is_warning(tmp_path, monkeypatch):
    monkeypatch.delenv("ARK_REF_ROOTS", raising=False)
    d, s16 = _game(tmp_path / "g", b"xls-bytes", {"msq": str(tmp_path / "nowhere")})
    p, why = L.locate_ref(d, "ref:msq-1", s16)
    assert p is None and not why.startswith("!") and "以 ref 清冊 sha 為準" in why


def test_ref_sha_mismatch_is_error(tmp_path):
    d, _ = _game(tmp_path / "g", b"xls-bytes")
    p, why = L.locate_ref(d, "ref:msq-1", "0000000000000000")
    assert p is None and why.startswith("!")


def test_ref_unknown_id_or_no_manifest_is_error(tmp_path):
    d, s16 = _game(tmp_path / "g", b"x")
    assert L.locate_ref(d, "ref:nope", s16)[1].startswith("!")
    bare = tmp_path / "bare" / "prob"
    bare.mkdir(parents=True)
    assert L.locate_ref(bare, "ref:msq-1", s16)[1].startswith("!")
