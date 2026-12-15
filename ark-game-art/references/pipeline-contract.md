# pipeline-contract.md — run 目錄、各站 I/O、exit 碼（結構契約，腳本照這份）

## 一次 run 一個角色一個目錄

```
<run>/
├─ input/<原素材>            原樣副本，任何一站都不改寫、不搬、不刪
├─ cut/<id>.png ＋ .json     去背結果與報告（key、門檻、移除比例、軟邊像素數）
├─ art-request.json          （AI 狀態列才有）key、格子、各狀態格數與動作
├─ ref/ guides/ prompts/ raw/（AI 狀態列才有）參考圖、版面導引、提詞、模型產出
├─ frames/<state>/<id>_<state>_NN.png ＋ frames/frames.json
├─ variants/<變體>/…          換色後的逐格（結構同 frames/）
└─ atlas/  atlas-<變體>/
   ├─ <id>.png ＋ <id>.json   PixiJS 圖集（TexturePacker hash；trimmed＋anchor）
   ├─ manifest.json           單一事實：cell、anchor、states{frames,fps,loop}、atlas sha256、key
   ├─ assetpack/<id>{tps}/    逐格 PNG（給 AssetPack 重打）
   ├─ preview.html            離線預覽（零外部請求）
   └─ qa/<state>.gif、contact.png、qa-report.json
```

## 各站

| 站 | 腳本 | 讀 | 寫 | AI？ |
|---|---|---|---|---|
| 去背 | art_cutout.py | 素材 | cut/ | 否 |
| 切格 | art_slice.py | cut（連續圖） | frames/ | 否 |
| 衍生 | art_derive.py | cut（單張立繪） | frames/ | 否 |
| 換色 | art_recolor.py | frames/ | variants/ | 否 |
| 產圖準備 | art_prompt.py | 立繪 | art-request.json、ref/、guides/、prompts/ | 否（只寫提詞） |
| **產圖** | 你手上的影像模型 | ref＋guide＋prompt | raw/<state>.png | **是，唯一的 AI 步驟** |
| 打包 | art_pack.py | frames/ 或 variants/ | atlas/ | 否 |
| 驗收 | art_qa.py | atlas/ | atlas/qa/ | 否 |
| 引擎驗證（選用） | art_pixi_check.py | atlas/ | — | 否 |
| 一鍵 | art_run.py | 素材 或 `--from-raw <run>` | 以上全部 | — |

AI 步驟之外全部決定性：同環境、同輸入、同參數 → 圖集逐位元組相同（測試 T2 在驗）；Pillow／NumPy／scipy 版本不同時像素可能微差。

## exit 碼

| 碼 | 意義 | 該做什麼 |
|---|---|---|
| 0 | 成功／QA pass | 交付 atlas/ |
| 1 | QA 有 P1（key 殘留、被裁、地面漂移） | 照訊息調參數重跑該站；不交付 |
| 2 | 失敗即擋：邊框非單一色、切格數不符、raw 未齊、圖集超限、QA P0 | 不產半套；修輸入或參數 |

## frames.json（切格／衍生的產物，打包的輸入）

```json
{"name":"kitsu","cell":[268,206],"anchor":{"x":0.5,"y":0.9903},"align":"bottom","pad":2,"key":"#00FF00",
 "states":{"idle":{"frames":8,"files":["kitsu_idle_00.png","…"],"fps":8,"loop":true,"derived":true}}}
```
同一個 frames/ 目錄只能有一種格子尺寸；slice 的 `--append` 會把舊狀態一起重排成聯集格子。衍生與切格不要混寫同一目錄。

## manifest.json（消費端只讀這份＋圖集）

```json
{"name":"kitsu","generator":"ark-game-art 1.0.0","key":"#00FF00","cell":[268,206],"anchor":{"x":0.5,"y":0.9903},"pixel":false,
 "atlas":{"image":"kitsu.png","data":"kitsu.json","size":[814,804],"sha256":"…"},
 "states":{"idle":{"frames":8,"fps":8,"loop":true,"derived":true},"attack":{"frames":6,"fps":12,"loop":false,"derived":true}}}
```
