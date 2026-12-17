import csv
import io

from django.test import TestCase
from django.urls import reverse

from .exports import HEADER, safe_text
from .test_models import create_receipt


def read_csv(response):
    body = b''.join(response.streaming_content).decode()
    return list(csv.reader(io.StringIO(body)))


class ReceiptListTests(TestCase):
    def test_lists_receipts_newest_first(self):
        create_receipt(sku='OLD')
        create_receipt(sku='NEW')
        response = self.client.get(reverse('inventory:receipt-list'))
        skus = [r.sku for r in response.context['page'].object_list]
        self.assertEqual(skus, ['NEW', 'OLD'])
        self.assertContains(
            response, '<td data-label="Accepted" class="num r">514</td>', html=True
        )
        self.assertContains(response, 'Shortage 8')

    def test_filter_by_sku_ignores_case_and_matches_part(self):
        create_receipt(sku='MILK-1L')
        create_receipt(sku='BREAD')
        response = self.client.get(reverse('inventory:receipt-list'), {'sku': ' milk '})
        skus = [r.sku for r in response.context['page'].object_list]
        self.assertEqual(skus, ['MILK-1L'])
        self.assertContains(response, 'href="/receipts/export.csv?sku=milk"')

    def test_paginates_by_fifty(self):
        for i in range(51):
            create_receipt(sku=f'SKU-{i}')
        url = reverse('inventory:receipt-list')
        self.assertEqual(len(self.client.get(url).context['page'].object_list), 50)
        page_2 = self.client.get(url, {'page': 2}).context['page']
        self.assertEqual(len(page_2.object_list), 1)

    def test_empty_list_has_no_export_link(self):
        response = self.client.get(reverse('inventory:receipt-list'))
        self.assertNotContains(response, 'Download CSV')
        self.assertContains(response, 'Nothing saved yet')

    def test_filter_without_matches_offers_to_clear_it(self):
        create_receipt(sku='BREAD')
        response = self.client.get(reverse('inventory:receipt-list'), {'sku': 'milk'})
        self.assertContains(response, 'No receipts have an SKU containing')
        self.assertNotContains(response, 'Download CSV')


class ReceiptExportTests(TestCase):
    def test_exports_reconciliation_without_counting_damage_twice(self):
        receipt = create_receipt()
        response = self.client.get(reverse('inventory:receipt-export'))
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertEqual(read_csv(response), [
            HEADER,
            [receipt.created_at.isoformat(), 'D-1', 'SKU-1', '528', '520', '6', '514', '-8'],
        ])

    def test_export_uses_the_same_filter(self):
        create_receipt(sku='MILK-1L')
        create_receipt(sku='BREAD')
        response = self.client.get(reverse('inventory:receipt-export'), {'sku': 'milk'})
        self.assertEqual([row[2] for row in read_csv(response)[1:]], ['MILK-1L'])

    def test_export_of_empty_list_has_header_only(self):
        response = self.client.get(reverse('inventory:receipt-export'))
        self.assertEqual(read_csv(response), [HEADER])

    def test_text_cannot_run_as_a_formula(self):
        create_receipt(delivery_number='=HYPERLINK("x")', sku='@SUM(A1)')
        row = read_csv(self.client.get(reverse('inventory:receipt-export')))[1]
        self.assertEqual(row[1:3], ['\'=HYPERLINK("x")', "'@SUM(A1)"])

    def test_safe_text_keeps_ordinary_values(self):
        for value in ('SKU-1', 'D 7', ''):
            with self.subTest(value=value):
                self.assertEqual(safe_text(value), value)
        for value in ('-1', '+1', '\tX', '\rX'):
            with self.subTest(value=value):
                self.assertEqual(safe_text(value), "'" + value)
