# FOS → Buildway AI Core 重整計劃

## 已完成的結構調整

```text
buildway-ai-core/
├── core/
├── apps/
│   ├── stock_ai/
│   ├── beauty_hair_ai/
│   ├── football_ai/
│   └── insurance_ai/
├── shared/
├── tests/
├── docs/
├── scripts/
├── requirements.txt
├── runtime.txt
└── streamlit_app.py
```

## 原則

Stock AI 是第一個產品 app。FOS 成熟底層保留於 `core/`。
未來 Beauty Hair AI 不要直接混入 Stock AI，而是在 `apps/beauty_hair_ai/` 開發。

## 下一步建議

1. 先跑 smoke test：`streamlit run streamlit_app.py`。
2. 修正因搬路徑造成的 import 問題。
3. 將 `core/` 內股票專屬模組逐步移回 `apps/stock_ai/`，不要一次大搬家。
4. 建立 Beauty Hair AI V1：圖片上載 → Vision AI → 頭皮評分 → PDF。

## Codex / Cline 指令重點

- 不要修改 Python 版本，固定 Python 3.11.9。
- 不要刪除 Stock AI 原功能。
- 不要把新產品塞入 Stock AI。
- 每次只處理一個 app。
