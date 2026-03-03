import json
import stripe
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.core.mail import send_mail
from django.template.loader import render_to_string
from .models import Service, Order, OrderItem, OrderImage, FAQ
from .forms import OrderForm, ContactForm

stripe.api_key = settings.STRIPE_SECRET_KEY


def index(request):
    services = Service.objects.filter(is_active=True)[:6]
    return render(request, 'core/index.html', {'services': services})


def services(request):
    services = Service.objects.filter(is_active=True)
    return render(request, 'core/services.html', {'services': services})


def pricing(request):
    services = Service.objects.filter(is_active=True)
    return render(request, 'core/pricing.html', {
        'services': services,
        'shipping_fee': settings.SHIPPING_FEE,
        'free_shipping_threshold': settings.FREE_SHIPPING_THRESHOLD,
    })


def guide(request):
    return render(request, 'core/guide.html')


def faq(request):
    faqs = FAQ.objects.filter(is_active=True)
    return render(request, 'core/faq.html', {'faqs': faqs})


def order_form(request):
    services = Service.objects.filter(is_active=True)
    form = OrderForm()
    return render(request, 'core/order.html', {
        'form': form,
        'services': services,
        'shipping_fee': settings.SHIPPING_FEE,
        'free_shipping_threshold': settings.FREE_SHIPPING_THRESHOLD,
    })


@require_POST
def order_confirm(request):
    form = OrderForm(request.POST, request.FILES)
    if not form.is_valid():
        services = Service.objects.filter(is_active=True)
        return render(request, 'core/order.html', {
            'form': form,
            'services': services,
            'shipping_fee': settings.SHIPPING_FEE,
            'free_shipping_threshold': settings.FREE_SHIPPING_THRESHOLD,
        })

    # Parse cart items from POST
    cart_items = []
    total_quantity = 0
    subtotal = 0

    service_ids = request.POST.getlist('service_ids')
    quantities = request.POST.getlist('quantities')

    for sid, qty in zip(service_ids, quantities):
        qty = int(qty)
        if qty <= 0:
            continue
        service = Service.objects.get(id=sid)
        item_subtotal = service.price * qty
        cart_items.append({
            'service': service,
            'quantity': qty,
            'subtotal': item_subtotal,
        })
        total_quantity += qty
        subtotal += item_subtotal

    if not cart_items:
        services = Service.objects.filter(is_active=True)
        form.add_error(None, 'お直しメニューを1つ以上選択してください。')
        return render(request, 'core/order.html', {
            'form': form,
            'services': services,
            'shipping_fee': settings.SHIPPING_FEE,
            'free_shipping_threshold': settings.FREE_SHIPPING_THRESHOLD,
        })

    shipping_fee = 0 if total_quantity >= settings.FREE_SHIPPING_THRESHOLD else settings.SHIPPING_FEE
    total = subtotal + shipping_fee

    # Store in session
    request.session['order_data'] = {
        'customer_name': form.cleaned_data['customer_name'],
        'customer_email': form.cleaned_data['customer_email'],
        'customer_phone': form.cleaned_data['customer_phone'],
        'customer_note': form.cleaned_data['customer_note'],
        'cart_items': [{'service_id': item['service'].id, 'quantity': item['quantity']} for item in cart_items],
        'subtotal': subtotal,
        'shipping_fee': shipping_fee,
        'total': total,
    }

    # Handle file uploads - store temporarily
    uploaded_files = request.FILES.getlist('images')
    file_names = []
    for f in uploaded_files:
        import os
        from django.core.files.storage import default_storage
        path = default_storage.save(f'tmp/{f.name}', f)
        file_names.append(path)
    request.session['uploaded_files'] = file_names

    return render(request, 'core/order_confirm.html', {
        'form_data': form.cleaned_data,
        'cart_items': cart_items,
        'subtotal': subtotal,
        'shipping_fee': shipping_fee,
        'total': total,
        'total_quantity': total_quantity,
        'stripe_public_key': settings.STRIPE_PUBLIC_KEY,
        'bank_info': settings.BANK_TRANSFER_INFO,
    })


@require_POST
def order_create(request):
    order_data = request.session.get('order_data')
    if not order_data:
        return redirect('order_form')

    payment_method = request.POST.get('payment_method', 'credit_card')

    # Create order
    order = Order.objects.create(
        customer_name=order_data['customer_name'],
        customer_email=order_data['customer_email'],
        customer_phone=order_data['customer_phone'],
        customer_note=order_data['customer_note'],
        payment_method=payment_method,
        subtotal=order_data['subtotal'],
        shipping_fee=order_data['shipping_fee'],
        total=order_data['total'],
    )

    # Create order items
    for item in order_data['cart_items']:
        service = Service.objects.get(id=item['service_id'])
        OrderItem.objects.create(
            order=order,
            service=service,
            quantity=item['quantity'],
            unit_price=service.price,
            subtotal=service.price * item['quantity'],
        )

    # Move uploaded files
    uploaded_files = request.session.get('uploaded_files', [])
    from django.core.files.storage import default_storage
    for file_path in uploaded_files:
        if default_storage.exists(file_path):
            with default_storage.open(file_path) as f:
                new_path = file_path.replace('tmp/', f'orders/{order.order_number}/')
                saved_path = default_storage.save(new_path, f)
                OrderImage.objects.create(order=order, image=saved_path)
            default_storage.delete(file_path)

    # Clear session data
    request.session.pop('order_data', None)
    request.session.pop('uploaded_files', None)

    # Handle payment
    if payment_method == 'bank_transfer':
        order.status = Order.Status.PENDING
        order.save()
        _send_order_email(order, is_bank_transfer=True)
        return redirect('order_complete_bank', order_number=order.order_number)

    # Stripe payment (credit card or PayPay)
    try:
        line_items = []
        for item in order.items.all():
            line_items.append({
                'price_data': {
                    'currency': 'jpy',
                    'product_data': {
                        'name': item.service.name,
                    },
                    'unit_amount': item.unit_price,
                },
                'quantity': item.quantity,
            })

        if order.shipping_fee > 0:
            line_items.append({
                'price_data': {
                    'currency': 'jpy',
                    'product_data': {
                        'name': '送料',
                    },
                    'unit_amount': order.shipping_fee,
                },
                'quantity': 1,
            })

        payment_method_types = ['card']
        if payment_method == 'paypay':
            payment_method_types = ['card']  # PayPay not yet available in Stripe Japan test mode

        checkout_session = stripe.checkout.Session.create(
            payment_method_types=payment_method_types,
            line_items=line_items,
            mode='payment',
            success_url=request.build_absolute_uri(f'/order/complete/{order.order_number}/'),
            cancel_url=request.build_absolute_uri('/order/'),
            customer_email=order.customer_email,
            metadata={
                'order_number': order.order_number,
            },
        )

        order.stripe_session_id = checkout_session.id
        order.save()

        return redirect(checkout_session.url)

    except stripe.error.StripeError as e:
        order.status = Order.Status.PENDING
        order.save()
        _send_order_email(order, is_bank_transfer=True)
        return redirect('order_complete_bank', order_number=order.order_number)


def order_complete(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)

    # Update status if coming from Stripe success
    if order.stripe_session_id and order.status == Order.Status.PENDING:
        try:
            session = stripe.checkout.Session.retrieve(order.stripe_session_id)
            if session.payment_status == 'paid':
                order.status = Order.Status.PAID
                if session.payment_intent:
                    order.stripe_payment_intent_id = session.payment_intent
                order.save()
                _send_order_email(order)
        except stripe.error.StripeError:
            pass

    return render(request, 'core/order_complete.html', {'order': order})


def order_complete_bank(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    return render(request, 'core/order_complete_bank.html', {
        'order': order,
        'bank_info': settings.BANK_TRANSFER_INFO,
    })


@csrf_exempt
@require_POST
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        order_number = session.get('metadata', {}).get('order_number')
        if order_number:
            try:
                order = Order.objects.get(order_number=order_number)
                order.status = Order.Status.PAID
                if session.get('payment_intent'):
                    order.stripe_payment_intent_id = session['payment_intent']
                order.save()
                _send_order_email(order)
            except Order.DoesNotExist:
                pass

    return HttpResponse(status=200)


def tokushoho(request):
    return render(request, 'core/tokushoho.html')


def privacy(request):
    return render(request, 'core/privacy.html')


def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            send_mail(
                subject=f'【お問い合わせ】{form.cleaned_data["name"]}様より',
                message=f'お名前: {form.cleaned_data["name"]}\n'
                        f'メール: {form.cleaned_data["email"]}\n\n'
                        f'{form.cleaned_data["message"]}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.DEFAULT_FROM_EMAIL],
            )
            return render(request, 'core/contact_done.html')
    else:
        form = ContactForm()
    return render(request, 'core/contact.html', {'form': form})


def _send_order_email(order, is_bank_transfer=False):
    """注文確認メールを送信"""
    context = {
        'order': order,
        'items': order.items.all(),
        'bank_info': settings.BANK_TRANSFER_INFO if is_bank_transfer else None,
    }

    subject = f'【ご注文確認】注文番号: {order.order_number}'
    message_lines = [
        f'{order.customer_name} 様',
        '',
        'この度はご注文いただきありがとうございます。',
        f'注文番号: {order.order_number}',
        '',
        '【ご注文内容】',
    ]

    for item in order.items.all():
        message_lines.append(f'  {item.service.name} x {item.quantity}  ¥{item.subtotal:,}')

    message_lines.extend([
        f'  小計: ¥{order.subtotal:,}',
        f'  送料: ¥{order.shipping_fee:,}',
        f'  合計: ¥{order.total:,}',
        '',
    ])

    if is_bank_transfer:
        bi = settings.BANK_TRANSFER_INFO
        message_lines.extend([
            '【お振込先】',
            f'  {bi["bank_name"]} {bi["branch_name"]}',
            f'  {bi["account_type"]} {bi["account_number"]}',
            f'  口座名義: {bi["account_holder"]}',
            '',
            'お振込確認後、作業に着手いたします。',
        ])

    message_lines.extend([
        '',
        '【ドレスの発送先】',
        '※別途メールにてご案内いたします。',
        '',
        'ご不明点がございましたらお気軽にお問い合わせください。',
    ])

    send_mail(
        subject=subject,
        message='\n'.join(message_lines),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[order.customer_email],
    )
