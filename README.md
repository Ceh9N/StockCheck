# StockCheck

A small Django app for reconciling warehouse deliveries. It separates units
that never arrived from units that arrived damaged.

## Example

| Expected | Received | Damaged | Accepted | Physical discrepancy |
| ---: | ---: | ---: | ---: | ---: |
| 528 | 520 | 6 | 514 | -8 |

- Accepted = received - damaged
- Physical discrepancy = received - expected

Damaged units are part of the received quantity, so they are not subtracted
from the discrepancy a second time.

## Status

The calculator works and validates input. Results are not saved yet. Next:
saved receipts, a receipt list and CSV export.

## Run locally

Requires Python 3.12 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/.

The defaults are for local development only. Elsewhere, set `DJANGO_DEBUG=0`,
`DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS` (comma-separated).

## Test

```bash
python manage.py check
python manage.py test
```
