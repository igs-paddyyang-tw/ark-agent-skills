---
name: ark-pixi-release
description: |
  PixiJS 跨平台 Release Gate（Web＋iOS＋Android，Capacitor 9）：判斷專案能不能出版，任何必要檢查失敗就停，不產生「成功」結論。
  V1 Compatibility Gate（本版）：只檢查、不建置、不安裝、不修改專案 —— 工具鏈與依賴版本（只認 lockfile 實際解析版本，支援 npm／pnpm）、
  Vite 設定、Capacitor 設定、iOS 專案靜態檢查（workspace／scheme 自動偵測、Deployment Target、Bundle ID、ATS、Privacy Manifest）、
  Android Gradle 檢查（compileSdk／targetSdk／minSdk、applicationId、簽章密碼不得寫死）；統一退出碼與 JSON＋Markdown 報告，
  部分平台成功一律 NOT READY。
  使用此 Skill 當使用者提及：PixiJS 打包、雙平台打包、跨平台打包、Capacitor、iOS 打包、Android 打包、AAB、IPA、
  App 上架前檢查、Release Gate、相容性檢查、targetSdk 36、Xcode 版本、Web 遊戲包成 App、魚機 App 化、release-config。
  不適用於：網頁遊戲本身的 Client／Server 與 Web 素材打包（→ ark-web-game）、瀏覽器 e2e 劇本（→ ark-browser-tool）、
  Android 模擬器上的遊戲 QA（→ ark-mobile-adb）、容器化部署（→ ark-docker-deploy）。
metadata:
  schema_version: "1.2"
  # 只列測試實際跑過的：scripts/tests 49 passed（工具鏈打樁）；實跑對象 aidev zombie-single、paddy-lobby（App 殼＋10 個來源，pnpm monorepo）
  tested_against:
    python: "3.12"
    pytest: "9.1.1"
  status: experimental
  category: ops
  form: executor
  domain: general
  outputs:
    - { format: data, audience: ai }
    - { format: md, audience: both }
  render: none
  depends_on: []
  author: paddyyang
  version: "0.2.0"
  updated: 2026-12-10
---

# ark-pixi-release 0.2 — PixiJS Cross-Platform Release Engineer

> **一句話**：先準確判斷「這個專案現在能不能出版、差在哪」，再讓 agent 建置；判定權在腳本，agent 讀報告。
> 規格：kiro-cli `docs/specs/pixi-cross-platform-release-spec.md`（v0.3）。本版＝規格 §8 **V1 Compatibility Gate**。

## 觸發條件

- 「PixiJS 打包成 App」「雙平台／跨平台打包」「Capacitor」「iOS／Android 打包」「AAB／IPA」
- 「上架前檢查」「Release Gate」「相容性檢查」「targetSdk 36」「Xcode 版本夠不夠」

## 三原則（違反即錯）

1. **可重複**：版本以 lockfile 為準；基準集中在 `config/compatibility-matrix.json`，不自動升級。
2. **不破壞專案**：Gate **不修改** package.json、Gradle、Xcode、簽章設定，不安裝套件；只檢查並給「改成什麼」。報告只寫到 `--out`。
3. **不混淆建置與上架**：Gate 通過 ≠ 商店接受；`release.uploadToStores` 預設 false，Gate 內永遠不上傳。

## 用法

```bash
S=.kiro/skills/ark-pixi-release/scripts
cp .kiro/skills/ark-pixi-release/examples/release-config.example.json output/<遊戲>/release-config.json   # 改成專案值
python3 $S/preflight.py --config output/<遊戲>/release-config.json --out output/<遊戲>   # 全部檢查＋報告
python3 $S/check_versions.py --config ...      # 也可單獨跑：check_dependencies／check_vite／check_capacitor／check_ios／check_android
```

- 設定檔建議放專案外（例如 `output/<遊戲>/`），`project.root` 可寫絕對路徑或相對於設定檔的路徑。
- `ios.workspace`／`ios.scheme` 設 null 會自動偵測；有填但和偵測結果不同 → BLOCK。
- **App 殼打包多個 Vite 專案**（例：大廳＋多款遊戲組成一個 App）：`project.root` 指 App 殼（有 capacitor.config／android／ios），
  `web.sources` 列各遊戲／大廳目錄（相對 project.root；字串或 `{"path": ..., "outputDir": "dist"}`）。
  pixi.js／vite 版本與 vite.config 改成**逐一來源**檢查（訊息前綴［來源名］）；不用 PixiJS 的來源（大廳）記 INFO，但至少要有一個來源用 PixiJS；
  Capacitor 版本、webDir、原生專案仍看 App 殼。沒設 `web.sources`＝單一專案模式，行為與 0.1 相同。
- 秘密只寫環境變數**名稱**（`keystorePasswordEnv`），寫值會被擋（CFG-004）。

## 檢查項目（V1）

| 腳本 | 檢查 | 主要 ID |
|---|---|---|
| `check_versions.py` | （有 `web.sources` 時 pixi／vite 逐一來源）Node、套件管理器（npm／pnpm／yarn，依 packageManager 欄位）；pixi.js、vite、@capacitor/* 的 **lockfile 解析版本**；Capacitor 主版一致 | VER-* |
| `check_dependencies.py` | lockfile 存在、與 package.json 一致（pnpm 比對 specifier）、關鍵依賴用範圍宣告、Release 相關檔有未提交變更 | DEP-001～004 |
| `check_vite.py` | （有 `web.sources` 時逐一來源）原生 App 要 `base: './'`、sourcemap（含環境變數控制的警告）、server.fs.allow、outDir 與設定一致 | VITE-001～006 |
| `check_capacitor.py` | capacitor.config 存在、webDir、正式版不得有 server.url／cleartext、appId 一致 | CAP-001～005 |
| `check_ios.py` | ios/ 專案、workspace／scheme 偵測、Deployment Target、Bundle ID、Team、ATS、權限描述、PrivacyInfo；macOS 才查 Xcode／SDK | IOS-001～010、IOS-100～103 |
| `check_android.py` | android/ 專案、applicationId、compileSdk／targetSdk／minSdk（認 variables.gradle）、簽章密碼不得寫死、debuggable、明文流量、JDK、ANDROID_HOME、SDK platform | AND-* |

🔴 Android 的 targetSdk 在 V1 讀 Gradle 宣告；Google Play 看的是**合併後 Manifest＋實際 AAB**，V2 才驗（報告會列 AND-020 提醒）。

## 退出碼與整體狀態

| Code | 意義 |
|---|---|
| 0 | COMPATIBLE（全部通過；警告不擋） |
| 1 | 一般／專案設定不符（vite、capacitor、原生專案） |
| 2 | 版本不相容 |
| 5 | 簽章問題 |
| 6 | 上架條件不完整 |
| 7 | release-config 本身錯誤 |
| 8 | UNVERIFIED：啟用的平台有項目無法判斷（例：在 Linux 跑 iOS 段）——**不是通過**（Paddy 12-09 定案） |

多類同時失敗取優先序：設定 7 > 版本 2 > 簽章 5 > 其他。**任何啟用平台失敗 → Overall NOT READY**；停用的平台標 DISABLED、不計入。

## 報告

`<out>/reports/compatibility.json`（`ark-pixi-release/compatibility@1`：overall、exit_code、platforms、findings[id/level/category/platform/evidence/fix]）
＋ `<out>/reports/release-summary.md`（給人看：各平台狀態、BLOCK 清單附修正方式）。
給使用者回報時：先講 Overall 與各平台狀態，再列 BLOCK 的修正方式；不要貼整份 JSON。

## 還沒有的（V2／V3）

建置（Web dist、Archive／IPA、bundleRelease）、`serve_dist.py` 實際 dist 靜態伺服測試、AAB／IPA／簽章驗證、
資源包 Manifest（sha256／size）與回滾、跨平台 e2e、Store Readiness 報告 —— 見規格 §8。

## 版本紀錄

| 版本 | 日期 | 變更 |
|---|---|---|
| 0.2.0 | 2026-12-10 | `web.sources`：App 殼打包多個 Vite 專案（大廳＋多款遊戲）時，pixi／vite 版本與 vite.config 逐一來源檢查；CFG-013 來源路徑守門；49 項測試（新增殼無 sources 必紅、7 條來源規則反證）；實跑 paddy-lobby（10 個來源）只剩 JDK／SDK |
| 0.1.1 | 2026-12-09 | 退出碼 8（UNVERIFIED）由 Paddy 定案；文件與註解同步 |
| 0.1.0 | 2026-12-09 | V1 Compatibility Gate：6 支檢查＋preflight、統一退出碼、JSON＋MD 報告、pnpm lockfile 解析；40 項測試（14 條規則各有壞樣本反證）；首個實跑對象 aidev 單人全城屍控 |
