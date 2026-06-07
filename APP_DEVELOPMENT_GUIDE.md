# Buildway AI Core App Development Guide

## Core Principle

Buildway AI Core 是多行業、多客戶共用平台。未來新增客戶或新增同業案例時，應擴展現有 app 與 tenant model，而不是複製整個專案。

## Repository Rule

未來新客戶：

* 不要建立新 Repo
* 不要建立新 AI Core
* 不要複製整個專案
* 不要為單一客戶 fork 出另一套核心架構

## App Rule

同一行業應使用同一個 app。

例如 Beauty Hair 行業：

```text
apps/beauty_hair_ai/
```

不應為不同髮廊或美容院建立：

```text
apps/beauty_hair_client_a/
apps/beauty_hair_client_b/
apps/client_specific_ai/
```

## Tenant Separation

不同客戶應透過資料層與設定層區分：

* `tenant_id`
* `company_id`
* role / permission
* app configuration
* customer data scope

範例：

```text
apps/beauty_hair_ai
├── tenant_id: salon_a
├── tenant_id: salon_b
└── tenant_id: salon_c
```

## Standard App Structure

每個 app 建議採用以下結構：

```text
apps/<industry_ai>/
├── agents/
├── data/
├── reports/
├── services/
├── tests/
├── app.py
└── README.md
```

## Shared Layer Rule

跨 app 共用能力應放在：

```text
core/
shared/
```

但新增 shared 或 core 能力前，必須確認：

* 至少兩個 app 會使用
* 不會引入單一行業特有邏輯
* 不會破壞既有 Stock AI 或 Insurance AI 測試

## Industry App Rule

行業專屬功能應留在該 app 內。

範例：

* Stock AI 股票分析：`apps/stock_ai/`
* Insurance AI CRM / training：`apps/insurance_ai/`
* Beauty Hair AI 頭皮分析與預約提醒：`apps/beauty_hair_ai/`
* Football AI 賽事分析與預測：`apps/football_ai/`

## Testing Rule

新增或修改 app 時，應保留既有測試基線：

* Stock AI：90 Passed
* Insurance AI：39 Passed

新增 app 應建立自己的測試範圍，但不得修改既有 app 測試來掩蓋功能問題。

## Delivery Rule

客戶交付應以設定與資料隔離完成，不以複製 repo 完成。

建議流程：

1. 確認客戶所屬行業 app。
2. 建立 `tenant_id` / `company_id`。
3. 設定權限與資料範圍。
4. 加入必要 app-level configuration。
5. 為該 tenant 加入 demo data 或 onboarding data。
6. 執行對應 app 測試。

## Prohibited Pattern

以下做法不建議：

* 每個客戶建立一個新 repo。
* 每個客戶複製一份 AI Core。
* 在 `core/` 寫入單一客戶業務邏輯。
* 把行業專屬功能放入 shared layer。
* 為短期 demo 破壞既有 app 測試。
