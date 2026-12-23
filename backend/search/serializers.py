from rest_framework import serializers

from search.services import ALLOWED_FILTER_FIELDS


class SimilaritySearchSerializer(serializers.Serializer):
    query = serializers.CharField(allow_blank=False, trim_whitespace=True, max_length=500)
    top_k = serializers.IntegerField(min_value=1, max_value=50, default=5)
    filters = serializers.DictField(
        child=serializers.CharField(),
        required=False,
        default=dict,
    )

    def validate_filters(self, value: dict[str, str]) -> dict[str, str]:
        invalid = set(value.keys()) - ALLOWED_FILTER_FIELDS
        if invalid:
            raise serializers.ValidationError(
                f"Unsupported filter fields: {sorted(invalid)}. Allowed: {sorted(ALLOWED_FILTER_FIELDS)}"
            )
        return value


class RagChatSerializer(serializers.Serializer):
    question = serializers.CharField(allow_blank=False, trim_whitespace=True, max_length=500)
    top_k = serializers.IntegerField(min_value=1, max_value=20, default=5)
    filters = serializers.DictField(
        child=serializers.CharField(),
        required=False,
        default=dict,
    )

    def validate_filters(self, value: dict[str, str]) -> dict[str, str]:
        invalid = set(value.keys()) - ALLOWED_FILTER_FIELDS
        if invalid:
            raise serializers.ValidationError(
                f"Unsupported filter fields: {sorted(invalid)}. Allowed: {sorted(ALLOWED_FILTER_FIELDS)}"
            )
        return value
