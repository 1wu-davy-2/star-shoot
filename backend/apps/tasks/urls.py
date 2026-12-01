"""任务域路由。

所有路径同时兼容「带尾斜杠」与「不带尾斜杠」两种写法。
"""
from django.urls import re_path

from . import views

app_name = 'tasks'

urlpatterns = [
    # 商品图片读取（公开，长缓存）
    re_path(r'^images/(?P<pk>\d+)/?$', views.ProductImageView.as_view(), name='product-image'),
    re_path(r'^uploads/?$', views.UploadAssetView.as_view(), name='upload-asset'),
    re_path(r'^uploads/(?P<pk>\d+)/?$', views.UploadAssetReadView.as_view(), name='upload-asset-read'),

    # 字典
    re_path(r'^categories/?$', views.TaskCategoryListView.as_view(), name='task-categories'),

    # 任务
    re_path(r'^tasks/?$', views.TaskListCreateView.as_view(), name='task-list'),
    re_path(r'^tasks/(?P<pk>\d+)/?$', views.TaskDetailView.as_view(), name='task-detail'),
    re_path(r'^tasks/(?P<pk>\d+)/review/?$', views.TaskReviewView.as_view(), name='task-review'),
    re_path(r'^tasks/(?P<pk>\d+)/apply/?$', views.ApplyTaskView.as_view(), name='task-apply'),

    # 报名
    re_path(r'^applications/?$', views.ApplicationListView.as_view(), name='application-list'),
    re_path(r'^applications/(?P<pk>\d+)/accept/?$', views.AcceptApplicationView.as_view(), name='application-accept'),
    re_path(r'^applications/(?P<pk>\d+)/reject/?$', views.RejectApplicationView.as_view(), name='application-reject'),

    # 订单
    re_path(r'^orders/?$', views.OrderListView.as_view(), name='order-list'),
    re_path(r'^orders/(?P<pk>\d+)/?$', views.OrderDetailView.as_view(), name='order-detail'),
    re_path(r'^orders/(?P<pk>\d+)/ship/?$', views.ShipOrderView.as_view(), name='order-ship'),
    re_path(r'^orders/(?P<pk>\d+)/start-shooting/?$', views.StartShootingView.as_view(), name='order-start-shooting'),
    re_path(r'^orders/(?P<pk>\d+)/submit/?$', views.SubmitOrderView.as_view(), name='order-submit'),
    re_path(r'^orders/(?P<pk>\d+)/mark-returned/?$', views.MarkReturnedView.as_view(), name='order-mark-returned'),
    re_path(r'^orders/(?P<pk>\d+)/complete/?$', views.CompleteOrderView.as_view(), name='order-complete'),
]
