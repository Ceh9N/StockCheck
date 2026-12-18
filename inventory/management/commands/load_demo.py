from django.core.management.base import BaseCommand

from inventory.demo import RECEIPTS, load_demo_receipts


class Command(BaseCommand):
    help = 'Load synthetic demo receipts. Safe to run more than once.'

    def handle(self, *args, **options):
        created, updated = load_demo_receipts()
        unchanged = len(RECEIPTS) - created - updated
        self.stdout.write(self.style.SUCCESS(
            f'Demo receipts: {created} created, {updated} reset, {unchanged} unchanged.'
        ))
