from django.urls import path

from .views import (
    AuditLogDetailView,
    AuditLogListView,
    NoticeDetailView,
    NoticeListCreateView,
)

app_name = "ops"

urlpatterns = [
    path("notices", NoticeListCreateView.as_view(), name="notice-list"),
    path("notices/<int:pk>", NoticeDetailView.as_view(), name="notice-detail"),
    path("audit-logs", AuditLogListView.as_view(), name="audit-log-list"),
    path("audit-logs/<int:pk>", AuditLogDetailView.as_view(), name="audit-log-detail"),
]
