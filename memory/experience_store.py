"""
经验库管理 - 存储、检索、更新经验摘要
Cortex 写入，Orchestrator 检索，Skill Forge 监控使用次数
"""
from typing import Any, Dict, List, Optional
from loguru import logger

from config.settings import settings
from models.experience import Experience
from memory.vector_store import VectorStore


COLLECTION_NAME = "experiences"


class ExperienceStore:
    """
    经验库。
    - Cortex 在用户满意后调用 save() 存入经验
    - Orchestrator 在规划新任务时调用 search() 检索相关经验
    - 每次检索并实际使用后调用 record_usage() 记录使用次数
    - Skill Forge 调用 get_ready_for_skill_forge() 获取达到阈值的经验
    """

    def __init__(self):
        self._store = VectorStore(COLLECTION_NAME)

    def save(self, experience: Experience) -> None:
        """保存一条经验到向量库"""
        self._store.add(
            doc_id=experience.experience_id,
            text=experience.to_text(),
            metadata={
                "experience_id": experience.experience_id,
                "task_id": experience.task_id,
                "task_category": experience.task_category,
                "architecture": experience.architecture,
                "use_count": experience.use_count,
                "satisfaction": experience.satisfaction,
                "created_at": experience.created_at,
                # 序列化复杂字段为字符串
                "workers": ",".join(experience.workers),
                "success_pattern": experience.success_pattern,
            },
        )
        logger.info(f"经验已存入: {experience.experience_id} | 类别: {experience.task_category}")

    def search(
        self,
        query: str,
        top_k: int = 3,
        task_category: Optional[str] = None,
    ) -> List[Experience]:
        """
        检索相关经验。
        query: 当前任务描述
        task_category: 可选，按类别过滤
        """
        where = {"task_category": task_category} if task_category else None
        hits = self._store.search(query=query, top_k=top_k, where=where)

        experiences = []
        for hit in hits:
            exp = self._metadata_to_experience(hit["id"], hit["metadata"], hit["document"])
            if exp:
                experiences.append(exp)

        logger.info(f"经验检索: query='{query[:30]}...' 命中 {len(experiences)} 条")
        return experiences

    def record_usage(self, experience_id: str) -> int:
        """
        记录经验被使用一次，返回最新使用次数。
        Orchestrator 实际采用某条经验时调用。
        """
        existing = self._store.get(experience_id)
        if not existing:
            logger.warning(f"经验不存在: {experience_id}")
            return 0

        current_count = existing["metadata"].get("use_count", 0)
        new_count = current_count + 1
        self._store.update_metadata(experience_id, {"use_count": new_count})
        logger.info(f"经验使用次数更新: {experience_id} → {new_count}")
        return new_count

    def get_ready_for_skill_forge(self) -> List[Dict[str, Any]]:
        """
        返回使用次数 >= 阈值 且尚未提炼为 Skill 的经验。
        Skill Forge 定期调用此方法检查。
        """
        threshold = settings.skill_forge_threshold
        # Chroma 不支持数值比较过滤，改为全量扫描
        all_hits = self._store.search(query="任务经验", top_k=100)
        ready = [
            hit for hit in all_hits
            if hit["metadata"].get("use_count", 0) >= threshold
            and not hit["metadata"].get("skill_forged", False)
        ]
        logger.info(f"待提炼经验: {len(ready)} 条（阈值={threshold}）")
        return ready

    def mark_skill_forged(self, experience_id: str, skill_id: str) -> None:
        """标记经验已被提炼为 Skill"""
        self._store.update_metadata(
            experience_id,
            {"skill_forged": True, "skill_id": skill_id},
        )

    def get_by_id(self, experience_id: str) -> Optional[Experience]:
        result = self._store.get(experience_id)
        if result:
            return self._metadata_to_experience(
                result["id"], result["metadata"], result["document"]
            )
        return None

    def _metadata_to_experience(
        self,
        exp_id: str,
        metadata: Dict[str, Any],
        document: str,
    ) -> Optional[Experience]:
        """从 metadata 重建 Experience 对象（轻量版，不含完整步骤）"""
        try:
            from models.experience import UserPreferences
            exp = Experience(
                experience_id=exp_id,
                task_id=metadata.get("task_id", ""),
                task=document.split("\n")[0].replace("任务：", ""),
                architecture=metadata.get("architecture", ""),
                workers=metadata.get("workers", "").split(",") if metadata.get("workers") else [],
                task_category=metadata.get("task_category", ""),
                success_pattern=metadata.get("success_pattern", ""),
                satisfaction=metadata.get("satisfaction", "满意"),
                use_count=metadata.get("use_count", 0),
                created_at=metadata.get("created_at", ""),
            )
            return exp
        except Exception as e:
            logger.error(f"重建 Experience 失败: {e}")
            return None
