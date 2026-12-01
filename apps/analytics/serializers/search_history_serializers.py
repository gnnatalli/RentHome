from django.contrib.auth import authenticate
from rest_framework import serializers

from apps.analytics.models import SearchHistory


class SearchHistoryListSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(
        source='user.email',
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = SearchHistory
        fields = [
            'id',
            'user',
            'user_email',
            'query',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'user',
            'user_email',
            'query',
            'created_at',
        ]


class SearchHistoryCreateSerializer(serializers.ModelSerializer):
    query = serializers.CharField(trim_whitespace=True, max_length=255)

    class Meta:
        model = SearchHistory
        fields = [
            'id',
            'query',
            'user',
            'created_at',
        ]
        read_only_fields = ['id', 'user', 'created_at']

    def validate(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('Search query cannot be blank.')
        return cleaned

    def create(self, validated_data):
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if user and user.is_authenticated:
            validated_data['user'] = user
        else:
            validated_data['user'] = None

        return SearchHistory.objects.create(**validated_data)