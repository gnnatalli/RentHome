from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

User = get_user_model()

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'username',
            'first_name',
            'last_name',
            'password',
            'password_confirm',
        ]
        read_only_fields = ['id']

    def validate_email(self, value):
        normalize_email = value.strip().lower()
        if User.objects.filter(email__iexact=normalize_email).exists():
            raise serializers.ValidationError('User with this email already exists.')
        return normalize_email

    def validate_username(self, value):
        cleaned_username = value.strip()
        if len(cleaned_username) < 2:
            raise serializers.ValidationError('Username must be at least 2 characters long.')
        return cleaned_username

    def validate(self, attrs):
        password = attrs.get('password')
        password_confirm = attrs.pop('password_confirm', None)

        if password != password_confirm:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})

        candidate_user = User(
            email=attrs.get('email', ''),
            username=attrs.get('username', ''),
            first_name=attrs.get('first_name', ''),
            last_name=attrs.get('last_name', ''),
        )

        try:
            validate_password(password, user=candidate_user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)})

        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm', None)
        email = validated_data.pop('email')
        username = validated_data.pop('username')
        password = validated_data.pop('password')

        return User.objects.create_user(
            email=email,
            username=username,
            password=password,
            **validated_data,
        )


class UserDetailSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'username',
            'first_name',
            'last_name',
            'full_name',
            'is_staff',
            'is_active',
            'date_joined',
        ]
        read_only_fields = ['id', 'email', 'is_active', 'date_joined']

    def get_full_name(self, obj):
        full_name = f'{obj.first_name} {obj.last_name}'.strip()
        return full_name or obj.username

    def validate_username(self, value):
        cleaned_username = value.strip()
        if not cleaned_username:
            raise serializers.ValidationError('Username cannot be blank.')
        return cleaned_username


class UserShortSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'username',
        ]
        read_only_fields = ['id', 'email', 'username']