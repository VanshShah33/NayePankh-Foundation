from django import template

register = template.Library()

@register.filter(name='dict_get')
def dict_get(dictionary, key):
    if not dictionary:
        return None
    # Django passes IDs as ints, but dictionary keys are often ints too.
    # We support integer key lookup
    return dictionary.get(int(key))
