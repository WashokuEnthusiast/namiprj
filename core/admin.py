from django.contrib import admin
from .models import Service, Order, OrderItem, OrderImage, FAQ


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'sort_order', 'is_active']
    list_editable = ['price', 'sort_order', 'is_active']
    list_filter = ['is_active']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['unit_price', 'subtotal']


class OrderImageInline(admin.TabularInline):
    model = OrderImage
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'customer_name', 'status', 'payment_method', 'total', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['order_number', 'customer_name', 'customer_email']
    readonly_fields = ['order_number', 'stripe_session_id', 'stripe_payment_intent_id', 'created_at', 'updated_at']
    inlines = [OrderItemInline, OrderImageInline]
    list_editable = ['status']

    fieldsets = (
        ('注文情報', {
            'fields': ('order_number', 'status', 'payment_method')
        }),
        ('お客様情報', {
            'fields': ('customer_name', 'customer_email', 'customer_phone', 'customer_note')
        }),
        ('金額', {
            'fields': ('subtotal', 'shipping_fee', 'total')
        }),
        ('決済情報', {
            'fields': ('stripe_session_id', 'stripe_payment_intent_id'),
            'classes': ('collapse',),
        }),
        ('日時', {
            'fields': ('created_at', 'updated_at'),
        }),
    )


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ['question', 'sort_order', 'is_active']
    list_editable = ['sort_order', 'is_active']
