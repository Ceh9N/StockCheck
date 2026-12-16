from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from .forms import ReceiptForm
from .models import Receipt
from .services import reconcile


@require_http_methods(['GET', 'HEAD', 'POST'])
def reconcile_delivery(request):
    result = None
    if request.method == 'POST':
        saving = request.POST.get('action') == 'save'
        form = ReceiptForm(request.POST, calculate_only=not saving)
        if form.is_valid():
            if saving:
                try:
                    with transaction.atomic():
                        receipt = form.save()
                except IntegrityError:
                    # Another request saved the same line after validation.
                    form.add_error(None, 'This SKU is already saved for this delivery.')
                else:
                    return redirect('inventory:receipt-detail', pk=receipt.pk)
            else:
                data = form.cleaned_data
                result = reconcile(data['expected'], data['received'], data['damaged'])
    else:
        form = ReceiptForm()
    return render(
        request, 'inventory/reconcile.html', {'form': form, 'result': result}
    )


@require_safe
def receipt_detail(request, pk):
    receipt = get_object_or_404(Receipt, pk=pk)
    return render(request, 'inventory/receipt_detail.html', {'receipt': receipt})


@require_safe
def healthz(request):
    return HttpResponse('ok', content_type='text/plain')
