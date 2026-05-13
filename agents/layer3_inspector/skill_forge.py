"""
Skill Forge - 技能孵化器
跟踪经验使用次数，达到阈值后自动提炼为可复用 Skill
"""
import json
from typing import Any, Dict, List, Optional
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from core.agent_base import AgentBase
from models.skill import Skill
from models.experience import Experience
from memory.experience_store import ExperienceStore
from memory.skill_store import SkillStore
from config.settings import settings


class SkillForge(AgentBase):
    """
    技能孵化器（第三层 c）。
    职责：
    - 监控经验使用次数
    - 当某条经验被使用 ≥ threshold 次时，自动触发提炼
    - 横向对比多次使用上下文，提炼通用 Skill
    - 存入技能库供 Orchestrator 直接调用
    """

    def __init__(self):
        super().__init__(name="SkillForge")
        self._experience_store = ExperienceStore()
        self._skill_store = SkillStore()
        self._threshold = settings.skill_forge_threshold

    def run(self, input_data: Any) -> Any:
        """手动触发检查，通常由定时任务或 Cortex 调用"""
        return self.check_and_forge()

    def check_and_forge(self) -> List[Skill]:
        """
        检查所有达到阈值的经验，批量提炼为 Skill。
        返回本次新提炼的 Skill 列表。
        """
        self._pre_action_check()
        ready_experiences = self._experience_store.get_ready_for_skill_forge()

        if not ready_experiences:
            logger.info("SkillForge: 暂无需要提炼的经验")
            return []

        new_skills = []
        for exp_hit in ready_experiences:
            exp_id = exp_hit["id"]
            exp_category = exp_hit["metadata"].get("task_category", "generic")

            # 检查该类别是否已有 Skill
            existing = self._skill_store.search(
                query=exp_hit["document"],
                top_k=1,
                task_category=exp_category,
            )
            if existing and existing[0].task_category == exp_category:
                # 已有同类 Skill，更新而非新建
                logger.info(f"SkillForge: 同类 Skill 已存在，跳过: {exp_category}")
                self._experience_store.mark_skill_forged(exp_id, existing[0].skill_id)
                continue

            skill = self._forge_skill(exp_hit)
            if skill:
                self._skill_store.save(skill)
                self._experience_store.mark_skill_forged(exp_id, skill.skill_id)
                new_skills.append(skill)
                logger.info(f"SkillForge 新技能提炼完成: [{skill.skill_id}] {skill.name}")

        return new_skills

    def record_experience_usage(self, experience_id: str) -> bool:
        """
        记录经验被使用一次。
        返回 True 表示达到阈值，已触发提炼。
        """
        count = self._experience_store.record_usage(experience_id)
        logger.info(f"SkillForge: 经验 {experience_id} 使用次数 → {count}")

        if count >= self._threshold:
            logger.info(f"SkillForge: 经验 {experience_id} 达到阈值 {self._threshold}，触发提炼")
            self.check_and_forge()
            return True
        return False

    def _forge_skill(self, exp_hit: Dict[str, Any]) -> Optional[Skill]:
        """用 LLM 从经验中提炼 Skill"""
        system_prompt = """你是一个技能提炼专家。请从以下经验中提炼出一个可复用的技能定义，以 JSON 格式返回：
{
  "name": "技能名称（英文小写下划线，如 create_personal_blog）",
  "description": "技能描述（中文，50字以内）",
  "execution_steps": ["通用步骤1", "通用步骤2", ...],
  "decision_logic": "关键决策逻辑（中文）",
  "pitfalls": ["避坑原则1", "避坑原则2"],
  "recommended_architecture": "推荐技术架构",
  "prompt_template": "给 Orchestrator 用的 Prompt 模板（包含 {task_description} 占位符）"
}
只返回 JSON，不要其他内容。"""

        user_prompt = f"""经验内容：
{exp_hit['document']}

任务类别：{exp_hit['metadata'].get('task_category', 'generic')}
成功模式：{exp_hit['metadata'].get('success_pattern', '')}
使用次数：{exp_hit['metadata'].get('use_count', 0)}"""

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

            data = json.loads(content)
            return Skill(
                name=data.get("name", "unnamed_skill"),
                description=data.get("description", ""),
                task_category=exp_hit["metadata"].get("task_category", "generic"),
                source_experience_ids=[exp_hit["id"]],
                prompt_template=data.get("prompt_template", ""),
                execution_steps=data.get("execution_steps", []),
                decision_logic=data.get("decision_logic", ""),
                pitfalls=data.get("pitfalls", []),
                recommended_architecture=data.get("recommended_architecture", ""),
            )
        except Exception as e:
            logger.error(f"SkillForge LLM 提炼失败: {e}")
            return None
