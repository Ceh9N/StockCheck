from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Receipt
from .services import Reconciliation


def create_receipt(**overrides):
    values = {
        'delivery_number': 'D-1',
        'sku': 'SKU-1',
        'expected': 528,
        'received': 520,
        'damaged': 6,
    }
    return Receipt.objects.create(**(values | overrides))


class ReceiptTests(TestCase):
    def assert_rejected(self, **overrides):
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_receipt(**overrides)

    def test_saved_receipt_reconciles(self):
        receipt = Receipt.objects.get(pk=create_receipt().pk)
        self.assertEqual(receipt.reconciliation, Reconciliation(514, -8))
        self.assertIsNotNone(receipt.created_at)

    def test_database_rejects_invalid_quantities(self):
        for overrides in (
            {'expected': -1},
            {'received': -1, 'damaged': -1},
            {'damaged': -1},
            {'damaged': 521},
        ):
            with self.subTest(overrides=overrides):
                self.assert_rejected(**overrides)

    def test_database_rejects_duplicate_line(self):
        create_receipt()
        self.assert_rejected()

    def test_delivery_may_contain_several_skus(self):
        create_receipt()
        create_receipt(sku='SKU-2')
        create_receipt(delivery_number='D-2')
        self.assertEqual(Receipt.objects.count(), 3)
