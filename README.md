# Buildway AI Core

由原本 Stock AI / FOS 重整而成的多產品 AI Core 架構。

## 核心概念

- `core/`：共用引擎，例如 LLM、PDF、資料可信度、報告生成、通用工具。
- `apps/stock_ai/`：原本 FOS / Stock AI 產品。
- `apps/beauty_hair_ai/`：Beauty Hair / AI 頭皮智能分析產品預留位置。
- `apps/football_ai/`：Football AI 預留位置。
- `apps/insurance_ai/`：Insurance AI 預留位置。
- `shared/`：共用素材，例如 fonts、logo、templates。
- `tests/stock_ai/`：原 Stock AI 測試。

## 建議開發規則

1. 新產品只放入 `apps/<產品名>/`。
2. `core/` 只放真正跨產品共用的能力。
3. 不要將 Beauty Hair、Football、Insurance 的業務邏輯寫進 Stock AI。
4. Codex / Cline 任務要指定：只處理目標 app，不要大規模重構 core。

## 預設啟動

```bash
streamlit run streamlit_app.py
```

目前會預設開啟 `apps.stock_ai.app`。
