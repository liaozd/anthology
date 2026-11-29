from django import template

register = template.Library()


@register.filter
def mmss(value):
    """Format seconds as m:ss (e.g. 8.0 -> 0:08)."""
    try:
        total = int(float(value))
    except (TypeError, ValueError):
        return value
    return f"{total // 60}:{total % 60:02d}"
