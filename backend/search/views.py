import requests
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from search.middleware import get_metrics_snapshot
from search.rag import ask_rag
from search.serializers import RagChatSerializer, SimilaritySearchSerializer
from search.services import check_health, search_similar_events


class HealthView(APIView):
    def get(self, request):
        health = check_health()
        http_status = (
            status.HTTP_200_OK
            if health["status"] == "healthy"
            else status.HTTP_503_SERVICE_UNAVAILABLE
        )
        return Response(health, status=http_status)


class MetricsView(APIView):
    def get(self, request):
        return Response(get_metrics_snapshot(), status=status.HTTP_200_OK)


class SimilaritySearchView(APIView):
    def post(self, request):
        serializer = SimilaritySearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        payload = search_similar_events(
            query=data["query"],
            top_k=data["top_k"],
            filters=data.get("filters"),
        )
        return Response(payload, status=status.HTTP_200_OK)


class RagChatView(APIView):
    def post(self, request):
        serializer = RagChatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            payload = ask_rag(
                question=data["question"],
                top_k=data["top_k"],
                filters=data.get("filters"),
            )
        except requests.RequestException as exc:
            return Response(
                {"error": "Ollama LLM request failed", "detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(payload, status=status.HTTP_200_OK)
