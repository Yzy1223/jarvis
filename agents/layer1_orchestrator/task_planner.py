"""
任务规划器 - 将意图拆解为子任务，推荐技术栈，生成执行计划
"""
import json
from typing import Any, Dict, List, Optional
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from core.agent_base import AgentBase
from models.task import Task, SubTask, TaskType
from models.skill import Skill


# Worker 名称 → TaskType 映射
WORKER_TYPE_MAP = {
    "frontend": TaskType.FRONTEND,
    "backend": TaskType.BACKEND,
    "database": TaskType.DATABASE,
    "test": TaskType.TEST,
}

# Worker 默认执行顺序（数据库 → 后端 → 前端 → 测试）
WORKER_ORDER = ["database", "backend", "frontend", "test"]


class TaskPlanner(AgentBase):
    """
    任务规划器。
    职责：
    - 推荐技术栈
    - 将任务拆解为有序子任务
    - 为每个子任务分配 Worker
    - 可选：利用已有 Skill 跳过讨论
    """

    def __init__(self):
        super().__init__(name="TaskPlanner")

    def run(self, input_data: Any) -> Any:
        if isinstance(input_data, dict):
            return self.plan(
                intent=input_data.get("intent", {}),
                confirmed_architecture=input_data.get("confirmed_architecture", ""),
                skill=input_data.get("skill"),
            )
        return None

    def recommend_architecture(self, intent: Dict[str, Any]) -> str:
        """根据意图推荐技术栈，返回推荐方案文本"""
        self._pre_action_check()

        system_prompt = """你是一名技术架构师。请根据任务需求推荐最合适的技术栈，以简洁的文本返回推荐方案（不超过100字）。"""

        user_prompt = f"""任务：{intent.get('task_description', '')}
类别：{intent.get('task_category', '')}
需要的模块：{intent.get('requires_workers', [])}
约束：{intent.get('constraints', [])}
用户偏好：{json.dumps(intent.get('user_preferences', {}), ensure_ascii=False)}

请推荐技术栈（格式示例：Next.js 14 + FastAPI + PostgreSQL）"""

        try:
            response = self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ])
            arch = response.content.strip()
            logger.info(f"技术栈推荐: {arch}")
            return arch
        except Exception as e:
            logger.error(f"技术栈推荐失败: {e}")
            return "Python + FastAPI + SQLite"

    def plan(
        self,
        intent: Dict[str, Any],
        confirmed_architecture: str,
        skill: Optional[Skill] = None,
    ) -> Task:
        """
        生成完整任务计划，包含有序子任务列表。
        如果有可用 Skill，直接使用 Skill 的执行步骤。
        """
        self._pre_action_check()
        import uuid

        task = Task(
            session_id=str(uuid.uuid4()),
            title=intent.get("task_title", "未命名任务"),
            description=intent.get("task_description", ""),
            architecture=confirmed_architecture,
        )

        # 更新 World Model 用户偏好
        prefs = intent.get("user_preferences", {})
        for k, v in prefs.items():
            if v:
                self._world_model.update_preference(k, v)

        # 生成子任务
        if skill:
            subtasks = self._plan_from_skill(task, skill, intent)
        else:
            subtasks = self._plan_with_llm(task, intent, confirmed_architecture)

        for st in subtasks:
            task.add_subtask(st)

        logger.info(f"任务规划完成: {task.task_id} | {len(task.subtasks)} 个子任务")
        return task

    def _plan_from_skill(
        self,
        task: Task,
        skill: Skill,
        intent: Dict[str, Any],
    ) -> List[SubTask]:
        """基于已有 Skill 生成子任务（跳过讨论）"""
        logger.info(f"使用 Skill [{skill.name}] 规划任务")
        subtasks = []
        requires = intent.get("requires_workers", WORKER_ORDER)
        ordered = [w for w in WORKER_ORDER if w in requires]

        for i, step in enumerate(skill.execution_steps):
            worker = ordered[i] if i < len(ordered) else "backend"
            worker_name = self._worker_name(worker)
            subtasks.append(SubTask(
                title=step,
                description=f"{step}\n\n参考架构：{skill.recommended_architecture}",
                assigned_agent=worker_name,
                task_type=WORKER_TYPE_MAP.get(worker, TaskType.GENERIC),
            ))
        return subtasks

    def _plan_with_llm(
        self,
        task: Task,
        intent: Dict[str, Any],
        architecture: str,
    ) -> List[SubTask]:
        """用 LLM 生成子任务列表"""
        requires = intent.get("requires_workers", ["backend"])
        ordered_workers = [w for w in WORKER_ORDER if w in requires]

        system_prompt = """你是一名项目经理。请将任务拆解为有序子任务列表，以 JSON 格式返回：
[
  {
    "title": "子任务标题",
    "description": "详细描述",
    "worker": "database|backend|frontend|test"
  }
]
只返回 JSON 数组，不要其他内容。"""

        user_prompt = f"""任务：{task.description}
架构：{architecture}
需要的 Worker：{ordered_workers}
功能范围：{intent.get('scope', [])}
约束：{intent.get('constraints', [])}

注意：子任务必须按依赖顺序排列（数据库 → 后端 → 前端 → 测试）"""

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
            plans = json.loads(content)

            subtasks = []
            for p in plans:
                worker = p.get("worker", "backend")
                subtasks.append(SubTask(
                    title=p.get("title", ""),
                    description=p.get("description", ""),
                    assigned_agent=self._worker_name(worker),
                    task_type=WORKER_TYPE_MAP.get(worker, TaskType.GENERIC),
                ))
            return subtasks
        except Exception as e:
            logger.error(f"LLM 任务规划失败: {e}")
            # 降级：按 requires_workers 生成默认子任务
            return [
                SubTask(
                    title=f"{w} 开发",
                    description=task.description,
                    assigned_agent=self._worker_name(w),
                    task_type=WORKER_TYPE_MAP.get(w, TaskType.GENERIC),
                )
                for w in ordered_workers
            ]

    def _worker_name(self, worker_type: str) -> str:
        names = {
            "frontend": "frontend-dev",
            "backend": "backend-dev",
            "database": "db-modeler",
            "test": "test-agent",
        }
        return names.get(worker_type, worker_type)
