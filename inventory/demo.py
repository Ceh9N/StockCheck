"""Synthetic receipts for demos. Every delivery number starts with DEMO-."""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Receipt

PREFIX = 'DEMO-'

# (delivery, SKU, expected, received, damaged, hours ago)
RECEIPTS = [
    ('DEMO-0412', 'MILK-1L', 528, 520, 6, 70),
    ('DEMO-0412', 'BREAD-WHT', 120, 120, 0, 70),
    ('DEMO-0412', 'EGGS-10', 300, 312, 4, 69),
    ('DEMO-0413', 'APPLE-JNG', 240, 236, 0, 46),
    ('DEMO-0413', 'YOG-GREEK', 96, 96, 3, 46),
    ('DEMO-0413', 'BANANA-KG', 180, 180, 0, 45),
    ('DEMO-0414', 'COFFEE-1KG', 60, 48, 0, 22),
    ('DEMO-0414', 'OAT-MILK', 144, 150, 2, 22),
    ('DEMO-0414', 'PASTA-500', 200, 194, 10, 21),
    ('DEMO-0415', 'WATER-6PK', 80, 80, 1, 3),
    ('DEMO-0415', 'TOMATO-KG', 90, 72, 5, 2),
    ('DEMO-0415', 'CHEESE-GOU', 48, 48, 0, 1),
]


@transaction.atomic
def load_demo_receipts(now=None) -> tuple[int, int]:
    """Create missing demo receipts and reset changed ones.

    Returns (created, updated). Receipts outside the DEMO- prefix are
    never touched.
    """
    now = now or timezone.now()
    created = updated = 0
    for delivery, sku, expected, received, damaged, hours_ago in RECEIPTS:
        values = {'expected': expected, 'received': received, 'damaged': damaged}
        receipt, was_created = Receipt.objects.get_or_create(
            delivery_number=delivery, sku=sku, defaults=values
        )
        if was_created:
            created += 1
            # created_at uses auto_now_add, so spread the timeline afterwards.
            Receipt.objects.filter(pk=receipt.pk).update(
                created_at=now - timedelta(hours=hours_ago)
            )
        elif any(getattr(receipt, k) != v for k, v in values.items()):
            Receipt.objects.filter(pk=receipt.pk).update(**values)
            updated += 1
    return created, updated
