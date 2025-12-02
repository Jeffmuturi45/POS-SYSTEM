# inventory/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('shoes/', views.shoe_list, name='shoe_list'),
    path('shoes/create/', views.shoe_create, name='shoe_create'),
    path('shoes/<int:pk>/', views.shoe_detail, name='shoe_detail'),
    path('shoes/<int:pk>/add-variant/', views.add_variant, name='add_variant'),
    path('stock/update/<int:pk>/', views.update_stock, name='update_stock'),
    path('stock/', views.stock_list, name='stock_list'),
    path('stock/low/', views.low_stock, name='low_stock'),
]
