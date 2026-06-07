# Buildway AI Core Repository Review

日期：2026-06-07

## Review Scope

本次檢查範圍：

* `debug_audit/`
* `reports/`
* `docs/`
* `assets/`

本次只做 repository standardization 文件與空架構整理，未修改 `core/`、`tests/`、`apps/stock_ai/` 或 `apps/insurance_ai/` 功能。

---

## debug_audit/

### 目前內容

包含 Stock AI payload audit 測試產生的 JSON 檔案，例如：

* `0688_payload_audit.json`
* `0941_payload_audit.json`
* `12345_payload_audit.json`
* `3416_payload_audit.json`
* `ui_key_audit.json`

### 保留原因

* 可用於追蹤 Stock AI payload 結構與資料品質。
* 對 regression smoke test 與 audit script 有參考價值。
* 可協助日後比較不同版本的分析輸出。

### 刪除建議

* 不建議長期提交大量 runtime audit output。
* 若檔案只是測試過程產生的暫存結果，建議加入 `.gitignore` 或定期清理。
* 若需要保留，建議只保留少量 canonical sample。

### 未來用途

* 作為 Stock AI payload contract sample。
* 作為 debug / QA baseline。
* 可延伸為 `docs/stock_ai/audit_samples/` 或測試 fixtures。

---

## reports/

### 目前內容

目前只有 `.gitkeep`，作為報告輸出目錄預留。

### 保留原因

* Stock AI 與未來多行業 app 都可能需要輸出 PDF 或分析報告。
* 保留空目錄有助於建立一致 runtime output convention。

### 刪除建議

* 不建議刪除。
* 建議避免提交實際生成的客戶報告或敏感資料。

### 未來用途

* PDF 報告輸出。
* Demo report sample。
* CI 或 QA 產生的短期報告暫存。

---

## docs/

### 目前內容

包含 Stock AI roadmap、fund research milestone，以及 Insurance AI 文件：

* `V4_1_ROADMAP.md`
* `V4_2_FUND_RESEARCH_REPORT_MILESTONE.md`
* `docs/insurance_ai/`

### 保留原因

* 保存產品路線圖、交付計劃與 onboarding 資訊。
* 對多 app 架構演進與客戶交付有直接參考價值。
* 可作為 Buildway AI Core 內部知識庫。

### 刪除建議

* 不建議刪除。
* 建議未來按 app 分類，例如 `docs/stock_ai/`、`docs/insurance_ai/`、`docs/beauty_hair_ai/`。

### 未來用途

* App roadmap。
* 客戶 onboarding。
* SaaS model 與 tenant model 說明。
* Release note 與 QA checklist。

---

## assets/

### 目前內容

包含：

* `assets/logo.png`
* `assets/fonts/`

### 保留原因

* Logo 與字型是 PDF、Streamlit UI、報告輸出共用資產。
* 對 Stock AI PDF readability test 與客戶展示有用途。

### 刪除建議

* 不建議刪除。
* 若未來加入大量圖片或客戶素材，建議分 app 或分 tenant 存放，避免混入核心資產。

### 未來用途

* 共用品牌資產。
* PDF 報告字型。
* App icon、logo、template 圖片。

---

## Overall Recommendation

* 保留 `reports/`、`docs/`、`assets/`。
* `debug_audit/` 可保留作為短期 QA baseline，但建議未來整理為 fixtures 或加入 ignore policy。
* 不應將客戶敏感報告、runtime output、大量 debug artifact 長期提交到 repository。
