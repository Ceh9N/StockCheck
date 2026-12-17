from django.urls import path

from . import views

app_name = 'inventory'

urlpatterns = [
    path('', views.reconcile_delivery, name='reconcile'),
    path('receipts/', views.receipt_list, name='receipt-list'),
    path('receipts/export.csv', views.receipt_export, name='receipt-export'),
    path('receipts/<int:pk>/', views.receipt_detail, name='receipt-detail'),
    path('healthz', views.healthz, name='healthz'),
]
