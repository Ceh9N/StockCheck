from django.test import SimpleTestCase
from django.urls import reverse

from .forms import DeliveryForm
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

    def test_invalid_quantities_are_rejected(self):
        for quantities in [(-1, 0, 0), (0, -1, 0), (5, 5, -1), (5, 5, 6)]:
            with self.subTest(quantities=quantities), self.assertRaises(ValueError):
                reconcile(*quantities)


class DeliveryFormTests(SimpleTestCase):
    def test_negative_quantities_are_rejected(self):
        for field in ('expected', 'received', 'damaged'):
            data = {'expected': 5, 'received': 5, 'damaged': 0, field: -1}
            with self.subTest(field=field):
                self.assertIn(field, DeliveryForm(data).errors)

    def test_damaged_may_equal_but_not_exceed_received(self):
        self.assertTrue(
            DeliveryForm({'expected': 5, 'received': 5, 'damaged': 5}).is_valid()
        )
        form = DeliveryForm({'expected': 5, 'received': 5, 'damaged': 6})
        self.assertIn('damaged', form.errors)


class ReconcileViewTests(SimpleTestCase):
    def setUp(self):
        self.url = reverse('inventory:reconcile')

    def test_page_opens_without_result_or_errors(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['result'])
        self.assertFalse(response.context['form'].errors)

    def test_calculate_shows_result(self):
        response = self.client.post(
            self.url, {'expected': 528, 'received': 520, 'damaged': 6}
        )
        self.assertContains(response, '<dd>514</dd>', html=True)
        self.assertContains(response, '<dd>-8</dd>', html=True)

    def test_invalid_input_shows_error_without_result(self):
        for data in ({}, {'expected': 5, 'received': 5, 'damaged': 6}):
            with self.subTest(data=data):
                response = self.client.post(self.url, data)
                self.assertTrue(response.context['form'].errors)
                self.assertIsNone(response.context['result'])
