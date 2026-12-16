from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from .forms import DeliveryForm
from .services import reconcile


@require_http_methods(['GET', 'HEAD', 'POST'])
def reconcile_delivery(request):
    form = DeliveryForm(request.POST if request.method == 'POST' else None)
    result = reconcile(**form.cleaned_data) if form.is_valid() else None
    return render(
        request, 'inventory/reconcile.html', {'form': form, 'result': result}
    )
