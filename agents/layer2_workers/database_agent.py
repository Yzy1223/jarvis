"""
数据库 Worker Agent
负责数据模型设计、迁移脚本生成、Schema 管理
"""
import json
from typing import Any, Dict
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from agents.layer2_workers.worker_base import WorkerBase
from models.task import SubTask


class DatabaseAgent(WorkerBase):
    """
    数据库 Worker。
    职责：设计数据模型、生成迁移脚本、维护 Schema。
    通常是第一个执行的 Worker（后端和前端依赖它的 Schema）。
    """

    def __init__(self, **kwargs):
        super().__init__(name="db-modeler", **kwargs)

    def _do_work(self, subtask: SubTask) -> Dict[str, Any]:
        self._pre_action_check()
        logger.info(f"[db-modeler] 开始数据库设计: {subtask.description}")

        # Step 1: 用 LLM 生成数据模型方案
        plan = self._plan_database(subtask)

        # Step 2: 写入 Schema 和迁移文件
        files_created = []
        for file_info in plan.get("files", []):
            result = self._write_file(
                file_path=file_info["path"],
                content=file_info["content"],
                subtask=subtask,
            )
            if result["status"] == "success":
                files_created.append(file_info["path"])
                logger.info(f"[db-modeler] 已创建: {file_info['path']}")

        # Step 3: 更新 World Model - 数据库 Schema 变更
        if plan.get("models"):
            self._world_model.update_project_structure({
                **self._world_model.get_project_structure(),
                "database": {
                    "models": plan.get("models", []),
                    "db_type": plan.get("db_type", ""),
                }
            })
            # 记录依赖关系：后端依赖数据库
            self._world_model.add_dependency(
                module="backend-api",
                depends_on=["database"],
            )
            self._world_model.update_service_status("database", "schema_ready")

        return {
            "status": "success",
            "result": {
                "agent_name": self.name,
                "files_created": files_created,
                "db_type": plan.get("db_type", ""),
                "models": plan.get("models", []),
                "summary": plan.get("summary", ""),
            },
        }

    def _plan_database(self, subtask: SubTask) -> Dict[str, Any]:
        """用 LLM 生成数据库设计方案"""
        world_state = self._world_model.to_dict()
        user_prefs = world_state.get("user_preferences", {})

        system_prompt = self._build_system_prompt(
            "你是一名专业数据库架构师，负责设计数据模型和迁移脚本。"
        )

        user_prompt = f"""请根据以下子任务生成数据库设计方案，以 JSON 格式返回：
{{
  "db_type": "数据库类型（如 PostgreSQL、MySQL、SQLite）",
  "summary": "本次数据库设计摘要",
  "models": ["User", "Post", "Comment"],
  "files": [
    {{
      "path": "相对路径（如 database/models.py 或 database/migrations/001_init.sql）",
      "content": "完整文件内容"
    }}
  ]
}}

子任务描述：{subtask.description}
用户偏好：{json.dumps(user_prefs, ensure_ascii=False)}

注意：
- 优先生成 ORM 模型文件（如 SQLAlchemy models）
- 同时生成对应的迁移脚本
- 字段命名保持一致，避免前后端对齐问题

只返回 JSON，不要其他内容。"""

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
            logger.error(f"[db-modeler] LLM 规划失败: {e}")
            return {"files": [], "summary": f"规划失败: {e}", "models": []}
