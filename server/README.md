# Package Operator Demo API

Local FastAPI prototype for the expanded Package Operator demo. All records and integration results are synthetic.

## Run

From the repository root:

```bash
uvicorn server.app.main:app --reload
```

Then open `http://127.0.0.1:8000/docs` for the interactive API documentation.

## Test

```bash
python -m unittest discover -s server/tests -v
```

## Integration modes

By default, the integration endpoint uses local demo adapters and makes no external network calls. To enable live HTTP adapters, set `PACKAGE_OPERATOR_LIVE_INTEGRATIONS=true` and configure `PACKAGE_OPERATOR_<PROVIDER>_URL` plus an optional `PACKAGE_OPERATOR_<PROVIDER>_API_KEY` for `crm`, `calendar`, `sms`, `email`, `e_sign`, or `carrier`. Credentials are never hardcoded. Audit events preserve the adapter's synthetic flag; the audit feed is marked synthetic only when all recorded events are synthetic.

## Main endpoints

- `POST /api/receptionist/intake`
- `POST /api/insurance/needs`
- `POST /api/estate/checklist`
- `POST /api/portal/appointments`
- `POST /api/portal/documents`
- `POST /api/portal/esign`
- `GET /api/portal/status`
- `POST /api/service/reviews`
- `POST /api/service/claims`
- `POST /api/integrations/{provider}/sync`
- `POST /api/compliance/consent`
- `GET /api/compliance/audit`
- `GET /api/education`
- `POST /api/education/retirement`
- `GET /api/analytics`
