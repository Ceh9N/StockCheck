"""CSV export of receipts."""

import csv
from collections.abc import Iterable, Iterator

from .models import Receipt

HEADER = [
    'created_at',
    'delivery_number',
    'sku',
    'expected',
    'received',
    'damaged',
    'accepted',
    'discrepancy',
]

# Spreadsheets treat cells starting with these characters as formulas.
FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def safe_text(value: str) -> str:
    """Keep user-entered text from running as a spreadsheet formula."""
    return "'" + value if value.startswith(FORMULA_PREFIXES) else value


class _Echo:
    def write(self, value):
        return value


def receipt_rows(receipts: Iterable[Receipt]) -> Iterator[str]:
    writer = csv.writer(_Echo())
    yield writer.writerow(HEADER)
    for receipt in receipts:
        result = receipt.reconciliation
        yield writer.writerow([
            receipt.created_at.isoformat(),
            safe_text(receipt.delivery_number),
            safe_text(receipt.sku),
            receipt.expected,
            receipt.received,
            receipt.damaged,
            result.accepted,
            result.discrepancy,
        ])
