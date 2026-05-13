"""
Skill 数据模型 - Skill Forge 提炼后存入技能库的可复用技能
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime
import uuid


@dataclass
class Skill:
    """
    可复用技能定义。
    当某条经验被使用 ≥3 次后，由 Skill Forge 自动提炼生成。
    Orchestrator 可直接调用，跳过讨论阶段。
    """
    skill_id: str = field(default_factory=lambda: f"skill_{uuid.uuid4().hex[:8]}")
    name: str = ""                              # 技能名称，如 "create_personal_blog"
    description: str = ""                       # 技能描述
    task_category: str = ""                     # 适用任务类别
    source_experience_ids: List[str] = field(default_factory=list)  # 来源经验 ID 列表

    # 核心内容
    prompt_template: str = ""                   # 标准化 Prompt 模板
    execution_steps: List[str] = field(default_factory=list)  # 提炼后的通用执行步骤
    decision_logic: str = ""                    # 关键决策逻辑
    pitfalls: List[str] = field(default_factory=list)         # 避坑原则
    recommended_architecture: str = ""          # 推荐技术架构

    # 统计
    use_count: int = 0                          # 技能被调用次数
    success_rate: float = 1.0                   # 成功率

    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def increment_use(self, success: bool = True) -> None:
        self.use_count += 1
        # 简单滑动平均更新成功率
        self.success_rate = (
            (self.success_rate * (self.use_count - 1) + (1.0 if success else 0.0))
            / self.use_count
        )
        self.updated_at = datetime.utcnow().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "task_category": self.task_category,
            "source_experience_ids": self.source_experience_ids,
            "prompt_template": self.prompt_template,
            "execution_steps": self.execution_steps,
            "decision_logic": self.decision_logic,
            "pitfalls": self.pitfalls,
            "recommended_architecture": self.recommended_architecture,
            "use_count": self.use_count,
            "success_rate": self.success_rate,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    def to_text(self) -> str:
        """转为纯文本，用于 Embedding 检索"""
        steps = "\n".join(f"  {s}" for s in self.execution_steps)
        pitfalls = "\n".join(f"  - {p}" for p in self.pitfalls)
        return (
            f"技能：{self.name}\n"
            f"描述：{self.description}\n"
            f"适用类别：{self.task_category}\n"
            f"推荐架构：{self.recommended_architecture}\n"
            f"执行步骤：\n{steps}\n"
            f"决策逻辑：{self.decision_logic}\n"
            f"避坑原则：\n{pitfalls}"
        )
