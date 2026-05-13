"""
测试 Worker Agent
负责编写测试用例、执行测试、生成测试报告
"""
import json
from typing import Any, Dict
from loguru import logger
from langchain_core.messages import HumanMessage, SystemMessage

from agents.layer2_workers.worker_base import WorkerBase
from models.task import SubTask


class TestAgent(WorkerBase):
    """
    测试 Worker。
    职责：编写单元测试/集成测试、执行测试套件、生成测试报告。
    通常在前后端 Worker 完成后执行。
    """

    def __init__(self, **kwargs):
        super().__init__(name="test-agent", **kwargs)

    def _do_work(self, subtask: SubTask) -> Dict[str, Any]:
        self._pre_action_check()
        logger.info(f"[test-agent] 开始测试工作: {subtask.description}")

        # Step 1: 生成测试代码
        plan = self._plan_tests(subtask)

        # Step 2: 写入测试文件
        files_created = []
        for file_info in plan.get("files", []):
            result = self._write_file(
                file_path=file_info["path"],
                content=file_info["content"],
                subtask=subtask,
            )
            if result["status"] == "success":
                files_created.append(file_info["path"])

        # Step 3: 执行测试
        test_results = {}
        if plan.get("run_command") and files_created:
            shell_result = self._exec_shell(
                command=plan["run_command"],
                subtask=subtask,
                timeout=120,
            )
            test_results = {
                "exit_code": shell_result.get("exit_code", -1),
                "stdout": shell_result.get("stdout", ""),
                "stderr": shell_result.get("stderr", ""),
                "passed": shell_result.get("exit_code", -1) == 0,
            }
            if test_results["passed"]:
                logger.info(f"[test-agent] 测试通过 ✅")
            else:
                logger.warning(f"[test-agent] 测试失败 ❌\n{test_results['stderr']}")

        return {
            "status": "success",
            "result": {
                "agent_name": self.name,
                "files_created": files_created,
                "test_framework": plan.get("test_framework", ""),
                "test_results": test_results,
                "summary": plan.get("summary", ""),
            },
        }

    def _plan_tests(self, subtask: SubTask) -> Dict[str, Any]:
        """用 LLM 生成测试计划"""
        world_state = self._world_model.to_dict()
        project_structure = world_state.get("project_structure", {})

        system_prompt = self._build_system_prompt(
            "你是一名专业测试工程师，负责编写和执行测试用例。"
        )

        user_prompt = f"""请根据以下子任务生成测试方案，以 JSON 格式返回：
{{
  "test_framework": "测试框架（如 pytest、jest、vitest）",
  "summary": "本次测试工作摘要",
  "run_command": "执行测试的命令（如 pytest tests/ -v）",
  "files": [
    {{
      "path": "测试文件路径（如 tests/test_api.py）",
      "content": "完整测试文件内容"
    }}
  ]
}}

子任务描述：{subtask.description}
项目结构：{json.dumps(project_structure, ensure_ascii=False)}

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
            logger.error(f"[test-agent] LLM 规划失败: {e}")
            return {"files": [], "summary": f"规划失败: {e}", "run_command": ""}
