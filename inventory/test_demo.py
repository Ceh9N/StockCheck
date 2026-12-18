from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from .demo import PREFIX, RECEIPTS
from .models import Receipt
from .services import Reconciliation
from .test_models import create_receipt


def load():
    out = StringIO()
    call_command('load_demo', stdout=out)
    return out.getvalue()


class LoadDemoTests(TestCase):
    def test_loads_synthetic_receipts_once(self):
        self.assertIn(f'{len(RECEIPTS)} created', load())
        self.assertIn(f'{len(RECEIPTS)} unchanged', load())
        self.assertEqual(Receipt.objects.count(), len(RECEIPTS))
        self.assertFalse(Receipt.objects.exclude(delivery_number__startswith=PREFIX).exists())

    def test_contains_the_reference_example(self):
        load()
        receipt = Receipt.objects.get(delivery_number='DEMO-0412', sku='MILK-1L')
        self.assertEqual(receipt.reconciliation, Reconciliation(514, -8))

    def test_covers_every_status(self):
        load()
        statuses = {r.reconciliation.status for r in Receipt.objects.all()}
        self.assertEqual(statuses, {'shortage', 'surplus', 'match'})

    def test_receipts_are_spread_over_time(self):
        load()
        times = list(Receipt.objects.values_list('created_at', flat=True))
        self.assertEqual(len(set(times)), len({row[-1] for row in RECEIPTS}))

    def test_resets_edited_demo_rows_and_keeps_other_data(self):
        load()
        Receipt.objects.filter(sku='MILK-1L').update(received=1, damaged=0)
        own = create_receipt(delivery_number='D-REAL', sku='MILK-1L')
        self.assertIn('1 reset', load())
        self.assertEqual(Receipt.objects.get(delivery_number='DEMO-0412', sku='MILK-1L').received, 520)
        self.assertTrue(Receipt.objects.filter(pk=own.pk).exists())
