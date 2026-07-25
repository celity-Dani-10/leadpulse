from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import LeadViewSet, PublicLeadCreateView, UserListView

router = DefaultRouter()
router.register("leads", LeadViewSet, basename="lead")

urlpatterns = [
    path("public/leads/", PublicLeadCreateView.as_view(), name="public-lead-create"),
    path("users/", UserListView.as_view(), name="user-list"),
    path("", include(router.urls)),
]
