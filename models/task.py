"""
任务数据模型
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum
from datetime import datetime
import uuid


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class TaskType(str, Enum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    TEST = "test"
    REFLECTION = "reflection"
    ORCHESTRATION = "orchestration"
    GENERIC = "generic"


@dataclass
class SubTask:
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""
    assigned_agent: str = ""
    task_type: TaskType = TaskType.GENERIC
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    retry_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "title": self.title,
            "description": self.description,
            "assigned_agent": self.assigned_agent,
            "task_type": self.task_type.value,
            "status": self.status.value,
            "result": self.result,
            "error": self.error,
            "retry_count": self.retry_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass
class Task:
    """顶层任务，由 Orchestrator 创建，包含若干子任务"""
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    title: str = ""
    description: str = ""                  # 用户原始需求
    architecture: str = ""                 # 确认的技术方案
    subtasks: List[SubTask] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    final_result: Optional[Dict[str, Any]] = None
    user_satisfaction: Optional[str] = None   # "满意" | "不满意"
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def add_subtask(self, subtask: SubTask) -> None:
        self.subtasks.append(subtask)
        self.updated_at = datetime.utcnow().isoformat()

    def get_subtask(self, task_id: str) -> Optional[SubTask]:
        return next((t for t in self.subtasks if t.task_id == task_id), None)

    def all_completed(self) -> bool:
        return all(t.status == TaskStatus.COMPLETED for t in self.subtasks)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "session_id": self.session_id,
            "title": self.title,
            "description": self.description,
            "architecture": self.architecture,
            "subtasks": [t.to_dict() for t in self.subtasks],
            "status": self.status.value,
            "final_result": self.final_result,
            "user_satisfaction": self.user_satisfaction,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
