from django.db import models
from django.db.models import F, Q

from .services import Reconciliation, reconcile


class Receipt(models.Model):
    """One SKU line of a received delivery."""

    sku = models.CharField('SKU', max_length=64)
    delivery_number = models.CharField(max_length=64)
    # PositiveIntegerField also adds a "not negative" check to the database.
    expected = models.PositiveIntegerField('expected units')
    received = models.PositiveIntegerField(
        'received units',
        help_text='Everything that arrived, including damaged units.',
    )
    damaged = models.PositiveIntegerField('damaged units', default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        constraints = [
            models.CheckConstraint(
                condition=Q(damaged__lte=F('received')),
                name='receipt_damaged_lte_received',
                violation_error_message='Damaged units cannot exceed received units.',
            ),
            models.UniqueConstraint(
                fields=['delivery_number', 'sku'],
                name='receipt_unique_delivery_sku',
                violation_error_message='This SKU is already saved for this delivery.',
            ),
        ]

    def __str__(self):
        return f'{self.delivery_number} / {self.sku}'

    @property
    def reconciliation(self) -> Reconciliation:
        return reconcile(self.expected, self.received, self.damaged)
