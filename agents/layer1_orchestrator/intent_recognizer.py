"""
意图识别器 - 理解用户原始需求的完整目标、范围与限制
"""
import json
from typing import Any, Dict
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from core.agent_base import AgentBase


class IntentRecognizer(AgentBase):
    """
    意图识别器。
    将用户的自然语言输入解析为结构化的任务意图。
    """

    def __init__(self):
        super().__init__(name="IntentRecognizer")

    def run(self, input_data: Any) -> Any:
        if isinstance(input_data, str):
            return self.recognize(input_data)
        return {}

    def recognize(self, user_input: str) -> Dict[str, Any]:
        """
        解析用户输入，返回结构化意图。
        """
        self._pre_action_check()

        system_prompt = """你是一个需求分析专家。请将用户输入解析为结构化意图，以 JSON 格式返回：
{
  "task_title": "任务标题（简短）",
  "task_description": "完整任务描述",
  "task_category": "任务类别（如 fullstack_web、data_pipeline、cli_tool、api_service）",
  "scope": ["功能点1", "功能点2"],
  "constraints": ["约束条件1", "约束条件2"],
  "user_preferences": {
    "style": "UI/代码风格偏好",
    "priority": "优先级偏好（性能/功能/简洁）",
    "additional": "其他偏好"
  },
  "requires_workers": ["frontend", "backend", "database", "test"],
  "complexity": "low|medium|high"
}
只返回 JSON，不要其他内容。"""

        try:
            response = self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"用户输入：{user_input}"),
            ])
            content = response.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            intent = json.loads(content)
            logger.info(f"意图识别完成: {intent.get('task_title')} | 类别: {intent.get('task_category')}")
            return intent
        except Exception as e:
            logger.error(f"意图识别失败: {e}")
            return {
                "task_title": "未知任务",
                "task_description": user_input,
                "task_category": "generic",
                "scope": [],
                "constraints": [],
                "user_preferences": {"style": "", "priority": "", "additional": ""},
                "requires_workers": ["backend"],
                "complexity": "medium",
            }
