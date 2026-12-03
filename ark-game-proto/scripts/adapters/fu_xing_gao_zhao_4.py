"""adapter：福星高照4（fu-xing-gao-zhao-4）— 3×5、243 Ways；SS（紅福）≥ 6 觸發 FG：5×4 福字收集盤（綠吸紅、金吸全盤、箭頭噴分、保底、滿盤 JP）。

FG 模型 = "fu-collect"（slot-core MODELS['fu-collect']）。抽值順序對齊 Go 快測（data/slot/fu-xing-gao-zhao-4/quicktest/engine/game/game_process.go，
福星指路原樣），數學流用整數權重（Intn）→ goparity/fu-collect_trace.go 可同 seed 逐局對照。

符號碼（FG 盤面）照 Go 引擎：0 空、2 紅福、3 +1Spin、4 綠 FF、5 金 FF、6 綠＋1Spin；箭頭 0 無、1 垂直、2 平行、3 全盤。

來源分工：
  - 盤面／收費／賠率：§1 基本規格＋Pay table（xlsx「規格簡述」分頁是別款文字 G-FX-7，不讀）。
  - 表 M-1 輪帶組、M-2 紅福倍數、M-3 表演權重（顯靈藏 SC／激熱預中；Go 用數學 RNG 抽 → 要照抽）。
  - 表 F-1～F-11、J-1、A-2：§4 參數表（xlsx 原樣排版，逐表寫讀法；F-8 八張表沒有標題，依順序判讀 → G-FX4-2）。
  - 規格書沒寫的（FG 起始手數、觸發門檻、MG 全盤事件）→ go_fill 由 Go 設定檔補並標來源。
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from proto_common import by_tid, num, walk_tables  # noqa: E402

MODEL = "fu-collect"
DATA = "data/slot/fu-xing-gao-zhao-4"
ENGINE = f"{DATA}/quicktest/engine/game/game_process.go"
REPORT_REL = "quicktest/qt-report/rtp-report.json"
GROUPS = ["ULTRA", "STRONG", "NORMAL", "WEAK"]                      # Go FREE_GAME_ID 0..3
GROUP_ZH = {"ULTRA": "超強組", "STRONG": "強組", "NORMAL": "中組", "WEAK": "弱組"}
GROUP_LABEL = {"超強組": 0, "強組": 1, "中組": 2, "弱組": 3}
GO_SYM = {"M1": 11, "M2": 12, "M3": 13, "M4": 14, "M5": 15, "FA": 21, "FK": 22, "FQ": 23, "WW": 1, "SS": 2}
FF_ROW = {"綠FF": 4, "金FF": 5, "綠+1": 6}                          # F-8 列名 → Go SymbolID
NONE, ADD, GREEN, GOLD, GADD = 0, 3, 4, 5, 6


def _n(s):
    return num(s) if s not in (None, "") else None


def _int_row(row, a, b, what):
    out = []
    for c in row[a:b]:
        v = _n(c)
        if v is None:
            sys.exit(f"{what}：非數字欄 {row}")
        out.append(int(v))
    return out


def _tabs(tabs, tid):
    xs = by_tid(tabs, tid)
    if not xs:
        sys.exit(f"prob-spec.md §4 缺表 {tid}")
    return [x["t"] for x in xs]


def _kv(tabs, tid, key):
    for t in _tabs(tabs, tid):
        for r in t["rows"]:
            if r[0].strip() == key:
                return int(_n(r[1]))
    sys.exit(f"表 {tid} 找不到「{key}」")


def _blocks(t, ncols):
    """xlsx 排版的分組表：列首為「<= 門檻／> 門檻」段落標記、「超強組…弱組」組名、「初始顆數」表頭、數字列 = 顆數＋ncols 欄權重。
    回 {gate: {group_idx: {count: [w…]}}}；gate = 'le'（≤ 門檻，Go Less）／'gt'（> 門檻，Go More）／None（不分段）。"""
    out: dict = {}
    gate, grp = None, None
    rows = [t["head"]] + t["rows"]
    for r in rows:
        c0 = (r[0] or "").strip()
        if "門檻" in c0 and ("<=" in c0 or "＜＝" in c0):
            gate = "le"
            continue
        if "門檻" in c0 and ">" in c0:
            gate = "gt"
            continue
        if c0 in GROUP_LABEL:
            grp = GROUP_LABEL[c0]
            continue
        v = _n(c0)
        if v is None or grp is None:
            continue
        out.setdefault(gate, {}).setdefault(grp, {})[int(v)] = _int_row(r, 1, 1 + ncols, f"表 {t.get('caption') or ''}")
    return out


def _merge(dst, src):
    for g, by in src.items():
        for k, v in by.items():
            dst.setdefault(g, {}).setdefault(k, {}).update(v)
    return dst


def build(doc: dict, g: dict) -> dict:
    tabs = walk_tables(doc, "params")
    # M-1 輪帶組
    m1 = _tabs(tabs, "M-1")[0]
    H = m1["head"]
    reelsets = []
    for r in m1["rows"]:
        if _n(r[0]) is None:
            continue
        reelsets.append({"idx": int(_n(r[0])), "use": [int(_n(r[H.index(f"R{k}")])) for k in range(1, 6)], "w": int(_n(r[H.index("權重")])),
                         "desc": r[H.index("組合說明")] if "組合說明" in H else "", "src": f"表 M-1 {r[-1]}"})
    sets = [g["strips_raw"][f"main_strip / Reels_{k}"] for k in range(2)]
    # M-2 紅福倍數（備註欄 = 倍數；權重欄）
    m2 = _tabs(tabs, "M-2")[0]
    H = m2["head"]
    score = [{"v": int(_n(r[H.index("備註")])), "w": int(_n(r[H.index("權重")]))} for r in m2["rows"] if _n(r[H.index("備註")]) is not None]
    # M-3 表演權重（Go 用數學 RNG 抽）：顯靈藏 SC 每軸 [無, 中上, 中下, 全]；沒顯靈才抽激熱預中 [不觸發, 觸發]
    m3 = _tabs(tabs, "M-3")
    feat = next(_int_row(r, 0, 4, "表 M-3") for r in m3[0]["rows"] if _n(r[0]) is not None)
    expect = next(_int_row(r, 0, 2, "表 M-3") for r in m3[1]["rows"] if _n(r[0]) is not None)
    # F-1 強度組：首列 = 顆數 6..12（欄 1..7），其後 4 列 = 組 0..3
    f1 = _tabs(tabs, "F-1")[0]
    hdr = next(r for r in f1["rows"] if _n(r[1]) is not None and all(_n(c) is not None for c in r[1:8]) and int(_n(r[1])) == 6)
    counts = [int(_n(c)) for c in hdr[1:8]]
    grp_rows = [r for r in f1["rows"] if r is not hdr and _n(r[1]) is not None and (r[0] or "").strip() and _n(r[0]) is None][:4]
    if len(grp_rows) != 4:
        sys.exit(f"表 F-1 組別列 {len(grp_rows)} ≠ 4")
    type_by_sc = {n: [int(_n(row[1 + i])) for row in grp_rows] for i, n in enumerate(counts)}
    # F-2 特殊格 [不轉出, 綠, 金]；F-4／F-5 一般格 [不轉出, +1, 綠, 金, 綠+1]
    special = _blocks(_tabs(tabs, "F-2")[0], 3)[None]
    normal: dict = {}
    for t in _tabs(tabs, "F-4"):
        _merge(normal, _blocks(t, 5))
    normal_max: dict = {}
    for t in _tabs(tabs, "F-5"):
        _merge(normal_max, _blocks(t, 5))
    for nm, d in (("F-4", normal), ("F-5", normal_max)):
        if set(d) != {"le", "gt"}:
            sys.exit(f"表 {nm} 沒讀到 ≤／> 門檻兩段：{list(d)}")
    spin_max, spin_gate = _kv(tabs, "F-3", "FG最大手數"), _kv(tabs, "F-3", "FG手數門檻")
    # F-6 箭頭上限；F-7 一般／反比
    arrow_max = [0] * 4
    for r in _tabs(tabs, "F-6")[0]["rows"]:
        arrow_max[GROUP_LABEL[r[0].strip() + "組"]] = int(_n(r[1]))
    arrow_mode = [None] * 4
    for r in _tabs(tabs, "F-7")[0]["rows"]:
        arrow_mode[GROUP_LABEL[r[0].strip()]] = [int(_n(r[1])), int(_n(r[2]))]
    # F-8：8 張無標題表，依序 = 一般 ≤門檻(超強,強)、一般 ≤(中,弱)、一般 >(超強,強)、一般 >(中,弱)、反比同序；另一張 kv = 反比 w（G-FX4-2）
    f8 = [t for t in _tabs(tabs, "F-8") if t["cls"] != "kv"]
    if len(f8) != 8:
        sys.exit(f"表 F-8 預期 8 張權重表，讀到 {len(f8)}")
    arrow = {"normal": {"le": [None] * 4, "gt": [None] * 4}, "inverse": {"le": [None] * 4, "gt": [None] * 4}}
    for k, t in enumerate(f8):
        mode, gate, pair = ("normal" if k < 4 else "inverse"), ("le" if k % 4 < 2 else "gt"), (0, 1) if k % 2 == 0 else (2, 3)
        for gi, grp in enumerate(pair):
            d = {}
            for r in t["rows"]:
                sid = FF_ROW.get(r[0].strip())
                if sid is None:
                    continue
                if mode == "normal":
                    d[sid] = _int_row(r, 1 + 4 * gi, 5 + 4 * gi, "表 F-8")
                else:
                    d[sid] = [int(_n(r[1 + gi])), 0, 0, 0]
            arrow[mode][gate][grp] = d
    inv_w = _kv(tabs, "F-8", "反比箭頭種類權重")
    # F-9 保底觸發（剩餘手數 0／1）、F-10 保底種類 [綠, 金, 綠+1]
    guar_spin = {}
    for r in _tabs(tabs, "F-9")[0]["rows"]:
        if _n(r[0]) is not None and _n(r[1]) is not None:
            guar_spin[int(_n(r[0]))] = [int(_n(r[1])), int(_n(r[2]))]
    guar_kind = {int(_n(r[0])): _int_row(r, 1, 4, "表 F-10") for r in _tabs(tabs, "F-10")[0]["rows"] if _n(r[0]) is not None and _n(r[1]) is not None}
    jp = _kv(tabs, "J-1", "巨獎")
    max_win = _kv(tabs, "F-11", "MAXWIN")
    rev = next(_int_row(r, 0, 2, "表 A-2") for t in _tabs(tabs, "A-2") for r in t["rows"] if _n(r[0]) is not None)
    fg = {
        "model": MODEL,
        "trigger": {"model": "count", "symbols": ["SS"], "min": counts[0],
                    "src": "表 F-1 初始顆數最小值 6（§1 規格簡述是別款文字，G-FX4-1）"},
        "groups": GROUPS, "group_zh": GROUP_ZH,
        "spins": None, "spins_src": "規格書未列（G-FX4-1）→ go_fill",
        "score": score, "score_src": "表 M-2（倍數 × Line bet；只抽可見 3 列的 SS）",
        "type_by_sc": type_by_sc, "type_src": "表 F-1（列序 = 組 0..3：金強／綠強／綠中／金中 = 超強／強／中／弱）",
        "special": special, "special_res": [NONE, GREEN, GOLD], "special_src": "表 F-2",
        "normal": normal, "normal_max": normal_max, "normal_res": [NONE, ADD, GREEN, GOLD, GADD], "normal_src": "表 F-4（一般）／F-5（滿盤前一格或到上限：+1Spin 歸零）",
        "spin_max": spin_max, "spin_gate": spin_gate, "spin_src": "表 F-3",
        "arrow_max": arrow_max, "arrow_mode": arrow_mode, "arrow": arrow, "inverse_w": inv_w, "arrow_res": [0, 1, 2, 3],
        "arrow_src": "表 F-6 上限／F-7 一般:反比／F-8 權重（欄序 不升級、垂直、平行、全盤；反比 = (w ÷ 方向上福數)²）",
        "guarantee": {"spin": guar_spin, "kind": guar_kind, "res": [GREEN, GOLD, GADD], "src": "表 F-9（剩餘手數 0／1）／F-10"},
        "jackpot": jp, "jp_src": "表 J-1（滿盤巨獎 × Line bet；Go 只記 recorder、不進單手贏分）",
        "max_win": max_win, "max_win_src": "表 F-11（× Line bet，封 FG 盤面總分）",
        "show": {"feature": feat, "expect": expect, "reverse": rev, "src": "表 M-3、A-2（表演；Go 用數學 RNG 抽，雛型照抽對齊）"},
        "src": "prob-spec §4 表 M-1～M-3、F-1～F-11、J-1、A-2",
    }
    return {
        "board": {"rows": 3, "reels": 5, "slot_type": "WAYS", "bet": 132, "line_bet": 1, "wild": "WW", "wild_from_reel": 1,
                  "src": "§1 基本規格：3×5（主）／4×5（FG）、All Ways、收費 132；贏分 = 賠率 × ways（Line bet 1）"},
        "symbols": list(g["paytable"]) + ["WW", "SS"], "paytable": g["paytable"], "tiers": g["tiers"],
        "strips": {"sets": sets},
        "reelsets": reelsets,
        "mg": {"all_board": None, "src": "MG：表 M-1 抽輪帶組 → 全盤事件空抽（go_fill）→ 停輪 → 每顆 SS 抽倍數 → 243 Ways → 表演權重"},
        "fg": fg,
        "gaps": GAPS,
    }


def targets_extra(doc: dict) -> dict:
    md = pathlib.Path(doc.get("md_path") or ".")
    rp = md.parent.parent / REPORT_REL
    if not rp.exists():
        return {}
    rep = json.loads(rp.read_text(encoding="utf-8"))
    gm = rep.get("games", {})
    tot = gm.get("Total", {})
    mg = gm.get("MainGame", {})
    fgx = next((v for k, v in gm.items() if k.startswith("FreeGame")), {})
    summ = {"rtp_total": round(100 * tot["rtp"], 4) if tot.get("rtp") else None, "rtp_main": round(100 * mg["rtp"], 4) if mg.get("rtp") else None,
            "rtp_free": round(100 * fgx["rtp"], 4) if fgx.get("rtp") else None, "fg_freq": fgx.get("freq"), "fg_avg": fgx.get("multi"),
            "spins": rep.get("spins"), "tol": 0.6}
    return {"summary": {k: v for k, v in summ.items() if v is not None}, "src": f"{REPORT_REL}（Go 快測 {rep.get('spins', 0):,} 手）"}


def go_rules(cfg: dict, go: dict) -> list[dict]:
    fg, R = cfg["fg"], []

    def rule(key, spec, gov):
        R.append({"key": key, "ok": None if spec is None else spec == gov, "spec": spec if len(str(spec)) < 160 else str(spec)[:157] + "…",
                  "go": gov if len(str(gov)) < 160 else str(gov)[:157] + "…"})
    for code, p in cfg["paytable"].items():
        rule(f"Odds[{GO_SYM[code]}] {code}", [0, 0, int(p["3"]), int(p["4"]), int(p["5"])], go["Odds"].get(str(GO_SYM[code])))
    rule("Bet_Cost", cfg["board"]["bet"], go["Bet_Cost"])
    ids = lambda reels: [[GO_SYM.get(s, -9) for s in r] for r in reels]  # noqa: E731
    rule("MainGameReelData（附錄 main_strip Reels_0／1）", "2 組 × 5 軸 逐格一致" if [ids(s) for s in cfg["strips"]["sets"]] == go["MainGameReelData"] else "不一致", "2 組 × 5 軸 逐格一致")
    rule("MainGameReelIndexSet（表 M-1）", [r["use"] for r in cfg["reelsets"]], go["MainGameReelIndexSet"])
    rule("MainGameReelSetWeight（表 M-1）", [r["w"] for r in cfg["reelsets"]], go["MainGameReelSetWeight"])
    rule("MainGameSymbolScore（表 M-2）", [[x["v"] for x in fg["score"]], [x["w"] for x in fg["score"]]], [go["MainGameSymbolScoreResult"], go["MainGameSymbolScoreWeight"]])
    rule("MainGameFeatureWeight（表 M-3）", fg["show"]["feature"], go["MainGameFeatureWeight"])
    rule("MainGameExpectWeight（表 M-3）", fg["show"]["expect"], go["MainGameExpectWeight"])
    rule("EnterFreeGameGate（表 F-1 最小顆數，G-FX4-1）", fg["trigger"]["min"], go["EnterFreeGameGate"])
    rule("FreeGameNum（規格書未列，G-FX4-1）", None, go["FreeGameNum"])
    rule("FreeGameTypeWeight（表 F-1）", {str(k): v for k, v in fg["type_by_sc"].items()}, {k: v for k, v in go["FreeGameTypeWeight"].items() if int(k) in fg["type_by_sc"]})
    rule("FreeGameSpecialSpaceResult", fg["special_res"], go["FreeGameSpecialSpaceResult"])
    rule("FreeGameSpecialSpaceWeight（表 F-2）", {str(gi): {str(k): v for k, v in by.items()} for gi, by in fg["special"].items()},
         {gi: {k: v for k, v in by.items() if int(k) in fg["type_by_sc"]} for gi, by in go["FreeGameSpecialSpaceWeight"].items()})
    rule("FreeGameSymbolResult", fg["normal_res"], go["FreeGameSymbolResult"])
    for key, src, gate in (("LessSpinGate", "normal", "le"), ("MoreSpinGate", "normal", "gt"), ("LessSpinMAXGate", "normal_max", "le"), ("MoreSpinMAXGate", "normal_max", "gt")):
        spec = {str(gi): {str(k): v for k, v in by.items()} for gi, by in fg[src][gate].items()}
        gov = {gi: {k: v for k, v in by.items() if int(k) in fg["type_by_sc"]} for gi, by in go[f"FreeGameNormalSpace{key}Weight"].items()}
        rule(f"FreeGameNormalSpace{key}Weight（表 {'F-4' if src == 'normal' else 'F-5'}）", spec, gov)
    rule("FreeGameSpinMax（表 F-3）", fg["spin_max"], go["FreeGameSpinMax"])
    rule("SpinGate（表 F-3）", fg["spin_gate"], go["SpinGate"])
    rule("ArrowMaxNum（表 F-6）", fg["arrow_max"], go["ArrowMaxNum"])
    rule("ArrowUpgradeTypeWeight（表 F-7）", fg["arrow_mode"], go["ArrowUpgradeTypeWeight"])
    rule("ArrowUpgradeResult", fg["arrow_res"], go["ArrowUpgradeResult"])
    for mode, key in (("normal", "ArrowUpgrade{}SpinWeight"), ("inverse", "InverseArrowUpgrade{}SpinWeight")):
        for gate, lm in (("le", "Less"), ("gt", "More")):
            spec = [{str(s): w for s, w in d.items()} for d in fg["arrow"][mode][gate]]
            rule(key.format(lm) + "（表 F-8，依表序判讀 G-FX4-2）", spec, go[key.format(lm)])
    rule("InverseArrowMoreSpinSet（表 F-8 反比 w）", fg["inverse_w"], go["InverseArrowMoreSpinSet"])
    rule("FreeGameGuarenteeSpinWeight（表 F-9）", [fg["guarantee"]["spin"][k] for k in sorted(fg["guarantee"]["spin"])], go["FreeGameGuarenteeSpinWeight"])
    rule("FreeGameGuarenteeResult", fg["guarantee"]["res"], go["FreeGameGuarenteeResult"])
    rule("FreeGameGuarenteeWeight（表 F-10）", {str(k): v for k, v in fg["guarantee"]["kind"].items()}, {k: v for k, v in go["FreeGameGuarenteeWeight"].items() if int(k) in fg["type_by_sc"]})
    rule("JackpotMultiple[0]（表 J-1）", fg["jackpot"], go["JackpotMultiple"][0])
    rule("MaxWin（表 F-11）", fg["max_win"], go["MaxWin"])
    rule("ReverseWeight（表 A-2）", fg["show"]["reverse"], go["ReverseWeight"])
    rule("MainGameAllBoard（規格書無，G-FX4-3）", None, [go["MainGameAllBoardResult"], go["MainGameAllBoardWeight"]])
    rule("IsItemCard／GuarenteeSpinEnable（道具卡／MG 保底，本局關閉）", None, [go.get("IsItemCard"), go.get("GuarenteeSpinEnable")])
    return R


def go_fill(cfg: dict, go: dict) -> list[str]:
    fg = cfg["fg"]
    fg["spins"], fg["spins_src"] = go["FreeGameNum"], "Go 設定檔 FreeGameNum（規格書未列，G-FX4-1）"
    res, w = go["MainGameAllBoardResult"], go["MainGameAllBoardWeight"]
    if any(x for x, ww in zip(res, w) if ww):
        sys.exit("Go 設定檔的 MG 全盤事件有權重：fu-collect 未實作（G-FX4-3）")
    cfg["mg"]["all_board"] = {"result": [0] * len(w), "weight": w,
                              "src": "Go 設定檔 MainGameAllBoardWeight（規格書無此表；只有結果 0 有權重 → 恆不觸發，空抽一次對齊 RNG，G-FX4-3）"}
    if go.get("IsItemCard") or go.get("GuarenteeSpinEnable"):
        sys.exit("Go 設定檔開了道具卡或 MG 保底：fu-collect 未實作")
    return ["fg.spins", "mg.all_board"]


GAPS = [
    {"id": "G-FX4-1", "what": "FG 起始手數與觸發門檻", "spec": "§1 xlsx「規格簡述」是別款文字（G-FX-7）；§4 沒有手數表",
     "assume": "門檻 = 表 F-1 最小初始顆數 6；起始手數由 Go 設定檔 FreeGameNum 補（8）", "check": "FG 觸發率、平均手數 vs 快測", "auto": "fg_rate",
     "go": f"{ENGINE} freeGameProcess：remain_spin_num = probSetting.FreeGameNum；check.specialGameCheck：total_sc_num >= EnterFreeGameGate"},
    {"id": "G-FX4-2", "what": "表 F-8 八張權重表各是哪個模式／門檻／組別", "spec": "八張表沒有標題，只有欄名「不升級、垂直、平行、全盤」重複兩次",
     "assume": "依順序：一般 ≤門檻（超強｜強）、一般 ≤（中｜弱）、一般 >（超強｜強）、一般 >（中｜弱），反比四張同序（每列只有首欄權重）",
     "check": "go_rules ArrowUpgrade*／InverseArrowUpgrade* 逐鍵一致", "go": f"{ENGINE} Step 3：ArrowUpgrade{{Less,More}}SpinWeight[free_game_type][symbolID]"},
    {"id": "G-FX4-3", "what": "MG 全盤事件", "spec": "規格書無此表", "assume": "Go 每手停輪前空抽一次（只有結果 0 有權重）；雛型照抽，只為對齊 RNG",
     "check": "Go 逐局對照 0 不一致", "go": f"{ENGINE} mainGameProcess：GetResultByWeight(MainGameAllBoardResult, MainGameAllBoardWeight)"},
    {"id": "G-FX4-4", "what": "保底的觸發條件與落點", "spec": "表 F-9：「剩餘手數為 0 或 1 局仍然沒有轉出 FF」",
     "assume": "「沒有轉出」= 整場 FG 至今 0 顆新福（不是本手）；落點每手都先在本手空格均等抽一次（不論是否觸發）",
     "check": "Go 逐局對照", "go": f"{ENGINE}：guarentee_pos_idx 每手抽；if remain-actually <= 1 && totalAccumulatedCount == 0"},
    {"id": "G-FX4-5", "what": "箭頭「方向上福數」與一般模式的歸零", "spec": "表 F-8 反比 = (w ÷ 數量)²；沒寫數量是否含自己、一般模式打不到的方向怎麼處理",
     "assume": "數量不含自己、只數非空格；一般模式直向 0 顆 → 垂直權重歸零、橫向 0 顆 → 平行歸零（全盤不歸零）",
     "check": "Go 逐局對照", "go": f"{ENGINE} Step 4～5：colSum／rowSum／totalSum"},
    {"id": "G-FX4-6", "what": "收集順序與箭頭噴分範圍", "spec": "未寫", "assume": "本手新綠（含綠＋1）逐軸逐列先收紅福總和 → 再新金吸全盤（不含自己）；有箭頭就把收集後分數加給方向上每個非空格",
     "check": "Go 逐局對照", "go": f"{ENGINE} HandleCollection／ApplyArrowPower"},
    {"id": "G-FX4-7", "what": "封頂與 JP 的作用點", "spec": "表 F-11 MAXWIN、表 J-1 巨獎",
     "assume": "照 Go 快測：只封 FG 盤面總分（不含觸發那手、不含 JP）；JP 另記、不進單手贏分（線上 server 的口徑不同，見 kb/code.md E-1、E-3）",
     "check": "Go 逐局對照", "go": f"{ENGINE}：if totalWin > MaxWin*Line_bet；jackpotManager.WinJackpot 只進 recorder"},
]
