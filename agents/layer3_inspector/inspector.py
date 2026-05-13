"""
Inspector - 协议校验 Agent
实时拦截所有 Worker 的输入/输出，校验 A2A 和 MCP 规范
不合规则退回源节点修正，全部合规后整合结果并询问用户满意度
"""
from typing import Any, Dict, List, Optional, Tuple
from loguru import logger

from core.agent_base import AgentBase
from protocols.a2a import A2AMessage, A2ABus, MessageType, A2AValidationError, get_bus
from protocols.mcp import MCPToolCall, MCPCallLog, MCPValidationError
from models.task import Task, SubTask, TaskStatus
from config.settings import settings


class ValidationResult:
    def __init__(self, passed: bool, errors: List[str] = None, source_agent: str = ""):
        self.passed = passed
        self.errors = errors or []
        self.source_agent = source_agent

    def __repr__(self):
        return f"<ValidationResult passed={self.passed} errors={self.errors}>"


class Inspector(AgentBase):
    """
    协议校验 Agent（第三层 a）。
    职责：
    - 校验所有 Worker 的 A2A 消息格式
    - 校验所有工具调用的 MCP 规范
    - 不合规 → 生成错误报告 → 退回源 Worker 修正
    - 全部合规 → 整合最终结果 → 触发满意度评价
    """

    def __init__(self):
        super().__init__(name="Inspector")
        self._bus: A2ABus = get_bus()
        self._mcp_log: MCPCallLog = MCPCallLog()
        self._max_retries: int = settings.inspector_max_retries
        # 记录每个 subtask 的重试次数
        self._retry_counts: Dict[str, int] = {}

    def run(self, input_data: Any) -> Any:
        """入口：校验一条 A2A 消息"""
        if isinstance(input_data, A2AMessage):
            return self.validate_message(input_data)
        return {"status": "error", "message": "Inspector 只接受 A2AMessage 输入"}

    # ── A2A 消息校验 ──────────────────────────────────────────
    def validate_message(self, message: A2AMessage) -> ValidationResult:
        """校验单条 A2A 消息"""
        self._pre_action_check()
        errors = []

        try:
            message.validate()
        except A2AValidationError as e:
            errors.append(f"A2A 格式错误: {str(e)}")

        # 额外业务规则校验
        if message.message_type == MessageType.TASK_RESULT:
            payload_errors = self._validate_task_result_payload(message.payload)
            errors.extend(payload_errors)

        if errors:
            self._handle_violation(message, errors)
            return ValidationResult(passed=False, errors=errors, source_agent=message.sender)

        logger.info(f"Inspector 校验通过: [{message.message_type}] {message.sender} → {message.receiver}")
        return ValidationResult(passed=True, source_agent=message.sender)

    def validate_mcp_call(self, call: MCPToolCall) -> ValidationResult:
        """校验单次 MCP 工具调用"""
        self._pre_action_check()
        errors = []

        try:
            call.validate()
        except MCPValidationError as e:
            errors.append(f"MCP 格式错误: {str(e)}")

        if errors:
            logger.warning(f"Inspector MCP 校验失败: {call.tool_name} | {errors}")
            return ValidationResult(passed=False, errors=errors, source_agent=call.context.agent_name)

        return ValidationResult(passed=True, source_agent=call.context.agent_name)

    # ── 批量校验任务所有子任务结果 ────────────────────────────
    def validate_task(self, task: Task) -> Tuple[bool, List[str]]:
        """
        校验整个任务的所有子任务结果。
        返回 (all_passed, error_list)
        """
        self._pre_action_check()
        all_errors = []

        for subtask in task.subtasks:
            if subtask.status != TaskStatus.COMPLETED:
                all_errors.append(f"子任务未完成: {subtask.title} (状态={subtask.status})")
                continue

            if not subtask.result:
                all_errors.append(f"子任务无结果: {subtask.title}")
                continue

            # 校验结果格式
            result_errors = self._validate_result_format(subtask)
            all_errors.extend(result_errors)

        passed = len(all_errors) == 0
        if passed:
            logger.info(f"Inspector 任务整体校验通过: {task.task_id}")
        else:
            logger.warning(f"Inspector 任务校验失败: {len(all_errors)} 个问题")

        return passed, all_errors

    def integrate_results(self, task: Task) -> Dict[str, Any]:
        """
        整合所有子任务结果，生成最终交付物摘要。
        校验全部通过后调用。
        """
        self._pre_action_check()
        integrated = {
            "task_id": task.task_id,
            "title": task.title,
            "architecture": task.architecture,
            "deliverables": [],
            "summary": "",
        }

        for subtask in task.subtasks:
            if subtask.result:
                integrated["deliverables"].append({
                    "agent": subtask.assigned_agent,
                    "type": subtask.task_type.value,
                    "result": subtask.result,
                })

        # 用 LLM 生成整合摘要
        deliverables_text = "\n".join(
            f"- {d['agent']}: {d['type']}" for d in integrated["deliverables"]
        )
        prompt = f"""请为以下任务生成一份简洁的交付物摘要（中文，100字以内）：
任务：{task.title}
架构：{task.architecture}
完成的模块：
{deliverables_text}"""

        from langchain_core.messages import HumanMessage
        response = self.llm.invoke([HumanMessage(content=prompt)])
        integrated["summary"] = response.content

        logger.info(f"Inspector 已整合任务结果: {task.task_id}")
        return integrated

    def ask_satisfaction(self, task: Task) -> str:
        """生成满意度询问消息"""
        return (
            f"✅ 任务「{task.title}」已完成！\n\n"
            f"架构：{task.architecture}\n"
            f"完成模块：{', '.join(s.assigned_agent for s in task.subtasks)}\n\n"
            f"请问您对本次结果满意吗？（满意 / 不满意）"
        )

    # ── 内部方法 ──────────────────────────────────────────────
    def _validate_task_result_payload(self, payload: Dict[str, Any]) -> List[str]:
        """校验 TASK_RESULT 消息的 payload 字段完整性"""
        errors = []
        required = {"status", "result", "agent_name"}
        missing = required - set(payload.keys())
        if missing:
            errors.append(f"TASK_RESULT payload 缺少字段: {missing}")
        return errors

    def _validate_result_format(self, subtask: SubTask) -> List[str]:
        """校验子任务结果格式"""
        errors = []
        result = subtask.result or {}
        if "status" not in result:
            errors.append(f"[{subtask.assigned_agent}] 结果缺少 status 字段")
        if result.get("status") == "failed" and "error" not in result:
            errors.append(f"[{subtask.assigned_agent}] 失败结果缺少 error 字段")
        return errors

    def _handle_violation(self, message: A2AMessage, errors: List[str]) -> None:
        """处理违规：生成错误报告并退回源 Worker"""
        subtask_id = message.payload.get("subtask_id", "unknown")
        retry_count = self._retry_counts.get(subtask_id, 0)

        if retry_count >= self._max_retries:
            logger.error(
                f"Inspector: [{message.sender}] 超过最大重试次数 {self._max_retries}，"
                f"任务终止: {subtask_id}"
            )
            return

        self._retry_counts[subtask_id] = retry_count + 1

        # 发送 RETRY_REQUEST 回源 Worker
        retry_msg = A2AMessage(
            sender="Inspector",
            receiver=message.sender,
            message_type=MessageType.RETRY_REQUEST,
            payload={
                "original_message_id": message.message_id,
                "subtask_id": subtask_id,
                "errors": errors,
                "retry_count": retry_count + 1,
                "max_retries": self._max_retries,
            },
            session_id=message.session_id,
            task_id=message.task_id,
        )

        # 直接放入队列（不经过校验，避免循环）
        self._bus._queues.setdefault(message.sender, []).append(retry_msg)
        logger.warning(
            f"Inspector 退回 [{message.sender}] 修正，"
            f"第 {retry_count + 1}/{self._max_retries} 次 | 错误: {errors}"
        )
