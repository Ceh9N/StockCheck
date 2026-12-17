"""Delivery reconciliation rules, independent of forms and the database."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reconciliation:
    accepted: int
    discrepancy: int

    @property
    def status(self) -> str:
        if self.discrepancy < 0:
            return 'shortage'
        if self.discrepancy > 0:
            return 'surplus'
        return 'match'

    @property
    def difference(self) -> int:
        return abs(self.discrepancy)


def reconcile(expected: int, received: int, damaged: int) -> Reconciliation:
    """Compare a delivery with its order.

    Damaged units physically arrived, so they reduce the accepted quantity
    but do not count towards the discrepancy.
    """
    if min(expected, received, damaged) < 0:
        raise ValueError('Quantities cannot be negative.')
    if damaged > received:
        raise ValueError('Damaged cannot exceed received.')
    return Reconciliation(
        accepted=received - damaged,
        discrepancy=received - expected,
    )
