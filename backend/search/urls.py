from django.urls import path

from search.views import HealthView, MetricsView, RagChatView, SimilaritySearchView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("metrics/", MetricsView.as_view(), name="metrics"),
    path("search/", SimilaritySearchView.as_view(), name="similarity-search"),
    path("chat/", RagChatView.as_view(), name="rag-chat"),
]
