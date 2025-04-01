from django import template
from django.contrib.messages import get_messages as django_get_messages

register = template.Library()

@register.simple_tag(takes_context=True)
def get_messages(context):
    request = context['request']
    return django_get_messages(request)
