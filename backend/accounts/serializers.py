from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import UserProfile, rank_for, username_validator

User = get_user_model()


def avatar_url(profile, request=None):
    if not profile or not profile.avatar:
        return None
    url = profile.avatar.url
    return request.build_absolute_uri(url) if request else url


class UserBriefSerializer(serializers.Serializer):
    """Compact user representation used in tables (submissions, standings...)."""

    def to_representation(self, user):
        profile = getattr(user, "profile", None)
        rating = profile.rating if profile else None
        rated = bool(profile and profile.rated_contests)
        title, key = rank_for(rating or 0, rated)
        return {
            "username": user.username,
            "rating": rating if rated else None,
            "rank": title,
            "rank_key": key,
            "avatar": avatar_url(profile, self.context.get("request")),
        }


def _validate_password(password, user=None):
    try:
        password_validation.validate_password(password, user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(list(exc.messages))
    return password


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=32, error_messages={"blank": "Foydalanuvchi nomini kiriting.", "required": "Foydalanuvchi nomini kiriting."})
    email = serializers.EmailField(error_messages={"invalid": "Email manzili noto'g'ri.", "blank": "Email kiriting.", "required": "Email kiriting."})
    password = serializers.CharField(write_only=True, error_messages={"blank": "Parolni kiriting.", "required": "Parolni kiriting."})
    password_confirm = serializers.CharField(write_only=True, error_messages={"blank": "Parolni takrorlang.", "required": "Parolni takrorlang."})

    def validate_username(self, value):
        try:
            username_validator(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0])
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Bu foydalanuvchi nomi band.")
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Bu email allaqachon ro'yxatdan o'tgan.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Parollar mos kelmadi."})
        candidate = User(username=attrs["username"], email=attrs["email"])
        try:
            _validate_password(attrs["password"], candidate)
        except serializers.ValidationError as exc:
            raise serializers.ValidationError({"password": exc.detail})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["username"], email=validated_data["email"], password=validated_data["password"]
        )


class LoginSerializer(TokenObtainPairSerializer):
    """Login with username *or* email. Returns tokens plus the current user."""

    default_error_messages = {"no_active_account": "Foydalanuvchi nomi yoki parol noto'g'ri."}

    def validate(self, attrs):
        login = (attrs.get(self.username_field) or "").strip()
        if "@" in login:
            user = User.objects.filter(email__iexact=login).only("username").first()
            if user:
                login = user.username
        attrs[self.username_field] = login
        data = super().validate(attrs)
        data["user"] = MeSerializer(self.user, context=self.context).data
        return data


class ProfileFieldsSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ["full_name", "bio", "country", "city", "organization", "show_submissions_publicly"]


class MeSerializer(serializers.ModelSerializer):
    profile = ProfileFieldsSerializer(read_only=True)
    rating = serializers.IntegerField(source="profile.rating", read_only=True)
    max_rating = serializers.IntegerField(source="profile.max_rating", read_only=True)
    rank = serializers.SerializerMethodField()
    rank_key = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "is_staff", "date_joined", "rating", "max_rating", "rank", "rank_key", "avatar", "profile"]

    def get_rank(self, user):
        return user.profile.rank[0]

    def get_rank_key(self, user):
        return user.profile.rank[1]

    def get_avatar(self, user):
        return avatar_url(user.profile, self.context.get("request"))


class MeUpdateSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False, error_messages={"invalid": "Email manzili noto'g'ri."})
    full_name = serializers.CharField(max_length=80, required=False, allow_blank=True)
    bio = serializers.CharField(max_length=500, required=False, allow_blank=True)
    country = serializers.CharField(max_length=60, required=False, allow_blank=True)
    city = serializers.CharField(max_length=60, required=False, allow_blank=True)
    organization = serializers.CharField(max_length=100, required=False, allow_blank=True)
    show_submissions_publicly = serializers.BooleanField(required=False)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("Bu email allaqachon ro'yxatdan o'tgan.")
        return value

    def update(self, user, validated_data):
        if "email" in validated_data:
            user.email = validated_data.pop("email")
            user.save(update_fields=["email"])
        profile = user.profile
        for field, value in validated_data.items():
            setattr(profile, field, value)
        profile.save()
        return user


class AvatarSerializer(serializers.Serializer):
    avatar = serializers.ImageField(error_messages={"invalid_image": "Fayl rasm emas yoki buzilgan.", "required": "Rasm tanlang."})

    def validate_avatar(self, value):
        if value.size > 2 * 1024 * 1024:
            raise serializers.ValidationError("Rasm hajmi 2 MB dan oshmasligi kerak.")
        ext = value.name.rsplit(".", 1)[-1].lower()
        if ext not in {"png", "jpg", "jpeg", "webp", "gif"}:
            raise serializers.ValidationError("Faqat PNG, JPG, WEBP yoki GIF formatlari qabul qilinadi.")
        return value


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True, error_messages={"blank": "Joriy parolni kiriting."})
    new_password = serializers.CharField(write_only=True, error_messages={"blank": "Yangi parolni kiriting."})
    new_password_confirm = serializers.CharField(write_only=True, error_messages={"blank": "Yangi parolni takrorlang."})

    def validate_old_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Joriy parol noto'g'ri.")
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError({"new_password_confirm": "Parollar mos kelmadi."})
        try:
            _validate_password(attrs["new_password"], self.context["request"].user)
        except serializers.ValidationError as exc:
            raise serializers.ValidationError({"new_password": exc.detail})
        return attrs
