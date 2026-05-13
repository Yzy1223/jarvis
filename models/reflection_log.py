"""
反思日志数据模型 - Reflection Engine 生成的结构化反思记录
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum
from datetime import datetime
import uuid


class ReflectionType(str, Enum):
    LIGHT = "light"    # 轻量反思（每次任务结束自动触发）
    DEEP = "deep"      # 深度反思（用户不满意或任务失败时触发）


@dataclass
class ReflectionLog:
    """
    结构化反思日志。
    对应文档 3.4.5 节的 Reflection Log 格式。
    """
    log_id: str = field(default_factory=lambda: f"reflect_{uuid.uuid4().hex[:8]}")
    task_id: str = ""
    reflection_type: ReflectionType = ReflectionType.LIGHT

    # 五大分析维度（对应文档 3.4.4）
    goal_gap: str = ""              # a. 目标偏差：用户真正目标 vs 系统最终结果
    root_cause: str = ""            # 根本原因
    execution_issue: str = ""       # c. 执行错误：哪一步导致返工
    coordination_issue: str = ""    # d. 协作错误：多 Agent 协作问题
    tool_failure: str = ""          # e. 工具失败原因

    # 决策分析
    decision_error: str = ""        # b. 决策错误：技术选型/架构问题

    # 改进建议
    lesson: str = ""                # 经验教训
    next_rule: str = ""             # 下次必须遵守的规则
    strategy_update: str = ""       # 策略更新建议

    # 执行路径记录（轻量反思）
    execution_path: List[str] = field(default_factory=list)
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    rework_points: List[str] = field(default_factory=list)
    success_patterns: List[str] = field(default_factory=list)

    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "log_id": self.log_id,
            "task_id": self.task_id,
            "reflection_type": self.reflection_type.value,
            "goal_gap": self.goal_gap,
            "root_cause": self.root_cause,
            "execution_issue": self.execution_issue,
            "coordination_issue": self.coordination_issue,
            "tool_failure": self.tool_failure,
            "decision_error": self.decision_error,
            "lesson": self.lesson,
            "next_rule": self.next_rule,
            "strategy_update": self.strategy_update,
            "execution_path": self.execution_path,
            "performance_metrics": self.performance_metrics,
            "rework_points": self.rework_points,
            "success_patterns": self.success_patterns,
            "created_at": self.created_at,
        }

    def to_text(self) -> str:
        """转为纯文本，用于 Skill Forge 检测同类问题"""
        return (
            f"任务ID：{self.task_id}\n"
            f"反思类型：{self.reflection_type.value}\n"
            f"目标偏差：{self.goal_gap}\n"
            f"根本原因：{self.root_cause}\n"
            f"执行问题：{self.execution_issue}\n"
            f"协作问题：{self.coordination_issue}\n"
            f"决策错误：{self.decision_error}\n"
            f"经验教训：{self.lesson}\n"
            f"下次规则：{self.next_rule}"
        )
