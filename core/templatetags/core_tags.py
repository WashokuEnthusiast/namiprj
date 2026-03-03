from django import template

register = template.Library()


@register.filter
def currency(value):
    """数値を日本円フォーマットにする"""
    try:
        return f'¥{int(value):,}'
    except (ValueError, TypeError):
        return value


@register.filter
def multiply(value, arg):
    """掛け算"""
    try:
        return int(value) * int(arg)
    except (ValueError, TypeError):
        return 0
