"""
MCP (Model Context Protocol) 实现
定义工具调用的标准上下文格式、校验规则和调用记录
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum
from datetime import datetime
import uuid
from loguru import logger


class MCPStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"


class MCPValidationError(Exception):
    """MCP 消息校验失败"""
    pass


@dataclass
class MCPContext:
    """
    MCP 标准上下文。
    每次工具调用必须携带此上下文，供 Inspector 校验。
    """
    session_id: str
    agent_name: str
    task_id: str
    context_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    # 当前 World Model 快照摘要（可选，用于审计）
    world_snapshot: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "context_id": self.context_id,
            "session_id": self.session_id,
            "agent_name": self.agent_name,
            "task_id": self.task_id,
            "timestamp": self.timestamp,
            "world_snapshot": self.world_snapshot,
        }


@dataclass
class MCPToolCall:
    """
    MCP 标准工具调用格式。
    Worker 调用任何工具（shell_exec、file_write 等）时必须使用此格式。
    """
    tool_name: str                                 # 工具名称
    parameters: Dict[str, Any]                     # 工具参数
    context: MCPContext                            # 调用上下文
    call_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: MCPStatus = MCPStatus.PENDING
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None

    # 工具白名单
    ALLOWED_TOOLS = {
        "shell_exec",
        "file_write",
        "file_read",
        "browser_action",
    }

    # 禁止在 parameters 中出现的敏感键
    SENSITIVE_KEYS = {"api_key", "password", "secret", "token", "openai_api_key"}

    def validate(self) -> None:
        """校验工具调用合规性"""
        # 工具名称必须在白名单内
        if self.tool_name not in self.ALLOWED_TOOLS:
            raise MCPValidationError(
                f"工具 '{self.tool_name}' 不在白名单内。"
                f"允许的工具: {self.ALLOWED_TOOLS}"
            )

        # 上下文必填字段
        if not self.context.session_id:
            raise MCPValidationError("MCP 上下文缺少 session_id")
        if not self.context.agent_name:
            raise MCPValidationError("MCP 上下文缺少 agent_name")
        if not self.context.task_id:
            raise MCPValidationError("MCP 上下文缺少 task_id")

        # 禁止传递敏感信息
        param_keys = {k.lower() for k in self.parameters.keys()}
        leaked = self.SENSITIVE_KEYS & param_keys
        if leaked:
            raise MCPValidationError(f"MCP parameters 包含敏感字段: {leaked}")

        logger.debug(f"MCP 工具调用校验通过: {self.tool_name} | call_id={self.call_id}")

    def mark_success(self, result: Any) -> None:
        self.status = MCPStatus.SUCCESS
        self.result = result
        self.completed_at = datetime.utcnow().isoformat()

    def mark_failed(self, error: str) -> None:
        self.status = MCPStatus.FAILED
        self.error = error
        self.completed_at = datetime.utcnow().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "call_id": self.call_id,
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "context": self.context.to_dict(),
            "status": self.status.value,
            "result": self.result,
            "error": self.error,
            "retry_count": self.retry_count,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }


class MCPCallLog:
    """
    MCP 调用日志记录器（单例）。
    Inspector 用于审计所有工具调用历史。
    """
    _instance: Optional["MCPCallLog"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._logs: List[MCPToolCall] = []
        return cls._instance

    def record(self, call: MCPToolCall) -> None:
        self._logs.append(call)
        logger.debug(f"MCPCallLog 记录: {call.tool_name} | {call.status} | {call.call_id}")

    def get_by_task(self, task_id: str) -> List[MCPToolCall]:
        return [c for c in self._logs if c.context.task_id == task_id]

    def get_by_agent(self, agent_name: str) -> List[MCPToolCall]:
        return [c for c in self._logs if c.context.agent_name == agent_name]

    def get_failed(self) -> List[MCPToolCall]:
        return [c for c in self._logs if c.status == MCPStatus.FAILED]

    def clear(self) -> None:
        self._logs.clear()
