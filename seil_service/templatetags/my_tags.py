from django import template

register = template.Library()


@register.filter
def div(value, arg):
    """Делит value на arg. Возвращает 0, если arg == 0 или None."""
    try:
        return float(value) / float(arg)
    except (ValueError, ZeroDivisionError, TypeError):
        return 0
