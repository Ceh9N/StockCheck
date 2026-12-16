from django import forms


class DeliveryForm(forms.Form):
    expected = forms.IntegerField(min_value=0, label='Expected units')
    received = forms.IntegerField(
        min_value=0,
        label='Received units',
        help_text='Everything that arrived, including damaged units.',
    )
    damaged = forms.IntegerField(min_value=0, initial=0, label='Damaged units')

    def clean(self):
        cleaned_data = super().clean()
        received = cleaned_data.get('received')
        damaged = cleaned_data.get('damaged')
        if received is not None and damaged is not None and damaged > received:
            self.add_error('damaged', 'Damaged units cannot exceed received units.')
        return cleaned_data
