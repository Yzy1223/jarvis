"""
技能库管理 - 存储、检索可复用 Skill
Skill Forge 写入，Orchestrator 检索调用
"""
import json
from typing import Any, Dict, List, Optional
from loguru import logger

from models.skill import Skill
from memory.vector_store import VectorStore


COLLECTION_NAME = "skills"


class SkillStore:
    """
    技能库。
    - Skill Forge 提炼后调用 save() 存入
    - Orchestrator 规划任务时调用 search() 检索可用技能
    - 技能被调用后调用 record_usage() 更新统计
    """

    def __init__(self):
        self._store = VectorStore(COLLECTION_NAME)

    def save(self, skill: Skill) -> None:
        """保存技能到向量库"""
        self._store.add(
            doc_id=skill.skill_id,
            text=skill.to_text(),
            metadata={
                "skill_id": skill.skill_id,
                "name": skill.name,
                "description": skill.description,
                "task_category": skill.task_category,
                "recommended_architecture": skill.recommended_architecture,
                "use_count": skill.use_count,
                "success_rate": skill.success_rate,
                "source_experience_ids": json.dumps(skill.source_experience_ids),
                "created_at": skill.created_at,
                "updated_at": skill.updated_at,
            },
        )
        logger.info(f"技能已存入: [{skill.skill_id}] {skill.name}")

    def search(
        self,
        query: str,
        top_k: int = 3,
        task_category: Optional[str] = None,
    ) -> List[Skill]:
        """检索相关技能"""
        where = {"task_category": task_category} if task_category else None
        hits = self._store.search(query=query, top_k=top_k, where=where)

        skills = []
        for hit in hits:
            skill = self._metadata_to_skill(hit["id"], hit["metadata"])
            if skill:
                skills.append(skill)

        logger.info(f"技能检索: query='{query[:30]}' 命中 {len(skills)} 条")
        return skills

    def get_by_name(self, name: str) -> Optional[Skill]:
        """按技能名称精确查找"""
        hits = self._store.search(query=name, top_k=10)
        for hit in hits:
            if hit["metadata"].get("name") == name:
                return self._metadata_to_skill(hit["id"], hit["metadata"])
        return None

    def get_by_id(self, skill_id: str) -> Optional[Skill]:
        result = self._store.get(skill_id)
        if result:
            return self._metadata_to_skill(result["id"], result["metadata"])
        return None

    def record_usage(self, skill_id: str, success: bool = True) -> None:
        """记录技能被使用一次"""
        existing = self._store.get(skill_id)
        if not existing:
            return
        meta = existing["metadata"]
        use_count = meta.get("use_count", 0) + 1
        old_rate = meta.get("success_rate", 1.0)
        new_rate = (old_rate * (use_count - 1) + (1.0 if success else 0.0)) / use_count
        self._store.update_metadata(
            skill_id,
            {"use_count": use_count, "success_rate": round(new_rate, 4)},
        )
        logger.info(f"技能使用记录: {skill_id} | 成功={success} | 成功率={new_rate:.2%}")

    def list_all(self) -> List[Skill]:
        """列出所有技能（用于 Orchestrator 展示）"""
        hits = self._store.search(query="技能", top_k=50)
        return [
            s for s in (self._metadata_to_skill(h["id"], h["metadata"]) for h in hits)
            if s is not None
        ]

    def _metadata_to_skill(
        self, skill_id: str, metadata: Dict[str, Any]
    ) -> Optional[Skill]:
        try:
            source_ids = json.loads(metadata.get("source_experience_ids", "[]"))
            return Skill(
                skill_id=skill_id,
                name=metadata.get("name", ""),
                description=metadata.get("description", ""),
                task_category=metadata.get("task_category", ""),
                recommended_architecture=metadata.get("recommended_architecture", ""),
                use_count=metadata.get("use_count", 0),
                success_rate=metadata.get("success_rate", 1.0),
                source_experience_ids=source_ids,
                created_at=metadata.get("created_at", ""),
                updated_at=metadata.get("updated_at", ""),
            )
        except Exception as e:
            logger.error(f"重建 Skill 失败: {e}")
            return None
