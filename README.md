# StockCheck

StockCheck checks a warehouse delivery against its order. It keeps two
problems apart that are easy to mix up:

- **Shortage or surplus.** Units that never arrived, or arrived on top of
  the order.
- **Damage.** Units that arrived but cannot be accepted.

Counting damaged units as missing would overstate the supplier's shortage.
StockCheck counts each problem once, saves the result and exports it for
purchasing or a supplier claim.

![Calculator with the result of a delivery check](docs/screenshots/calculator.png)

## How it works

| Expected | Received | Damaged | Accepted | Physical discrepancy |
| ---: | ---: | ---: | ---: | ---: |
| 528 | 520 | 6 | 514 | −8 |

- **Accepted** = received − damaged
- **Physical discrepancy** = received − expected

Damaged units are part of the received quantity. They lower accepted units
but do not count towards the discrepancy, so they are never subtracted
twice.

## Features

- **Calculate or save.** Calculate shows the result and stores nothing.
  Save validates the input again, stores the receipt and redirects, so a
  page refresh cannot save it twice.
- **Validation in two places.** Quantities cannot be negative and damaged
  units cannot exceed received units. The form and the database both
  enforce this.
- **One line per SKU and delivery.** A delivery can hold many SKUs, but the
  same SKU is saved once per delivery, even when two requests arrive
  together.
- **Receipt list.** Newest first, 50 per page, with a status for each line:
  shortage, surplus or match.
- **SKU filter and CSV export.** The export uses the same filter. Text that
  a spreadsheet could run as a formula is neutralised.
- **Works on phones.** The table turns into cards on narrow screens.
  Colours pass WCAG AA and the app works with a keyboard.

| Receipt list | On a phone |
| --- | --- |
| ![Receipt list with status badges](docs/screenshots/receipts.png) | ![Receipt list as cards on a phone](docs/screenshots/receipts-mobile.png) |

![Saved receipt with its reconciliation](docs/screenshots/receipt.png)

## Tech stack

- Python 3.12, Django 6.1
- PostgreSQL in Kubernetes, SQLite for local development
- Gunicorn in a non-root Docker image
- Kubernetes manifests for a local [kind](https://kind.sigs.k8s.io/)
  cluster: two web replicas, PostgreSQL with a volume, and a migration job
  that runs before each rollout
- No JavaScript, no external fonts or assets

## Run locally

Requires Python 3.12 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py load_demo
python manage.py runserver
```

Open http://127.0.0.1:8000/.

`load_demo` adds 12 synthetic receipts whose delivery numbers start with
`DEMO-`. It is safe to run again: missing rows are created, edited demo rows
are reset, and other receipts are never touched.

## Run on Kubernetes

Requires Docker, kind and kubectl.

```bash
./k8s/local-up.sh
kubectl --context kind-portfolio -n stockcheck exec deploy/stockcheck -- python manage.py load_demo
kubectl --context kind-portfolio -n stockcheck port-forward service/stockcheck 8080:80
```

Open http://localhost:8080/. The script creates a local cluster named
`portfolio` if needed, builds the image, starts PostgreSQL, runs migrations
and deploys the app. Secrets are generated inside the cluster and never
stored in the repository.

To remove the app and its data:

```bash
kubectl --context kind-portfolio delete namespace stockcheck
```

## Configuration

Local development needs no configuration. Elsewhere, set:

| Variable | Purpose |
| --- | --- |
| `DJANGO_DEBUG` | `0` outside local development |
| `DJANGO_SECRET_KEY` | Required when `DJANGO_DEBUG=0` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Use PostgreSQL instead of SQLite |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | PostgreSQL credentials |

## Tests

```bash
python manage.py check
python manage.py test
```

The tests cover the reconciliation rules, form and database constraints,
the Calculate and Save flow, duplicate protection, the list, the filter, the
CSV export and the demo data. They pass on SQLite and PostgreSQL.

## Project layout

```text
config/              Django settings and URLs
inventory/
  services.py        Reconciliation rules, no Django dependencies
  models.py          Receipt with database constraints
  forms.py           Validation for Calculate and Save
  views.py           Calculator, list, detail, CSV export, health check
  exports.py         CSV rows with formula protection
  demo.py            Synthetic demo receipts
  templates/         Screens, logo and shared layout
templates/           404 and 500 pages
k8s/                 Kubernetes manifests and local-up.sh
docs/screenshots/    Images used in this README
```

## Limitations

- **No sign-in.** Anyone who can open the app can see and save receipts.
  Use synthetic data only.
- **Times are shown in UTC.**
- **One SKU per save.** A delivery with several SKUs is entered line by
  line.
- **Saved receipts cannot be edited or deleted** from the interface.
