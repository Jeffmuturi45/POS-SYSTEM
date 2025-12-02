# sales/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('new/', views.new_sale, name='new_sale'),
    path('add-to-cart/', views.add_to_cart, name='add_to_cart'),
    path('remove-from-cart/<int:item_index>/',
         views.remove_from_cart, name='remove_from_cart'),
    path('update-cart/<int:item_index>/',
         views.update_cart_item, name='update_cart_item'),
    path('clear-cart/', views.clear_cart, name='clear_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('process-payment/', views.process_payment, name='process_payment'),
    path('receipt/<str:sale_number>/', views.receipt, name='receipt'),
    path('today/', views.today_sales, name='today_sales'),
    path('detail/<str:sale_number>/', views.sale_detail, name='sale_detail'),
]
