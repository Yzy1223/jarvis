"""
Cortex - 经验提炼与记忆 Agent
用户满意后，回顾完整对话历史，提取经验并向量化存储
"""
from typing import Any, Dict, List, Optional
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from core.agent_base import AgentBase
from models.task import Task
from models.experience import Experience, UserPreferences
from memory.experience_store import ExperienceStore


class Cortex(AgentBase):
    """
    经验提炼与记忆 Agent（第三层 b）。
    触发时机：用户对最终交付物评价为"满意"时。
    职责：
    - 回顾完整对话历史
    - 提取执行步骤、关键决策、用户偏好
    - 生成经验摘要 JSON
    - 向量化存入经验库
    """

    def __init__(self):
        super().__init__(name="Cortex")
        self._experience_store = ExperienceStore()

    def run(self, input_data: Any) -> Any:
        if isinstance(input_data, dict):
            task = input_data.get("task")
            conversation_history = input_data.get("conversation_history", [])
            if task:
                return self.distill_experience(task, conversation_history)
        return {"status": "error", "message": "Cortex 需要 task 和 conversation_history"}

    def distill_experience(
        self,
        task: Task,
        conversation_history: List[Dict[str, str]],
    ) -> Experience:
        """
        核心方法：从对话历史中提炼经验。
        1. 定位用户最初提出任务的轮次
        2. 提取执行步骤、决策、偏好
        3. 生成结构化经验摘要
        4. 存入向量库
        """
        self._pre_action_check()
        logger.info(f"Cortex 开始提炼经验: task_id={task.task_id}")

        # Step 1: 构建对话文本
        conversation_text = self._format_conversation(conversation_history)

        # Step 2: 用 LLM 提取结构化信息
        extracted = self._extract_with_llm(task, conversation_text)

        # Step 3: 构建 Experience 对象
        experience = Experience(
            task_id=task.task_id,
            task=task.description,
            architecture=task.architecture,
            workers=[s.assigned_agent for s in task.subtasks],
            execution_steps=extracted.get("execution_steps", []),
            user_preferences=UserPreferences(
                style=extracted.get("style_preference", ""),
                priority=extracted.get("priority_preference", ""),
                additional=extracted.get("additional_preference", ""),
            ),
            success_pattern=extracted.get("success_pattern", ""),
            satisfaction="满意",
            task_category=extracted.get("task_category", "generic"),
        )

        # Step 4: 存入向量库
        self._experience_store.save(experience)
        logger.info(f"Cortex 经验已存储: {experience.experience_id} | 类别: {experience.task_category}")

        return experience

    def _format_conversation(self, history: List[Dict[str, str]]) -> str:
        """将对话历史格式化为文本"""
        lines = []
        for turn in history:
            role = turn.get("role", "unknown")
            content = turn.get("content", "")
            lines.append(f"[{role}]: {content}")
        return "\n".join(lines)

    def _extract_with_llm(self, task: Task, conversation_text: str) -> Dict[str, Any]:
        """用 LLM 从对话中提取结构化信息"""
        system_prompt = """你是一个经验提炼专家。请从对话历史中提取以下信息，以 JSON 格式返回：
{
  "execution_steps": ["步骤1", "步骤2", ...],
  "style_preference": "用户的 UI/代码风格偏好",
  "priority_preference": "用户的优先级偏好（如性能优先、功能优先）",
  "additional_preference": "其他偏好",
  "success_pattern": "本次任务成功的关键模式（一句话总结）",
  "task_category": "任务类别标签（英文小写下划线，如 fullstack_blog、data_pipeline）"
}
只返回 JSON，不要其他内容。"""

        user_prompt = f"""任务描述：{task.description}
技术架构：{task.architecture}
参与 Agent：{', '.join(s.assigned_agent for s in task.subtasks)}

对话历史：
{conversation_text[:3000]}"""  # 限制长度避免超出 token

        try:
            response = self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ])
            import json
            # 清理可能的 markdown 代码块
            content = response.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            return json.loads(content)
        except Exception as e:
            logger.error(f"Cortex LLM 提取失败: {e}，使用默认值")
            return {
                "execution_steps": [s.title for s in task.subtasks],
                "style_preference": "",
                "priority_preference": "",
                "additional_preference": "",
                "success_pattern": f"完成 {task.title}",
                "task_category": "generic",
            }
