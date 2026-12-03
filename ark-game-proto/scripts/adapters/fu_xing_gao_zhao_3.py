"""adapter：福星高照3（fu-xing-gao-zhao-3）— 3×5、243 Ways；紅福 SS 可見 ≥ 6 → 步步高升（hold & spin：GW 綠、YW 黃、+1 局、白金 FW 打擊、一般／Super）。

FG 模型 = "fx3-climb"（slot-core MODELS['fx3-climb']，整手由模型自理）。抽值順序逐行對齊 Go 快測
data/slot/fu-xing-gao-zhao-3/quicktest/engine/main.go（C++ 福星高照3A 的 Go 移植；RANDOM = SFMT gen_rand32 % n）→ goparity/fx3-climb_trace.go
以 src/sfmt-rand.js 同 seed 逐局對照（贏分＋SFMT 耗用次數）。

🔴 本款 prob-spec.md 只有骨架：xlsx 沒有參數表分頁（遊戲卡 ③⑤ 缺口）→ §4 空白、也沒有 ```strip 附錄（P.generic 會 exit）。
   → 本 adapter 提供 generic()（proto_build 優先用）：盤面、賠率、輪帶、步步高升全部參數一律取自快測設定檔 quicktest/config/live.json，
     每個值的來源標記見 quicktest/_tuning/live.provenance.json（🟩 線上 26／🟦 xlsx 3／🟦 engine 14／🟨 AI 補齊 1）；go_rules 因此全部是「規格書缺」。
   規格書補上參數表後（ps_run 重產），改為讀 §4 並做真正的逐鍵對照。

符號碼 = C++ 碼（設定檔 main_reels 直接可用）：WW 0、M1..M5 1..5、A/K/Q 6..8（FA/FK/FQ）、FW 9、SS 10；步步高升另有 GW 11、YW 12、空 255。
"""
from __future__ import annotations

import json
import pathlib
import sys

MODEL = "fx3-climb"
DATA = "data/slot/fu-xing-gao-zhao-3"
ENGINE = f"{DATA}/quicktest/engine/main.go"
CFG_REL = "quicktest/config/live.json"
PROV_REL = "quicktest/_tuning/live.provenance.json"
REPORT_REL = "quicktest/qt-report/rtp-report.json"
SYMS = ["WW", "M1", "M2", "M3", "M4", "M5", "FA", "FK", "FQ", "FW", "SS"]     # index = C++ 碼
PAY = ["M1", "M2", "M3", "M4", "M5", "FA", "FK", "FQ"]
GROUPS = ["NORMAL", "SUPER"]
GROUP_ZH = {"NORMAL": "一般模式", "SUPER": "Super 模式"}
# 步步高升參數：[extra] 第一層要依 extra_bet 取那一列的鍵
EX_KEYS = ["ss_weight", "fw_weight", "fill_weight", "fill_total", "super_gate", "fgfw_weight", "fw_kill", "fw_hit_weight", "ave_fw_hit", "eleven_gate"]
PLAIN_KEYS = ["extra_bet", "ss_value", "fw_value", "ss_trim_max", "feature_min", "to6_gate", "fill_symbols", "feature_spins", "extra_feature_spins", "spin_cap",
              "fw_max", "fw_hit_count", "eleven_count", "max_combo", "kill_gate_max", "kill_gate", "kill_respin_max", "jp_base", "jp_contrib",
              "line_bet", "play_line", "sym_ww", "sym_fw", "sym_ss", "sym_gw", "sym_yw", "sym_empty"]


def _root(doc: dict) -> pathlib.Path:
    return pathlib.Path(doc.get("md_path") or f"{DATA}/prob/prob-spec.md").resolve().parent.parent


def _live(doc: dict) -> dict:
    p = _root(doc) / CFG_REL
    if not p.exists():
        sys.exit(f"找不到快測設定檔 {p}（本款規格書無參數表，數值一律取自它）")
    return json.loads(p.read_text(encoding="utf-8"))


def _bet(go: dict) -> int:
    this = go["play_line"] * go["line_bet"]
    return this + (int(this * go["extra_bet_mult"]) if go["extra_bet"] == 1 else 0)


def generic(doc: dict) -> dict:
    """取代 P.generic：規格書沒有 §1 Pay table 與 strip 附錄 → 盤面、收費、賠率由快測設定檔給。"""
    go = _live(doc)
    if go.get("reels") != 5 or go.get("rows") != 3:
        sys.exit("快測設定檔盤面不是 5×3")
    pay = {s: {"3": go["odds"][i][2], "4": go["odds"][i][3], "5": go["odds"][i][4]} for i, s in enumerate(SYMS) if s in PAY}
    return {"board": {"rows": 3, "reels": 5, "slot_type": "WAYS", "bet": _bet(go), "src": f"{CFG_REL}（play_line × line_bet；規格書 §1 無基本規格表）"},
            "paytable": pay, "tiers": {s: "high" if s.startswith("M") else "low" for s in pay}, "strips_raw": {}}


def build(doc: dict, g: dict) -> dict:
    go = _live(doc)
    ex = go["extra_bet"]
    x3 = {k: go[k] for k in PLAIN_KEYS}
    for k in EX_KEYS:
        x3[k] = go[k][ex]
    sets = [[[SYMS[c] for c in reel] for reel in go["main_reels"]]]
    fg = {
        "model": MODEL, "groups": GROUPS, "group_zh": GROUP_ZH,
        "trigger": {"model": "count", "symbols": ["SS"], "min": go["feature_min"], "src": "主盤可見紅福 ≥ feature_min（C++ SS > 5）"},
        "x3": x3,
        "src": f"{CFG_REL}（extra_bet {ex}；[extra] 鍵已取第 {ex} 列）；規則 {ENGINE} freeGame／Play",
    }
    return {
        "board": {**g["board"], "line_bet": go["line_bet"], "wild": "WW", "wild_from_reel": 2,
                  "src": f"{g['board']['src']}；243 Ways 以第 1 軸實際符號為起點（WW 第 2 軸起替代，同 C++ checkPrize）"},
        "symbols": SYMS, "paytable": g["paytable"], "tiers": g["tiers"],
        "strips": {"sets": sets},
        "reelsets": [{"idx": 0, "w": 1, "use": [0, 0, 0, 0, 0], "desc": "線上主輪帶（單一組）", "src": f"{CFG_REL} main_reels"}],
        "mg": {"src": "每手：JP 提撥（上一手押注）→ 砍分閘門 RANDOM(kill_gate_max)（live 不砍）→ 5 軸停點 → 步步高升（SS 面額在此才抽）→ 243 Ways → Grand"},
        "fg": fg,
        "gaps": GAPS,
    }


def targets_extra(doc: dict) -> dict:
    rp = _root(doc) / REPORT_REL
    if not rp.exists():
        return {}
    rep = json.loads(rp.read_text(encoding="utf-8"))
    gm = rep.get("games", {})
    tot, mg, ft, jp = gm.get("Total", {}), gm.get("MainGame", {}), gm.get("FeatureGame", {}), gm.get("Jackpot", {})
    summ = {"rtp_total": round(100 * tot["rtp"], 4) if tot.get("rtp") else None, "rtp_main": round(100 * mg["rtp"], 4) if mg.get("rtp") else None,
            "rtp_free": round(100 * ft["rtp"], 4) if ft.get("rtp") else None, "rtp_jp": round(100 * jp["rtp"], 4) if jp.get("rtp") else None,
            "fg_freq": ft.get("freq"), "fg_avg": ft.get("multi"), "fg_spins": ft.get("playtimes"), "spins": rep.get("spins"), "tol": 0.6}
    return {"summary": {k: v for k, v in summ.items() if v is not None}, "src": f"{REPORT_REL}（Go 快測 {rep.get('spins', 0):,} 手，live）"}


def go_rules(cfg: dict, go: dict) -> list[dict]:
    """規格書 §4 空白：沒有可比的規格值 → 每組鍵列為「規格書缺」（ok None），並附來源標記（provenance）。"""
    root = pathlib.Path(cfg.get("_root") or DATA)
    prov = {}
    pp = root / PROV_REL
    if pp.exists():
        raw = json.loads(pp.read_text(encoding="utf-8"))
        prov = raw.get("keys", raw) if isinstance(raw, dict) else {}
    R = []

    def rule(key):
        src = prov.get(key)
        tag = src.get("source") if isinstance(src, dict) else (src if isinstance(src, str) else None)
        v = go.get(key)
        R.append({"key": f"{key}（規格書 §4 空白{'；來源 ' + tag if tag else ''}）", "ok": None, "spec": None,
                  "go": v if len(str(v)) < 160 else str(v)[:157] + "…"})
    for k in ["main_reels", "odds"] + PLAIN_KEYS + EX_KEYS:
        if k.startswith("sym_"):
            continue
        rule(k)
    return R


def go_fill(cfg: dict, go: dict) -> list[str]:
    """全部值本來就取自設定檔（build 已填）；這裡只確認 proto_build 給的 --go-config 與 adapter 讀的是同一份。"""
    x3 = cfg["fg"]["x3"]
    for k in PLAIN_KEYS:
        if go.get(k) != x3.get(k):
            sys.exit(f"--go-config 與 adapter 讀的 {CFG_REL} 不同（{k}）：請傳同一份設定檔")
    return []


GAPS = [
    {"id": "G-FX3P-1", "what": "規格書沒有參數表", "spec": "xlsx 無參數表分頁 → prob-spec §4 空白、無 strip 附錄（遊戲卡 ③⑤ 缺口）",
     "assume": f"盤面、賠率、輪帶、步步高升全部參數取自 {CFG_REL}；來源標記見 {PROV_REL}（🟩 線上 26／🟦 xlsx 3／🟦 engine 14／🟨 AI 補齊 1）",
     "check": "Go 逐局對照 0 不一致；L1 vs 快測", "go": ENGINE},
    {"id": "G-FX3P-2", "what": "快測口徑與線上 server 不同", "spec": "② game-spec.v1 §10 D-1～D-4",
     "assume": "雛型照快測（C++）：分數上限＝提前結束以預估值給分；出福＝逐格 fill_weight；Grand＝200 × 押注＋單機池；不模擬線上獨有鍵",
     "check": "Go 逐局對照（只能證明與快測一致，不證明與線上一致）", "go": f"{ENGINE} freeGame／Play"},
    {"id": "G-FX3P-3", "what": "JP 累積池跨手", "spec": "C++ 每手提撥 jp_contrib（用上一手押注），滿 15 格時取整付出",
     "assume": "雛型池狀態跨手保留（C.x3.state）；L1 以「長期全數付出＝提撥率」估池的 RTP", "check": "L1 JP RTP vs 快測 Jackpot", "go": f"{ENGINE} Play"},
    {"id": "G-FX3P-4", "what": "分數上限的 C++ 索引錯誤", "spec": "C++ 以 uwChanceSSSym[ubTempRowX][ubTempReelX]==FW 判斷（用錯索引）",
     "assume": "照抄 Go 註解的讀法（YW 迴圈沒跑過讀 [0][0]、跑過讀越界的 sc[1][0]）", "check": "Go 逐局對照", "go": f"{ENGINE} freeGame MaxCombo"},
    {"id": "G-FX3P-5", "what": "砍分閘門", "spec": "線上 base 9990／sub 530 對應 C++ KILL_GATE 2；正式不套（R-G1）",
     "assume": "live 設定 kill_gate = kill_gate_max → 恆不砍，但每手仍耗一次亂數（對齊 RNG）；開砍分時 L1 解析不成立（標 kill_active）", "check": "Go 逐局對照", "go": f"{ENGINE} Play"},
]
