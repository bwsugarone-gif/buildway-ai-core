# Insurance AI Merge Review

## Decision
Do not rebuild Insurance AI from zero. Merge it as a separate app under `apps/insurance_ai/`.

## Why
The uploaded project already contains working Streamlit Group Training screens, domain agents, services, SQLite schema, i18n files, OCR flow, and tests. Rebuilding would waste time and may reintroduce bugs already fixed.

## What was migrated
- legacy Group Training Streamlit app -> `apps/insurance_ai/`
- `verticals/group_training/` -> `apps/insurance_ai/domain/`
- `verticals/crm/` -> `apps/insurance_ai/crm_shared/`
- selected tests -> `tests/insurance_ai/`
- selected docs -> `docs/insurance_ai/`
- database schema only -> `apps/insurance_ai/database/schema.sql`

## What was intentionally excluded
- `.git/`
- `.pytest_cache/`
- `.playwright-cli/`
- browser screenshots and logs
- SQLite runtime database files
- Chroma/vector DB runtime files
- old output logs

## Next step
Run a smoke test after fixing import paths if needed:

```bash
python -m compileall apps/insurance_ai
pytest tests/insurance_ai -q
streamlit run apps/insurance_ai/app.py
```
