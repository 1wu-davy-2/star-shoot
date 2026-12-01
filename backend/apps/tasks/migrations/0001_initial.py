import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Task',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('title', models.CharField(max_length=200, verbose_name='任务标题')),
                ('category', models.CharField(db_index=True, max_length=64, verbose_name='商品类目')),
                ('type', models.CharField(choices=[('ship', '寄拍'), ('gift', '赠拍')], db_index=True, default='ship', max_length=16, verbose_name='任务类型')),
                ('commission', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='佣金')),
                ('quantity', models.PositiveIntegerField(default=1, verbose_name='招募人数')),
                ('deadline', models.DateTimeField(db_index=True, verbose_name='报名截止时间')),
                ('requirement', models.TextField(blank=True, default='', verbose_name='任务要求')),
                ('images', models.JSONField(blank=True, default=list, verbose_name='任务图片')),
                ('max_applicants', models.PositiveIntegerField(default=50, help_text='报名人数达到上限后不再接受新报名', verbose_name='最多报名人数')),
                ('status', models.CharField(choices=[('draft', '草稿'), ('pending_review', '待审核'), ('recruiting', '招募中'), ('closed', '已关闭')], db_index=True, default='pending_review', max_length=32, verbose_name='任务状态')),
                ('reviewed_at', models.DateTimeField(blank=True, null=True, verbose_name='审核时间')),
                ('review_note', models.TextField(blank=True, default='', verbose_name='审核备注')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='merchant_tasks', to=settings.AUTH_USER_MODEL, verbose_name='发布商家')),
            ],
            options={
                'verbose_name': '任务',
                'verbose_name_plural': '任务',
                'ordering': ('-created_at',),
                'indexes': [
                    models.Index(fields=['status', '-created_at'], name='task_status_created_idx'),
                    models.Index(fields=['category', 'status'], name='task_category_status_idx'),
                ],
            },
        ),
        migrations.CreateModel(
            name='TaskApplication',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('pending', '待审核'), ('accepted', '已通过'), ('rejected', '已拒绝')], db_index=True, default='pending', max_length=16, verbose_name='报名状态')),
                ('note', models.TextField(blank=True, default='', verbose_name='报名备注')),
                ('applied_at', models.DateTimeField(auto_now_add=True, verbose_name='报名时间')),
                ('decided_at', models.DateTimeField(blank=True, null=True, verbose_name='审核时间')),
                ('task', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='applications', to='tasks.task', verbose_name='任务')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='task_applications', to=settings.AUTH_USER_MODEL, verbose_name='报名达人')),
            ],
            options={
                'verbose_name': '任务报名',
                'verbose_name_plural': '任务报名',
                'ordering': ('-applied_at',),
                'indexes': [
                    models.Index(fields=['status', '-applied_at'], name='apply_status_applied_idx'),
                    models.Index(fields=['user', '-applied_at'], name='apply_user_applied_idx'),
                ],
                'constraints': [
                    models.UniqueConstraint(fields=('task', 'user'), name='uniq_task_application_task_user'),
                ],
            },
        ),
        migrations.CreateModel(
            name='Order',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('status', models.CharField(choices=[('applied', '已报名'), ('selected', '已派单'), ('shipped', '商家已发货'), ('shooting', '拍摄中'), ('submitted', '待审核'), ('returning', '待寄回'), ('completed', '已完成')], db_index=True, default='applied', max_length=16, verbose_name='订单状态')),
                ('ship_no', models.CharField(blank=True, default='', max_length=128, verbose_name='商家发货单号')),
                ('ship_company', models.CharField(blank=True, default='', max_length=64, verbose_name='发货快递公司')),
                ('return_no', models.CharField(blank=True, default='', max_length=128, verbose_name='达人寄回单号')),
                ('submitted_images', models.JSONField(blank=True, default=list, verbose_name='提交成片')),
                ('note', models.TextField(blank=True, default='', verbose_name='订单备注')),
                ('submitted_at', models.DateTimeField(blank=True, null=True, verbose_name='提交成片时间')),
                ('completed_at', models.DateTimeField(blank=True, null=True, verbose_name='完成时间')),
                ('application', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='order', to='tasks.taskapplication', verbose_name='来源报名')),
                ('talent', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='talent_orders', to=settings.AUTH_USER_MODEL, verbose_name='接单达人')),
                ('task', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='orders', to='tasks.task', verbose_name='任务')),
            ],
            options={
                'verbose_name': '订单',
                'verbose_name_plural': '订单',
                'ordering': ('-created_at',),
                'indexes': [
                    models.Index(fields=['status', '-created_at'], name='order_status_created_idx'),
                    models.Index(fields=['talent', '-created_at'], name='order_talent_created_idx'),
                    models.Index(fields=['task', 'status'], name='order_task_status_idx'),
                ],
            },
        ),
        migrations.CreateModel(
            name='OrderTimeline',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('from_status', models.CharField(blank=True, choices=[('applied', '已报名'), ('selected', '已派单'), ('shipped', '商家已发货'), ('shooting', '拍摄中'), ('submitted', '待审核'), ('returning', '待寄回'), ('completed', '已完成')], default='', max_length=16, verbose_name='原状态')),
                ('to_status', models.CharField(choices=[('applied', '已报名'), ('selected', '已派单'), ('shipped', '商家已发货'), ('shooting', '拍摄中'), ('submitted', '待审核'), ('returning', '待寄回'), ('completed', '已完成')], max_length=16, verbose_name='新状态')),
                ('note', models.TextField(blank=True, default='', verbose_name='操作说明')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='发生时间')),
                ('operator', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='order_operations', to=settings.AUTH_USER_MODEL, verbose_name='操作人')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='timeline', to='tasks.order', verbose_name='订单')),
            ],
            options={
                'verbose_name': '订单轨迹',
                'verbose_name_plural': '订单轨迹',
                'ordering': ('created_at', 'id'),
                'indexes': [
                    models.Index(fields=['order', 'created_at'], name='timeline_order_created_idx'),
                ],
            },
        ),
    ]
