from django.urls import path

from search.views import HealthView, MetricsView, SimilaritySearchView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("metrics/", MetricsView.as_view(), name="metrics"),
    path("search/", SimilaritySearchView.as_view(), name="similarity-search"),
]
