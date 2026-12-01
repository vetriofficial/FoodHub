from django.contrib import admin
from .models import Food, Cart, Order, OrderItem

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'total_amount', 'status', 'order_date')
    list_filter = ('status',)
    search_fields = ('user__username',)

admin.site.register(Food)
admin.site.register(Cart)
admin.site.register(OrderItem)