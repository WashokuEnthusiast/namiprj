from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('services/', views.services, name='services'),
    path('pricing/', views.pricing, name='pricing'),
    path('guide/', views.guide, name='guide'),
    path('faq/', views.faq, name='faq'),
    path('order/', views.order_form, name='order_form'),
    path('order/confirm/', views.order_confirm, name='order_confirm'),
    path('order/create/', views.order_create, name='order_create'),
    path('order/complete/<str:order_number>/', views.order_complete, name='order_complete'),
    path('order/complete/bank/<str:order_number>/', views.order_complete_bank, name='order_complete_bank'),
    path('contact/', views.contact, name='contact'),
    path('legal/tokushoho/', views.tokushoho, name='tokushoho'),
    path('legal/privacy/', views.privacy, name='privacy'),
    path('webhook/stripe/', views.stripe_webhook, name='stripe_webhook'),
]
