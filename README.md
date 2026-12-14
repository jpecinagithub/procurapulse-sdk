# ProcuraPulse Python SDK

Free, dependency-free Python client for the **ProcuraPulse API**: structured
public procurement data for Spain and the EU — TED notices with place of
performance in Spain plus Spain's PLACSP platform, normalized into one model
with buyer, CPV, territory (NUTS), amounts, deadlines, award winners and a
link to the official notice. Saved-search alerts with signed webhooks are
included in every plan.

Subscribe and get your key on RapidAPI:
<https://rapidapi.com/jpecina/api/procurapulse-spain-eu-public-tenders-api>

| Plan | Price | Requests/month | Webhook alerts |
|---|---:|---:|---:|
| BASIC | $0 | 250 | 1 |
| PRO | $4.99 | 10,000 | 5 |
| ULTRA | $9.99 | 50,000 | 15 |
| MEGA | $19.99 | 150,000 | 30 |

Launch pricing until March 31, 2027. Hard monthly limits, no overage
charges. One API request counts as one request regardless of how many
tenders it returns (max 100 per page).

## Install

```bash
pip install procurapulse   # once published on PyPI
# or use it straight from this repository: no dependencies, Python 3.9+
```

## Quick start

```python
from procurapulse import ProcuraPulse

client = ProcuraPulse(api_key="YOUR_RAPIDAPI_KEY")

# Open IT tenders in Spain, most recent first
page = client.tenders(source="PLACSP", status="open", cpv="72", limit=5)
for tender in page["data"]:
    print(tender["buyer_name"], tender["estimated_value"], tender["deadline"])

print("Quota remaining:", client.quota["remaining"])

# Full-text search with relevance ranking
hits = client.search("limpieza hospital", status="open")

# Closing soon in La Rioja (NUTS ES23)
soon = client.deadlines(days=7, region="ES23")

# Catalogues and statistics
cpv = client.catalogue_cpv(level="division")
stats = client.stats()
```

## Alerts and webhooks

```python
alert = client.create_alert(
    "La Rioja IT",
    "https://your-server.example.com/webhooks/procurapulse",
    region="ES23", cpv="72", min_value=10000, status="open",
)
secret = alert["data"]["secret"]  # shown once: store it safely
client.test_alert(alert["data"]["id"])
```

Verify every delivery before trusting it:

```python
from procurapulse import verify_webhook_signature

# In your web handler, with the raw request body bytes:
ok = verify_webhook_signature(secret, raw_body,
                              request.headers["X-ProcuraPulse-Signature"])
```

## Errors

Non-2xx responses raise `ProcuraPulseError` with `.status`, `.message` and
`.payload`. A `429` means your monthly plan quota is exhausted (hard limit,
resets on the 1st, UTC) or you exceeded the anti-abuse rate limit.

## Coverage, honestly

- **TED**: notices executed in Spain, rolling 30-day window, synced every
  45 minutes.
- **PLACSP**: official syndication feed 643 (contracting-authority profiles
  hosted on PLACSP), current and previous month, checked every 6 hours.
- Not included yet: Spanish minor contracts, regional-platform aggregation,
  in-house awards and preliminary market consultations. Every record links
  to its official notice so you can verify it.

Data reused from TED and PLACSP with source attribution. ProcuraPulse is an
independent service, not an official product of the European Union, the
Spanish Ministry of Finance or any public platform.

## License

MIT. The SDK is free; API usage is billed through your RapidAPI plan.

## Examples in this repository

- `examples/examples.mjs` — JavaScript examples (Node 18+, no dependencies).
  Run with `RAPIDAPI_KEY=your_key node examples/examples.mjs`.
- `examples/n8n-vencimientos.json` — importable n8n workflow that lists
  tenders closing soon, filtered by CPV and territory. Import it in n8n and
  set your RapidAPI key in the HTTP Request node credentials.
- `tests/test_client.py` — SDK unit tests: `python3 -m unittest discover -s tests`.
