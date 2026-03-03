import uuid
from django.db import models


class Service(models.Model):
    """お直しサービスメニュー"""
    name = models.CharField('サービス名', max_length=100)
    description = models.TextField('説明', blank=True)
    price = models.PositiveIntegerField('料金（税込）')
    sort_order = models.PositiveIntegerField('表示順', default=0)
    is_active = models.BooleanField('有効', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'サービス'
        verbose_name_plural = 'サービス'
        ordering = ['sort_order']

    def __str__(self):
        return f'{self.name}（¥{self.price:,}）'


class Order(models.Model):
    """注文"""
    class Status(models.TextChoices):
        PENDING = 'pending', '決済待ち'
        PAID = 'paid', '入金確認済み'
        RECEIVED = 'received', '到着済み'
        IN_PROGRESS = 'in_progress', 'お直し中'
        SHIPPED = 'shipped', '返送済み'
        COMPLETED = 'completed', '完了'
        CANCELLED = 'cancelled', 'キャンセル'

    class PaymentMethod(models.TextChoices):
        CREDIT_CARD = 'credit_card', 'クレジットカード'
        PAYPAY = 'paypay', 'PayPay'
        BANK_TRANSFER = 'bank_transfer', '銀行振込'

    order_number = models.CharField('注文番号', max_length=20, unique=True, editable=False)
    status = models.CharField('ステータス', max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_method = models.CharField('決済方法', max_length=20, choices=PaymentMethod.choices)

    # Customer info
    customer_name = models.CharField('お名前', max_length=100)
    customer_email = models.EmailField('メールアドレス')
    customer_phone = models.CharField('電話番号', max_length=20)
    customer_note = models.TextField('備考・ご要望', blank=True)

    # Pricing
    subtotal = models.PositiveIntegerField('小計', default=0)
    shipping_fee = models.PositiveIntegerField('送料', default=0)
    total = models.PositiveIntegerField('合計金額', default=0)

    # Stripe
    stripe_session_id = models.CharField('Stripe Session ID', max_length=255, blank=True)
    stripe_payment_intent_id = models.CharField('Stripe Payment Intent ID', max_length=255, blank=True)

    created_at = models.DateTimeField('注文日時', auto_now_add=True)
    updated_at = models.DateTimeField('更新日時', auto_now=True)

    class Meta:
        verbose_name = '注文'
        verbose_name_plural = '注文'
        ordering = ['-created_at']

    def __str__(self):
        return f'注文 {self.order_number} - {self.customer_name}'

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self._generate_order_number()
        super().save(*args, **kwargs)

    def _generate_order_number(self):
        from django.utils import timezone
        now = timezone.now()
        short_uuid = uuid.uuid4().hex[:6].upper()
        return f'ORD-{now.strftime("%y%m%d")}-{short_uuid}'

    @property
    def item_count(self):
        return self.items.aggregate(total=models.Sum('quantity'))['total'] or 0


class OrderItem(models.Model):
    """注文明細"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    service = models.ForeignKey(Service, on_delete=models.PROTECT, verbose_name='サービス')
    quantity = models.PositiveIntegerField('数量', default=1)
    unit_price = models.PositiveIntegerField('単価')
    subtotal = models.PositiveIntegerField('小計')

    class Meta:
        verbose_name = '注文明細'
        verbose_name_plural = '注文明細'

    def __str__(self):
        return f'{self.service.name} x {self.quantity}'

    def save(self, *args, **kwargs):
        self.unit_price = self.service.price
        self.subtotal = self.unit_price * self.quantity
        super().save(*args, **kwargs)


class OrderImage(models.Model):
    """注文に添付された画像"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField('画像', upload_to='orders/%Y/%m/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = '添付画像'
        verbose_name_plural = '添付画像'

    def __str__(self):
        return f'画像 - 注文 {self.order.order_number}'


class FAQ(models.Model):
    """よくあるご質問"""
    question = models.CharField('質問', max_length=200)
    answer = models.TextField('回答')
    sort_order = models.PositiveIntegerField('表示順', default=0)
    is_active = models.BooleanField('有効', default=True)

    class Meta:
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQ'
        ordering = ['sort_order']

    def __str__(self):
        return self.question
