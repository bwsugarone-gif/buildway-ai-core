# Insurance AI / Group Training AI

This app was migrated from `Buildway AI Group Training System` into the Buildway AI Core structure.

## Current status
- Keep FOS-derived `core/` as the main Buildway AI Core.
- This app lives under `apps/insurance_ai/` and must not modify Stock AI directly.
- Original group training business logic is kept under `apps/insurance_ai/domain/`.
- CRM helper modules are kept under `apps/insurance_ai/crm_shared/` for review before promotion into shared core.

## Run target
Main Streamlit app:

```bash
streamlit run apps/insurance_ai/app.py
```

## Migration rule
For Codex / Cline:

> Only work inside `apps/insurance_ai/` and `tests/insurance_ai/` unless explicitly instructed. Do not refactor `core/` and do not modify `apps/stock_ai/`.
