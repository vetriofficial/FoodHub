from django.urls import path
from . import views

urlpatterns = [

    path('', views.home, name='home'),

    path('register/', views.login_view, {'mode': 'register'}, name='register'),

    path('login/', views.login_view, name='login'),

    path('logout/', views.logout_view, name='logout'),

    path('menu/', views.menu, name='menu'),

    path('cart/', views.cart, name='cart'),

    path('foods/', views.food_list, name='food_list'),

    path('add-food/', views.add_food, name='add_food'),

    path('edit-food/<int:id>/', views.edit_food, name='edit_food'),

    path('delete-food/<int:id>/', views.delete_food, name='delete_food'),

    path('add-to-cart/<int:id>/', views.add_to_cart, name='add_to_cart'),
    
    path('increase/<int:id>/', views.increase_quantity, name='increase_quantity'),

    path('decrease/<int:id>/', views.decrease_quantity, name='decrease_quantity'),

    path('remove-cart/<int:id>/', views.remove_cart, name='remove_cart'),

    path('checkout/', views.checkout, name='checkout'),

    path('order-history/', views.order_history, name='order_history'),

    path('food/<int:id>/', views.food_detail, name='food_detail'),
    
    path('checkout/', views.checkout, name='checkout'),
    
    path('dashboard/', views.admin_dashboard, name='dashboard'),
    
    path('invoice/<int:id>/',views.download_invoice,name='download_invoice'),

    path('wishlist/', views.wishlist, name='wishlist'),

    path('wishlist/add/<int:id>/', views.add_to_wishlist, name='add_to_wishlist'),

    path('wishlist/remove/<int:id>/', views.remove_wishlist, name='remove_wishlist'),

    path('food/<int:id>/', views.food_detail, name='food_detail'),
    
    path('invoice/<int:id>/',views.download_invoice,name='download_invoice'),

    path('order-management/', views.order_management, name='order_management'),
    path('staff/customers/', views.customer_management, name='customer_management'),
    path('staff/customers/<int:id>/toggle/', views.toggle_customer_status, name='toggle_customer_status'),
    path('staff/reports/orders.csv', views.export_orders_csv, name='export_orders_csv'),

    path('update-order-status/<int:id>/', views.update_order_status, name='update_order_status'),

]
