from django import forms
from .models import Order


class OrderForm(forms.ModelForm):
    """注文フォーム"""
    images = forms.FileField(
        label='ドレスの写真（複数可）',
        required=False,
        widget=forms.FileInput(attrs={
            'accept': 'image/*',
            'class': 'form-file-input',
        }),
    )

    class Meta:
        model = Order
        fields = ['customer_name', 'customer_email', 'customer_phone', 'customer_note']
        widgets = {
            'customer_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '佐藤 花子',
            }),
            'customer_email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'example@email.com',
            }),
            'customer_phone': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '090-1234-5678',
            }),
            'customer_note': forms.Textarea(attrs={
                'class': 'form-textarea',
                'placeholder': 'お直しの詳細やご要望をご記入ください',
                'rows': 4,
            }),
        }


class ContactForm(forms.Form):
    """お問い合わせフォーム"""
    name = forms.CharField(
        label='お名前',
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'お名前',
        }),
    )
    email = forms.EmailField(
        label='メールアドレス',
        widget=forms.EmailInput(attrs={
            'class': 'form-input',
            'placeholder': 'example@email.com',
        }),
    )
    message = forms.CharField(
        label='お問い合わせ内容',
        widget=forms.Textarea(attrs={
            'class': 'form-textarea',
            'placeholder': 'お問い合わせ内容をご記入ください',
            'rows': 5,
        }),
    )
