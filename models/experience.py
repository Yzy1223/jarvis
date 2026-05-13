"""
经验摘要数据模型 - Cortex 提炼后存入向量库的结构
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime
import uuid


@dataclass
class UserPreferences:
    style: str = ""           # 如 "简约现代"
    priority: str = ""        # 如 "性能优先"
    additional: str = ""      # 其他偏好

    def to_dict(self) -> Dict[str, str]:
        return {
            "style": self.style,
            "priority": self.priority,
            "additional": self.additional,
        }


@dataclass
class Experience:
    """
    一次成功任务的经验摘要。
    满意度为"满意"时由 Cortex 生成，向量化后存入经验库。

    对应文档附录中的经验摘要 JSON 格式。
    """
    experience_id: str = field(default_factory=lambda: f"exp_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:6]}")
    task_id: str = ""
    task: str = ""                              # 任务描述
    architecture: str = ""                      # 技术架构
    workers: List[str] = field(default_factory=list)  # 参与的 Worker
    execution_steps: List[str] = field(default_factory=list)  # 执行步骤
    user_preferences: UserPreferences = field(default_factory=UserPreferences)
    success_pattern: str = ""                   # 成功模式总结
    satisfaction: str = "满意"
    task_category: str = ""                     # 任务类别标签，如 "fullstack_blog"
    use_count: int = 0                          # 被后续任务检索并使用的次数
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def increment_use_count(self) -> int:
        """记录一次被使用，返回当前使用次数"""
        self.use_count += 1
        return self.use_count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "experience_id": self.experience_id,
            "task_id": self.task_id,
            "task": self.task,
            "architecture": self.architecture,
            "workers": self.workers,
            "execution_steps": self.execution_steps,
            "user_preferences": self.user_preferences.to_dict(),
            "success_pattern": self.success_pattern,
            "satisfaction": self.satisfaction,
            "task_category": self.task_category,
            "use_count": self.use_count,
            "created_at": self.created_at,
        }

    def to_text(self) -> str:
        """转为纯文本，用于 Embedding"""
        steps = "\n".join(f"  {s}" for s in self.execution_steps)
        prefs = self.user_preferences.to_dict()
        return (
            f"任务：{self.task}\n"
            f"架构：{self.architecture}\n"
            f"参与 Agent：{', '.join(self.workers)}\n"
            f"执行步骤：\n{steps}\n"
            f"用户偏好：{prefs}\n"
            f"成功模式：{self.success_pattern}\n"
            f"任务类别：{self.task_category}"
        )
