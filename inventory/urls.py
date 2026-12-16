from django.urls import path

from . import views

app_name = 'inventory'

urlpatterns = [
    path('', views.reconcile_delivery, name='reconcile'),
    path('receipts/<int:pk>/', views.receipt_detail, name='receipt-detail'),
    path('healthz', views.healthz, name='healthz'),
]
