from django.core.exceptions import PermissionDenied


def restaurant_for(user):
    if user.is_superuser:
        return None
    profile = getattr(user, 'staffprofile', None)
    if not profile or not profile.restaurant_id:
        raise PermissionDenied('This staff account is not assigned to a restaurant.')
    return profile.restaurant


def scoped(queryset, user, field='restaurant'):
    restaurant = restaurant_for(user)
    return queryset if restaurant is None else queryset.filter(**{f'{field}_id': restaurant.id})
