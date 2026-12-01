from django.contrib import admin

from .models import Order, OrderTimeline, Task, TaskApplication


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'user', 'category', 'type', 'commission',
                    'quantity', 'status', 'deadline', 'created_at')
    list_filter = ('status', 'type', 'category')
    search_fields = ('title', 'requirement')
    date_hierarchy = 'created_at'


@admin.register(TaskApplication)
class TaskApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'task', 'user', 'status', 'applied_at', 'decided_at')
    list_filter = ('status',)
    search_fields = ('user__username', 'task__title')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'task', 'talent', 'status', 'ship_no', 'return_no',
                    'submitted_at', 'completed_at', 'created_at')
    list_filter = ('status',)
    search_fields = ('ship_no', 'return_no', 'talent__username')


@admin.register(OrderTimeline)
class OrderTimelineAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'from_status', 'to_status', 'operator', 'created_at')
    list_filter = ('to_status',)
    search_fields = ('order__id', 'note')
    readonly_fields = ('created_at',)
