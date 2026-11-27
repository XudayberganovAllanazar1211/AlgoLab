"""Uniform JSON error responses in Uzbek.

Every error has the shape ``{"detail": "...", "errors": {...}}`` so the
frontend can show one message and, for forms, per-field messages.
"""
import logging

from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)

# Framework messages that are always replaced by Uzbek text (DRF/SimpleJWT
# produce English, and for invalid tokens a nested structure).
FIXED_MESSAGES = {
    exceptions.NotAuthenticated: "Bu amal uchun tizimga kiring.",
    exceptions.MethodNotAllowed: "Bu so'rov usuli qo'llab-quvvatlanmaydi.",
    exceptions.ParseError: "So'rov ma'lumotlari noto'g'ri formatda.",
    exceptions.UnsupportedMediaType: "So'rov formati qo'llab-quvvatlanmaydi.",
    exceptions.NotAcceptable: "So'ralgan javob formati qo'llab-quvvatlanmaydi.",
}
# Messages used only when a view did not supply its own (Uzbek) message.
DEFAULT_MESSAGES = {
    exceptions.AuthenticationFailed: "Sessiya muddati tugagan yoki token yaroqsiz. Qaytadan kiring.",
    exceptions.PermissionDenied: "Bu amalni bajarishga ruxsatingiz yo'q.",
    exceptions.NotFound: "Topilmadi.",
}
JWT_ENGLISH_CODES = {"token_not_valid", "user_not_found", "user_inactive", "password_changed", "bad_authorization_header"}


def _message_for(exc):
    if isinstance(exc, exceptions.Throttled):
        if exc.wait:
            return f"Juda ko'p so'rov yuborildi. {int(exc.wait) + 1} soniyadan keyin urinib ko'ring."
        return "Juda ko'p so'rov yuborildi. Birozdan keyin urinib ko'ring."
    for cls, message in FIXED_MESSAGES.items():
        if isinstance(exc, cls):
            return message
    for cls, message in DEFAULT_MESSAGES.items():
        if isinstance(exc, cls):
            # Keep a plain message a view raised itself (already Uzbek); replace
            # framework defaults and SimpleJWT's English token/user errors.
            custom = exc.detail if isinstance(exc.detail, str) else None
            if custom and custom != str(cls.default_detail) and exc.get_codes() not in JWT_ENGLISH_CODES:
                return str(custom)
            return message
    return str(exc.detail) if isinstance(exc.detail, str) else "So'rovni bajarib bo'lmadi."


def exception_handler(exc, context):
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, PermissionDenied):
        exc = exceptions.PermissionDenied()

    response = drf_exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API error", exc_info=exc)
        return Response(
            {"detail": "Serverda kutilmagan xatolik yuz berdi.", "errors": {}},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    if isinstance(exc, exceptions.ValidationError):
        data = exc.detail if isinstance(exc.detail, dict) else {"non_field_errors": exc.detail}
        errors = {k: [str(m) for m in (v if isinstance(v, list) else [v])] for k, v in data.items()}
        first = next(iter(errors.values()), ["Ma'lumotlar noto'g'ri."])
        response.data = {"detail": first[0] if first else "Ma'lumotlar noto'g'ri.", "errors": errors}
        return response

    response.data = {"detail": _message_for(exc), "errors": {}}
    return response
