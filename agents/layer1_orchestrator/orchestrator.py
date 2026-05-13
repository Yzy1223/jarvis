"""
Orchestrator - 第一层规划与编排 Agent
系统总指挥：意图识别 → 技术栈推荐 → 用户确认 → 动态创建 Worker 集群 → 协调执行
"""
from typing import Any, Dict, List, Optional
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from core.agent_base import AgentBase
from core.world_model import WorldModel
from agents.layer1_orchestrator.intent_recognizer import IntentRecognizer
from agents.layer1_orchestrator.task_planner import TaskPlanner
from agents.layer2_workers import FrontendAgent, BackendAgent, DatabaseAgent, TestAgent
from agents.layer3_inspector import Inspector, Cortex, SkillForge, ReflectionEngine
from models.task import Task, SubTask, TaskStatus
from memory.experience_store import ExperienceStore
from memory.skill_store import SkillStore
from protocols.a2a import get_bus


# Worker 名称 → 类映射
WORKER_REGISTRY = {
    "frontend-dev": FrontendAgent,
    "backend-dev": BackendAgent,
    "db-modeler": DatabaseAgent,
    "test-agent": TestAgent,
}


class Orchestrator(AgentBase):
    """
    规划与编排 Agent（第一层）。
    完整工作流：
    1. 意图识别
    2. 检索已有经验/技能
    3. 推荐技术栈并与用户确认
    4. 动态创建 Worker 集群
    5. 有序执行子任务
    6. Inspector 校验 → 整合结果 → 询问满意度
    7. 满意 → Cortex 提炼经验；不满意 → Reflection Engine 深度反思
    """

    def __init__(self):
        super().__init__(name="Orchestrator")
        self._intent_recognizer = IntentRecognizer()
        self._task_planner = TaskPlanner()
        self._inspector = Inspector()
        self._cortex = Cortex()
        self._skill_forge = SkillForge()
        self._reflection_engine = ReflectionEngine()
        self._experience_store = ExperienceStore()
        self._skill_store = SkillStore()
        self._bus = get_bus()

        # 当前会话状态
        self._current_task: Optional[Task] = None
        self._conversation_history: List[Dict[str, str]] = []

    def run(self, user_input: str) -> str:
        """主入口：处理用户输入，返回响应文本"""
        self._pre_action_check()
        self._add_to_history("user", user_input)

        # Step 1: 意图识别
        intent = self._intent_recognizer.recognize(user_input)
        logger.info(f"Orchestrator 意图识别: {intent.get('task_title')}")

        # Step 2: 检索已有技能
        skill = self._find_skill(intent)
        if skill:
            response = (
                f"我已有成熟的「{skill.name}」技能（成功率 {skill.success_rate:.0%}），"
                f"可以直接开始。\n\n"
                f"推荐架构：{skill.recommended_architecture}\n\n"
                f"是否立即开始？（是/否，或告诉我需要调整的地方）"
            )
            self._add_to_history("assistant", response)
            self._pending_intent = intent
            self._pending_skill = skill
            return response

        # Step 3: 检索相关经验
        experiences = self._experience_store.search(
            query=intent.get("task_description", ""),
            top_k=2,
            task_category=intent.get("task_category"),
        )

        # Step 4: 推荐技术栈
        architecture = self._task_planner.recommend_architecture(intent)

        # 构建确认消息
        exp_hint = ""
        if experiences:
            exp_hint = f"\n\n💡 参考经验：{experiences[0].success_pattern}"

        response = (
            f"我理解你的需求：**{intent.get('task_title')}**\n\n"
            f"**功能范围：**\n" + "\n".join(f"- {s}" for s in intent.get("scope", [])) + "\n\n"
            f"**推荐技术栈：** {architecture}{exp_hint}\n\n"
            f"请确认方案，或告诉我需要调整的地方："
        )

        self._pending_intent = intent
        self._pending_architecture = architecture
        self._pending_skill = None
        self._pending_experiences = experiences

        self._add_to_history("assistant", response)
        return response

    def confirm_and_execute(self, user_confirmation: str) -> str:
        """
        用户确认方案后执行任务。
        user_confirmation: 用户的确认/调整意见
        """
        self._pre_action_check()
        self._add_to_history("user", user_confirmation)

        intent = getattr(self, "_pending_intent", None)
        if not intent:
            return "请先描述你的任务需求。"

        # 处理技能直接执行
        skill = getattr(self, "_pending_skill", None)
        architecture = getattr(self, "_pending_architecture", "")

        # 如果用户调整了架构
        if any(kw in user_confirmation.lower() for kw in ["用", "改", "换", "要", "不要"]):
            architecture = user_confirmation  # 简单处理，实际可再次调用 LLM 解析

        # 创建任务计划
        task = self._task_planner.plan(
            intent=intent,
            confirmed_architecture=architecture,
            skill=skill,
        )
        self._current_task = task

        # 记录经验使用
        for exp in getattr(self, "_pending_experiences", []):
            self._skill_forge.record_experience_usage(exp.experience_id)

        # 执行任务
        logger.info(f"Orchestrator 开始执行任务: {task.task_id} | {len(task.subtasks)} 个子任务")
        response = self._execute_task(task)

        self._add_to_history("assistant", response)
        return response

    def handle_satisfaction(self, user_response: str) -> str:
        """处理用户满意度反馈"""
        self._add_to_history("user", user_response)
        task = self._current_task

        if not task:
            return "没有正在进行的任务。"

        satisfied = any(kw in user_response for kw in ["满意", "好", "不错", "可以", "ok", "OK", "yes", "是"])

        if satisfied:
            task.user_satisfaction = "满意"
            # 触发 Cortex 提炼经验
            experience = self._cortex.distill_experience(task, self._conversation_history)
            # 检查是否触发 Skill Forge
            self._skill_forge.check_and_forge()

            response = (
                f"太好了！本次经验已记录，系统会越来越了解你的偏好。\n"
                f"经验 ID：{experience.experience_id}"
            )
        else:
            task.user_satisfaction = "不满意"
            # 触发深度反思
            reflection_log = self._reflection_engine.reflect(
                task=task,
                reflection_type="deep",
                conversation_history=self._conversation_history,
            )
            response = (
                f"收到，我来分析问题所在：\n\n"
                f"**根本原因：** {reflection_log.root_cause}\n"
                f"**目标偏差：** {reflection_log.goal_gap}\n"
                f"**改进方向：** {reflection_log.lesson}\n\n"
                f"请告诉我具体哪里不满意，我来重新调整。"
            )

        self._add_to_history("assistant", response)
        return response

    # ── 任务执行 ──────────────────────────────────────────────
    def _execute_task(self, task: Task) -> str:
        """有序执行所有子任务"""
        task.status = TaskStatus.IN_PROGRESS

        for subtask in task.subtasks:
            logger.info(f"执行子任务: [{subtask.assigned_agent}] {subtask.title}")
            subtask.status = TaskStatus.IN_PROGRESS

            # 动态创建 Worker
            worker = self._create_worker(subtask.assigned_agent)
            if not worker:
                subtask.status = TaskStatus.FAILED
                subtask.error = f"未知 Worker: {subtask.assigned_agent}"
                continue

            # 执行
            result = worker.execute_subtask(subtask)
            subtask.result = result

            # Inspector 校验
            messages = self._bus.consume("Inspector")
            all_passed = True
            for msg in messages:
                validation = self._inspector.validate_message(msg)
                if not validation.passed:
                    all_passed = False
                    subtask.retry_count += 1
                    if subtask.retry_count <= 3:
                        logger.warning(f"Inspector 校验失败，重试 {subtask.retry_count}/3")
                        result = worker.execute_subtask(subtask)
                        subtask.result = result

            if all_passed:
                subtask.status = TaskStatus.COMPLETED
            else:
                subtask.status = TaskStatus.FAILED

        # 整体校验
        all_passed, errors = self._inspector.validate_task(task)

        if all_passed:
            task.status = TaskStatus.COMPLETED
            integrated = self._inspector.integrate_results(task)
            task.final_result = integrated
            satisfaction_msg = self._inspector.ask_satisfaction(task)
            return satisfaction_msg
        else:
            task.status = TaskStatus.FAILED
            return f"任务执行遇到问题：\n" + "\n".join(f"- {e}" for e in errors)

    def _create_worker(self, agent_name: str):
        """动态创建 Worker 实例"""
        worker_class = WORKER_REGISTRY.get(agent_name)
        if worker_class:
            return worker_class()
        logger.error(f"未知 Worker: {agent_name}")
        return None

    def _find_skill(self, intent: Dict[str, Any]):
        """检索是否有可用技能"""
        skills = self._skill_store.search(
            query=intent.get("task_description", ""),
            top_k=1,
            task_category=intent.get("task_category"),
        )
        return skills[0] if skills else None

    def _add_to_history(self, role: str, content: str) -> None:
        self._conversation_history.append({"role": role, "content": content})
