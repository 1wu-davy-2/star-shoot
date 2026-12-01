from django.urls import path

from .views import (
    MyPostListView,
    PostCommentListCreateView,
    PostDetailView,
    PostLikeView,
    PostListCreateView,
)

app_name = "community"

urlpatterns = [
    path("posts", PostListCreateView.as_view(), name="post-list"),
    path("posts/<int:pk>", PostDetailView.as_view(), name="post-detail"),
    path("posts/<int:pk>/like", PostLikeView.as_view(), name="post-like"),
    path(
        "posts/<int:pk>/comments",
        PostCommentListCreateView.as_view(),
        name="post-comments",
    ),
    path("my/posts", MyPostListView.as_view(), name="my-posts"),
]
