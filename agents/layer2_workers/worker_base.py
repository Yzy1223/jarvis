"""
Worker 基类 - 所有执行 Agent 的公共接口
"""
from typing import Any, Dict, Optional
from pathlib import Path
from loguru import logger

from core.agent_base import AgentBase
from protocols.a2a import A2AMessage, A2ABus, MessageType, get_bus
from protocols.mcp import MCPContext, MCPToolCall
from models.task import SubTask, TaskStatus
from tools import ShellExecTool, FileWriteTool, FileReadTool, BrowserActionTool


class WorkerBase(AgentBase):
    """
    Worker 基类（第二层）。
    所有专业 Worker（前端、后端、数据库等）继承此类。
    提供：
    - 工具调用封装（shell、文件、浏览器）
    - A2A 消息收发
    - 子任务执行模板方法
    """

    def __init__(self, name: str, project_root: Optional[Path] = None):
        super().__init__(name=name)
        self._bus: A2ABus = get_bus()
        self._project_root = project_root or Path.cwd()

        # 初始化工具
        self._shell = ShellExecTool(self._project_root)
        self._file_write = FileWriteTool(self._project_root)
        self._file_read = FileReadTool(self._project_root)
        self._browser = BrowserActionTool()

    def run(self, input_data: Any) -> Any:
        """
        Worker 入口。
        input_data 应为 SubTask 对象。
        """
        if isinstance(input_data, SubTask):
            return self.execute_subtask(input_data)
        return {"status": "error", "message": f"{self.name} 只接受 SubTask 输入"}

    def execute_subtask(self, subtask: SubTask) -> Dict[str, Any]:
        """
        执行子任务的模板方法。
        子类重写 _do_work() 实现具体逻辑。
        """
        self._pre_action_check()
        logger.info(f"[{self.name}] 开始执行子任务: {subtask.title}")

        # 检查是否有 RETRY_REQUEST 消息
        retry_msg = self._check_retry_request()
        if retry_msg:
            logger.warning(f"[{self.name}] 收到重试请求: {retry_msg.payload.get('errors')}")

        try:
            # 子类实现具体工作
            result = self._do_work(subtask)

            # 发送 TASK_RESULT 消息给 Inspector
            self._send_result(subtask, result)

            return result

        except Exception as e:
            error_msg = f"执行失败: {str(e)}"
            logger.error(f"[{self.name}] {error_msg}")

            # 发送 ERROR_REPORT
            self._send_error(subtask, error_msg)

            return {"status": "failed", "error": error_msg}

    def _do_work(self, subtask: SubTask) -> Dict[str, Any]:
        """
        子类必须实现此方法，返回执行结果。
        返回格式: {"status": "success"|"failed", "result": Any, ...}
        """
        raise NotImplementedError(f"{self.name} 必须实现 _do_work() 方法")

    # ── 工具调用封装 ──────────────────────────────────────────
    def _exec_shell(
        self,
        command: str,
        subtask: SubTask,
        cwd: Optional[str] = None,
        timeout: int = 60,
    ) -> Dict[str, Any]:
        """执行 shell 命令"""
        context = self._make_context(subtask)
        return self._shell.execute(command, context, cwd, timeout)

    def _write_file(
        self,
        file_path: str,
        content: str,
        subtask: SubTask,
    ) -> Dict[str, Any]:
        """写入文件"""
        context = self._make_context(subtask)
        return self._file_write.write(file_path, content, context)

    def _read_file(
        self,
        file_path: str,
        subtask: SubTask,
    ) -> Dict[str, Any]:
        """读取文件"""
        context = self._make_context(subtask)
        return self._file_read.read(file_path, context)

    def _list_dir(
        self,
        dir_path: str,
        subtask: SubTask,
    ) -> Dict[str, Any]:
        """列出目录"""
        context = self._make_context(subtask)
        return self._file_read.list_dir(dir_path, context)

    def _screenshot(
        self,
        url: str,
        subtask: SubTask,
        output_path: str = "screenshot.png",
    ) -> Dict[str, Any]:
        """截图"""
        context = self._make_context(subtask)
        return self._browser.screenshot(url, context, output_path)

    def _get_page_text(
        self,
        url: str,
        subtask: SubTask,
    ) -> Dict[str, Any]:
        """获取页面文本"""
        context = self._make_context(subtask)
        return self._browser.get_page_text(url, context)

    # ── A2A 消息收发 ──────────────────────────────────────────
    def _send_result(self, subtask: SubTask, result: Dict[str, Any]) -> None:
        """发送 TASK_RESULT 给 Inspector"""
        msg = A2AMessage(
            sender=self.name,
            receiver="Inspector",
            message_type=MessageType.TASK_RESULT,
            payload={
                "subtask_id": subtask.task_id,
                "status": result.get("status", "success"),
                "result": result,
                "agent_name": self.name,
            },
            task_id=subtask.task_id,
        )
        self._bus.publish(msg)
        logger.info(f"[{self.name}] 已提交结果给 Inspector")

    def _send_error(self, subtask: SubTask, error: str) -> None:
        """发送 ERROR_REPORT 给 Inspector"""
        msg = A2AMessage(
            sender=self.name,
            receiver="Inspector",
            message_type=MessageType.ERROR_REPORT,
            payload={
                "subtask_id": subtask.task_id,
                "error": error,
                "agent_name": self.name,
            },
            task_id=subtask.task_id,
        )
        self._bus.publish(msg)

    def _check_retry_request(self) -> Optional[A2AMessage]:
        """检查是否有 Inspector 发来的重试请求"""
        messages = self._bus.consume(self.name)
        for msg in messages:
            if msg.message_type == MessageType.RETRY_REQUEST:
                return msg
        return None

    # ── 辅助方法 ──────────────────────────────────────────────
    def _make_context(self, subtask: SubTask) -> MCPContext:
        """构建 MCP 上下文"""
        from protocols.mcp import MCPContext
        return MCPContext(
            session_id="default_session",  # TODO: 从 Orchestrator 传入
            agent_name=self.name,
            task_id=subtask.task_id,
        )
