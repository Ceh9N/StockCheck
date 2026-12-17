from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .forms import ReceiptForm
from .models import Receipt
from .services import Reconciliation, reconcile


class ReconcileTests(SimpleTestCase):
    def test_damage_is_not_counted_as_shortage(self):
        self.assertEqual(
            reconcile(expected=528, received=520, damaged=6),
            Reconciliation(accepted=514, discrepancy=-8),
        )

    def test_surplus_is_positive(self):
        self.assertEqual(
            reconcile(expected=10, received=12, damaged=0),
            Reconciliation(accepted=12, discrepancy=2),
        )

    def test_status_and_difference(self):
        cases = [((528, 520, 6), 'shortage', 8), ((10, 12, 0), 'surplus', 2), ((5, 5, 5), 'match', 0)]
        for quantities, status, difference in cases:
            with self.subTest(quantities=quantities):
                result = reconcile(*quantities)
                self.assertEqual((result.status, result.difference), (status, difference))

    def test_invalid_quantities_are_rejected(self):
        for quantities in [(-1, 0, 0), (0, -1, 0), (5, 5, -1), (5, 5, 6)]:
            with self.subTest(quantities=quantities), self.assertRaises(ValueError):
                reconcile(*quantities)


class ReconcileViewTests(TestCase):
    data = {
        'delivery_number': 'D-1',
        'sku': 'SKU-1',
        'expected': 528,
        'received': 520,
        'damaged': 6,
    }

    def submit(self, action, **overrides):
        return self.client.post(
            reverse('inventory:reconcile'),
            self.data | overrides | {'action': action},
        )

    def assert_not_saved(self, response, field, count=0):
        self.assertEqual(response.status_code, 200)
        self.assertIn(field, response.context['form'].errors)
        self.assertIsNone(response.context['result'])
        self.assertEqual(Receipt.objects.count(), count)

    def test_page_opens_without_result_or_errors(self):
        response = self.client.get(reverse('inventory:reconcile'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['result'])
        self.assertFalse(response.context['form'].errors)

    def test_calculate_shows_result_without_saving(self):
        response = self.submit('calculate')
        self.assertContains(response, '<dd>514</dd>', html=True)
        self.assertContains(response, '<dd>−8</dd>', html=True)
        self.assertEqual(Receipt.objects.count(), 0)

    def test_calculate_does_not_need_identifiers(self):
        response = self.submit('calculate', delivery_number='', sku='')
        self.assertContains(response, '<dd>514</dd>', html=True)

    def test_calculate_works_for_a_saved_line(self):
        self.submit('save')
        response = self.submit('calculate')
        self.assertContains(response, '<dd>514</dd>', html=True)
        self.assertEqual(Receipt.objects.count(), 1)

    def test_unknown_action_does_not_save(self):
        self.submit('other')
        self.assertEqual(Receipt.objects.count(), 0)

    def test_save_redirects_and_refresh_does_not_duplicate(self):
        response = self.submit('save')
        receipt = Receipt.objects.get()
        url = reverse('inventory:receipt-detail', args=[receipt.pk])
        self.assertRedirects(response, url, fetch_redirect_response=False)
        self.assertContains(self.client.get(url), 'Receipt saved.')
        for _ in range(2):
            page = self.client.get(url)
            self.assertContains(page, '<dd>514</dd>', html=True)
            self.assertContains(page, '<dd>−8</dd>', html=True)
        self.assertNotContains(page, 'Receipt saved.')
        self.assertEqual(Receipt.objects.count(), 1)

    def test_invalid_quantities_are_rejected(self):
        for action in ('calculate', 'save'):
            for field, value in [
                ('expected', -1),
                ('received', -1),
                ('damaged', -1),
                ('damaged', 521),
                ('expected', ''),
                ('expected', 10**20),
            ]:
                with self.subTest(action=action, field=field, value=value):
                    self.assert_not_saved(
                        self.submit(action, **{field: value}), field
                    )

    def test_save_requires_identifiers(self):
        for field in ('delivery_number', 'sku'):
            with self.subTest(field=field):
                self.assert_not_saved(self.submit('save', **{field: ' '}), field)

    def test_saving_the_same_line_twice_is_rejected(self):
        self.submit('save')
        self.assert_not_saved(self.submit('save'), '__all__', count=1)

    def test_line_saved_by_a_concurrent_request_is_rejected(self):
        self.submit('save')
        # Skip form validation to reach the database constraint.
        with patch.object(ReceiptForm, 'validate_constraints'):
            response = self.submit('save')
        self.assert_not_saved(response, '__all__', count=1)


class HealthTests(SimpleTestCase):
    def test_healthz_responds(self):
        response = self.client.get(reverse('inventory:healthz'))
        self.assertEqual(response.status_code, 200)


class ErrorPageTests(TestCase):
    def test_missing_receipt_uses_styled_404(self):
        response = self.client.get(reverse('inventory:receipt-detail', args=[999]))
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'This page does not exist', status_code=404)
