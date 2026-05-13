"""
前端 Worker Agent
负责前端页面搭建、组件开发、样式实现
"""
import json
from typing import Any, Dict
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from agents.layer2_workers.worker_base import WorkerBase
from models.task import SubTask


class FrontendAgent(WorkerBase):
    """
    前端 Worker。
    职责：搭建前端页面、实现 UI 组件、处理前后端联调。
    """

    def __init__(self, **kwargs):
        super().__init__(name="frontend-dev", **kwargs)

    def _do_work(self, subtask: SubTask) -> Dict[str, Any]:
        self._pre_action_check()
        logger.info(f"[frontend-dev] 开始前端开发: {subtask.description}")

        # Step 1: 用 LLM 生成前端代码方案
        plan = self._plan_frontend(subtask)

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
                logger.info(f"[frontend-dev] 已创建: {file_info['path']}")
            else:
                logger.error(f"[frontend-dev] 文件创建失败: {file_info['path']} | {result.get('error')}")

        # Step 3: 安装依赖（如有）
        if plan.get("install_command"):
            shell_result = self._exec_shell(
                command=plan["install_command"],
                subtask=subtask,
                timeout=120,
            )
            if shell_result["status"] != "success":
                logger.warning(f"[frontend-dev] 依赖安装失败: {shell_result.get('stderr')}")

        return {
            "status": "success",
            "result": {
                "agent_name": self.name,
                "files_created": files_created,
                "framework": plan.get("framework", ""),
                "summary": plan.get("summary", ""),
            },
        }

    def _plan_frontend(self, subtask: SubTask) -> Dict[str, Any]:
        """用 LLM 生成前端代码计划"""
        world_state = self._world_model.to_dict()
        user_prefs = world_state.get("user_preferences", {})

        system_prompt = self._build_system_prompt(
            "你是一名专业前端工程师，负责实现用户界面和前端逻辑。"
        )

        user_prompt = f"""请根据以下子任务生成前端代码，以 JSON 格式返回：
{{
  "framework": "使用的框架（如 Next.js、React、Vue）",
  "summary": "本次前端工作摘要",
  "install_command": "依赖安装命令（如 npm install，没有则为空字符串）",
  "files": [
    {{
      "path": "相对路径（如 frontend/src/pages/index.tsx）",
      "content": "完整文件内容"
    }}
  ]
}}

子任务描述：{subtask.description}
用户偏好：{json.dumps(user_prefs, ensure_ascii=False)}
World Model 依赖关系：{json.dumps(world_state.get('dependencies', []), ensure_ascii=False)}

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
            logger.error(f"[frontend-dev] LLM 规划失败: {e}")
            return {"files": [], "summary": f"规划失败: {e}", "install_command": ""}
