from tabernacleorm import Model, StringField, DateTimeField, JSONField
from datetime import datetime
from typing import Optional

class SystemTask(Model):
    """
    Registo de tarefas administrativas e de sistema executadas.
    Usado para garantir que certas operações (como seeds) ocorram apenas uma vez.
    """
    task_name: str = StringField(unique=True, index=True)
    status: str = StringField(default="pending")  # pending, completed, failed
    executed_at: Optional[datetime] = DateTimeField(nullable=True, default=None)
    metadata: Optional[dict] = JSONField(default={})

    created_at: datetime = DateTimeField(auto_now_add=True, default=None)
    updated_at: datetime = DateTimeField(auto_now=True, default=None)

    class Meta:
        collection = "system_tasks"
        table = "system_tasks"
