# Buildway AI Core

企業級多行業 AI 平台核心

## Modules

## Buildway AI Group Training System

Current Streamlit Cloud entrypoint:

```bash
streamlit_app.py
```

Local direct run:

```bash
python -m streamlit run apps/insurance_ai/app.py
```

Module:

```text
apps/insurance_ai
```
### ✅ Stock AI

狀態：Production Ready

測試：90 Passed

功能：

* 股票分析
* Multi-Agent 分析
* PDF 報告
* 公司資料分析

---

### ✅ Insurance AI

狀態：MVP Ready

測試：39 Passed

功能：

* CRM
* Daily Activity Log
* AI Training Agent
* Manager Dashboard

---

### 🚧 Beauty Hair AI

狀態：Planning

規劃功能：

* AI 頭皮分析
* 頭皮健康報告
* 客戶追蹤系統
* AI 預約及回購提醒

---

### 🚧 Football AI

狀態：Planning

規劃功能：

* 賽事分析
* AI 預測
* PDF 報告

---

## Python Version

3.11.9

---

## Architecture

```text
apps/
├── stock_ai
├── insurance_ai
├── beauty_hair_ai
├── football_ai

core/
shared/
docs/
tests/
```
