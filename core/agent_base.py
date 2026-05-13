"""
Agent 基类：所有 Agent 的公共接口与行为约束
每个 Agent 执行前必须：
1. 读取 agent.md 缓存中的行为规范
2. 读取并刷新 World Model
3. 检查相关模块依赖与影响范围
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from loguru import logger

from config.settings import settings
from core.agent_md_cache import AgentMdCache
from core.world_model import WorldModel


class AgentBase(ABC):
    """
    所有 Agent 的基类。
    强制遵守 agent.md 规范，执行前必须读取 WorldModel。
    """

    def __init__(self, name: str):
        self.name = name
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            temperature=0.2,
        )
        self._cache = AgentMdCache()
        self._world_model = WorldModel()
        logger.info(f"Agent [{self.name}] 初始化完成")

    def _pre_action_check(self) -> Dict[str, Any]:
        """
        执行任何动作前的强制检查：
        1. 获取最新行为规范
        2. 刷新 World Model
        返回当前规则快照，供子类使用
        """
        rules = self._cache.get_rules()
        self._world_model.refresh()
        logger.debug(f"Agent [{self.name}] 完成 pre_action_check")
        return rules

    def _build_system_prompt(self, role_description: str) -> str:
        """
        构建包含 agent.md 规范的系统提示词
        """
        rules = self._cache.get_rules()
        safety_rule = rules.get("safety", "")
        output_rule = rules.get("output_format", "")
        world_state = self._world_model.to_json()

        return f"""你是 J.A.R.V.I.S. 系统中的 {self.name} Agent。

## 你的职责
{role_description}

## 行为规范（必须遵守）
安全规则：{safety_rule}
输出规范：{output_rule}

## 当前系统世界状态
{world_state}

请严格按照规范执行任务，输出结构化结果。"""

    @abstractmethod
    def run(self, input_data: Any) -> Any:
        """子类实现具体执行逻辑"""
        pass

    def __repr__(self) -> str:
        return f"<Agent name={self.name}>"
