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

Calculate shows the result without storing anything. Save validates the input
again and stores the receipt. The same SKU can be saved only once per delivery.
Saved receipts are listed newest first, can be filtered by SKU and exported
to CSV with the same filter. Text cells that a spreadsheet could run as a
formula are prefixed with an apostrophe.

There is no sign-in yet, so run it with demo data only.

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

Data is stored in SQLite. The defaults are for local development only. Elsewhere, set `DJANGO_DEBUG=0`,
`DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS` (comma-separated). Set
`POSTGRES_HOST`, `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD` to use
PostgreSQL.

## Run on Kubernetes

Requires Docker, [kind](https://kind.sigs.k8s.io/) and kubectl.

```bash
./k8s/local-up.sh
kubectl --context kind-portfolio -n stockcheck port-forward service/stockcheck 8080:80
```

Open http://localhost:8080/. The script creates a local cluster named
`portfolio` if needed, builds the image, starts PostgreSQL, runs migrations and
deploys two replicas. Secrets are generated inside the cluster. To remove the
app and its data:

```bash
kubectl --context kind-portfolio delete namespace stockcheck
```

## Test

```bash
python manage.py check
python manage.py test
```
