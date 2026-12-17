from django import forms

from .models import Receipt


class ReceiptForm(forms.ModelForm):
    """Validate a receipt line.

    With ``calculate_only`` the identifiers are optional and the database is
    not consulted, because nothing is going to be saved.
    """

    class Meta:
        model = Receipt
        fields = ['delivery_number', 'sku', 'expected', 'received', 'damaged']
        identifier = {'autocomplete': 'off', 'spellcheck': 'false', 'autocapitalize': 'characters'}
        widgets = {
            'delivery_number': forms.TextInput(attrs=identifier),
            'sku': forms.TextInput(attrs=identifier),
        }

    def __init__(self, *args, calculate_only=False, **kwargs):
        kwargs.setdefault('label_suffix', '')
        super().__init__(*args, **kwargs)
        self.calculate_only = calculate_only
        if calculate_only:
            self.fields['delivery_number'].required = False
            self.fields['sku'].required = False

    def clean(self):
        cleaned_data = super().clean()
        received = cleaned_data.get('received')
        damaged = cleaned_data.get('damaged')
        if received is not None and damaged is not None and damaged > received:
            self.add_error('damaged', 'Damaged units cannot exceed received units.')
        return cleaned_data

    def validate_constraints(self):
        if not self.calculate_only:
            super().validate_constraints()
