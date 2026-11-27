from django.utils import timezone


def now():
    return timezone.now()


def is_staff(user):
    return bool(user and user.is_authenticated and user.is_staff)
