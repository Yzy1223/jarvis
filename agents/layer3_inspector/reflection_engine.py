"""
Reflection Engine - 反思引擎
任务完成后（成功或失败）进行因果分析、错误定位与策略修正
"""
import json
from typing import Any, Dict, List, Optional
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from core.agent_base import AgentBase
from core.world_model import WorldModel
from models.task import Task, TaskStatus
from models.reflection_log import ReflectionLog, ReflectionType
from protocols.mcp import MCPCallLog


class ReflectionEngine(AgentBase):
    """
    反思引擎（第三层 d）。
    触发时机：
    - 轻量反思：每次任务结束自动触发
    - 深度反思：用户不满意、任务失败、重试超限时触发
    职责：
    - 分析任务成功/失败原因（五维分析）
    - 定位错误节点
    - 生成 Reflection Log
    - 更新 World Model 和 agent.md 规则
    """

    def __init__(self):
        super().__init__(name="ReflectionEngine")
        self._world_model = WorldModel()
        self._mcp_log = MCPCallLog()

    def run(self, input_data: Any) -> Any:
        if isinstance(input_data, dict):
            task = input_data.get("task")
            reflection_type = input_data.get("type", "light")
            conversation_history = input_data.get("conversation_history", [])
            if task:
                return self.reflect(task, reflection_type, conversation_history)
        return {"status": "error", "message": "ReflectionEngine 需要 task 和 type"}

    def reflect(
        self,
        task: Task,
        reflection_type: str = "light",
        conversation_history: List[Dict[str, str]] = None,
    ) -> ReflectionLog:
        """
        核心反思方法。
        type: "light" | "deep"
        """
        self._pre_action_check()
        r_type = ReflectionType.DEEP if reflection_type == "deep" else ReflectionType.LIGHT

        logger.info(f"ReflectionEngine 开始反思: task_id={task.task_id} | type={r_type}")

        if r_type == ReflectionType.LIGHT:
            return self._light_reflection(task)
        else:
            return self._deep_reflection(task, conversation_history or [])

    def _light_reflection(self, task: Task) -> ReflectionLog:
        """轻量反思：记录执行路径、性能指标、返工点"""
        log = ReflectionLog(
            task_id=task.task_id,
            reflection_type=ReflectionType.LIGHT,
        )

        # 执行路径
        log.execution_path = [
            f"{s.assigned_agent}: {s.title} ({s.status.value})"
            for s in task.subtasks
        ]

        # 返工点（重试过的子任务）
        log.rework_points = [
            s.title for s in task.subtasks if s.retry_count > 0
        ]

        # 成功模式（全部完成的情况）
        if task.all_completed():
            log.success_patterns = [
                f"架构选型: {task.architecture}",
                f"Agent 协作顺序: {' → '.join(s.assigned_agent for s in task.subtasks)}",
            ]

        logger.info(f"ReflectionEngine 轻量反思完成: {log.log_id}")
        return log

    def _deep_reflection(
        self,
        task: Task,
        conversation_history: List[Dict[str, str]],
    ) -> ReflectionLog:
        """深度反思：五维分析 + LLM 生成改进建议"""
        log = ReflectionLog(
            task_id=task.task_id,
            reflection_type=ReflectionType.DEEP,
        )

        # 收集执行证据
        evidence = self._collect_evidence(task)

        # 用 LLM 进行五维分析
        analysis = self._analyze_with_llm(task, evidence, conversation_history)

        log.goal_gap = analysis.get("goal_gap", "")
        log.root_cause = analysis.get("root_cause", "")
        log.execution_issue = analysis.get("execution_issue", "")
        log.coordination_issue = analysis.get("coordination_issue", "")
        log.tool_failure = analysis.get("tool_failure", "")
        log.decision_error = analysis.get("decision_error", "")
        log.lesson = analysis.get("lesson", "")
        log.next_rule = analysis.get("next_rule", "")
        log.strategy_update = analysis.get("strategy_update", "")

        logger.info(f"ReflectionEngine 深度反思完成: {log.log_id} | 根因: {log.root_cause}")
        return log

    def _collect_evidence(self, task: Task) -> Dict[str, Any]:
        """收集执行证据"""
        failed_calls = self._mcp_log.get_failed()
        task_failed_calls = [c for c in failed_calls if c.context.task_id == task.task_id]

        return {
            "task_status": task.status.value,
            "subtasks": [
                {
                    "agent": s.assigned_agent,
                    "title": s.title,
                    "status": s.status.value,
                    "retry_count": s.retry_count,
                    "error": s.error,
                }
                for s in task.subtasks
            ],
            "failed_tool_calls": [
                {
                    "tool": c.tool_name,
                    "agent": c.context.agent_name,
                    "error": c.error,
                }
                for c in task_failed_calls
            ],
            "world_model": self._world_model.to_dict(),
        }

    def _analyze_with_llm(
        self,
        task: Task,
        evidence: Dict[str, Any],
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, str]:
        """用 LLM 进行五维分析"""
        system_prompt = """你是一个系统反思专家。请对任务失败进行五维分析，以 JSON 格式返回：
{
  "goal_gap": "用户真正目标 vs 系统最终结果的偏差",
  "root_cause": "根本原因（一句话）",
  "execution_issue": "执行错误：哪一步导致返工",
  "coordination_issue": "协作错误：多 Agent 协作问题",
  "tool_failure": "工具失败原因",
  "decision_error": "决策错误：技术选型/架构问题",
  "lesson": "经验教训（一句话）",
  "next_rule": "下次必须遵守的规则",
  "strategy_update": "策略更新建议"
}
只返回 JSON，不要其他内容。"""

        user_prompt = f"""任务描述：{task.description}
架构：{task.architecture}
最终状态：{task.status.value}

执行证据：
{json.dumps(evidence, ensure_ascii=False, indent=2)[:2000]}

对话历史（最后5轮）：
{self._format_last_turns(conversation_history, 5)}"""

        try:
            response = self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ])
            content = response.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            return json.loads(content)
        except Exception as e:
            logger.error(f"ReflectionEngine LLM 分析失败: {e}")
            return {
                "goal_gap": "分析失败",
                "root_cause": str(e),
                "execution_issue": "",
                "coordination_issue": "",
                "tool_failure": "",
                "decision_error": "",
                "lesson": "需要人工介入分析",
                "next_rule": "",
                "strategy_update": "",
            }

    def _format_last_turns(self, history: List[Dict[str, str]], n: int) -> str:
        last_n = history[-n:] if len(history) > n else history
        return "\n".join(f"[{t.get('role')}]: {t.get('content')}" for t in last_n)
