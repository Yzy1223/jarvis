"""
后端 Worker Agent
负责 API 开发、业务逻辑实现、数据库交互
"""
import json
from typing import Any, Dict
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from agents.layer2_workers.worker_base import WorkerBase
from models.task import SubTask


class BackendAgent(WorkerBase):
    """
    后端 Worker。
    职责：开发 API 接口、实现业务逻辑、与数据库交互。
    """

    def __init__(self, **kwargs):
        super().__init__(name="backend-dev", **kwargs)

    def _do_work(self, subtask: SubTask) -> Dict[str, Any]:
        self._pre_action_check()
        logger.info(f"[backend-dev] 开始后端开发: {subtask.description}")

        # Step 1: 用 LLM 生成后端代码方案
        plan = self._plan_backend(subtask)

        # Step 2: 写入文件
        files_created = []
        for file_info in plan.get("files", []):
            result = self._write_file(
                file_path=file_info["path"],
                content=file_info["content"],
                subtask=subtask,
            )
            if result["status"] == "success":
                files_created.append(file_info["path"])
                logger.info(f"[backend-dev] 已创建: {file_info['path']}")

        # Step 3: 安装依赖
        if plan.get("install_command"):
            shell_result = self._exec_shell(
                command=plan["install_command"],
                subtask=subtask,
                timeout=120,
            )
            if shell_result["status"] != "success":
                logger.warning(f"[backend-dev] 依赖安装失败: {shell_result.get('stderr')}")

        # Step 4: 更新 World Model 依赖关系
        if plan.get("api_endpoints"):
            self._world_model.add_dependency(
                module="backend-api",
                depends_on=plan.get("depends_on", []),
            )

        return {
            "status": "success",
            "result": {
                "agent_name": self.name,
                "files_created": files_created,
                "framework": plan.get("framework", ""),
                "api_endpoints": plan.get("api_endpoints", []),
                "summary": plan.get("summary", ""),
            },
        }

    def _plan_backend(self, subtask: SubTask) -> Dict[str, Any]:
        """用 LLM 生成后端代码计划"""
        world_state = self._world_model.to_dict()
        db_deps = [d for d in world_state.get("dependencies", []) if "database" in d.get("module", "").lower()]

        system_prompt = self._build_system_prompt(
            "你是一名专业后端工程师，负责实现 API 接口和业务逻辑。"
        )

        user_prompt = f"""请根据以下子任务生成后端代码，以 JSON 格式返回：
{{
  "framework": "使用的框架（如 FastAPI、Flask、Express）",
  "summary": "本次后端工作摘要",
  "install_command": "依赖安装命令（如 pip install -r requirements.txt）",
  "api_endpoints": ["GET /api/users", "POST /api/posts"],
  "depends_on": ["database", "auth-service"],
  "files": [
    {{
      "path": "相对路径（如 backend/app/main.py）",
      "content": "完整文件内容"
    }}
  ]
}}

子任务描述：{subtask.description}
数据库依赖：{json.dumps(db_deps, ensure_ascii=False)}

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
            logger.error(f"[backend-dev] LLM 规划失败: {e}")
            return {"files": [], "summary": f"规划失败: {e}", "install_command": ""}
