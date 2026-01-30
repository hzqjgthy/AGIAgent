# Celery异步任务配置
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    'customer_service',
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=['app.tasks.document_tasks', 'app.tasks.graph_tasks']
)

# Celery配置
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30分钟超时
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# 定时任务配置
celery_app.conf.beat_schedule = {
    'cleanup-old-logs': {
        'task': 'app.tasks.cleanup.cleanup_old_logs',
        'schedule': 3600.0,  # 每小时执行
    },
}