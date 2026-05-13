"""
A2A (Agent-to-Agent) 协议实现
定义 Agent 间消息格式、校验规则和消息总线
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum
from datetime import datetime
import uuid
from loguru import logger


class MessageType(str, Enum):
    TASK_ASSIGN = "task_assign"        # Orchestrator → Worker：分配子任务
    TASK_RESULT = "task_result"        # Worker → Inspector：提交结果
    ERROR_REPORT = "error_report"      # Worker → Inspector：上报错误
    STATUS_UPDATE = "status_update"    # Worker → Orchestrator：状态更新
    RETRY_REQUEST = "retry_request"    # Inspector → Worker：要求重试
    VALIDATION_PASS = "validation_pass"  # Inspector → Orchestrator：校验通过
    VALIDATION_FAIL = "validation_fail"  # Inspector → Worker：校验失败


class A2AValidationError(Exception):
    """A2A 消息校验失败"""
    pass


@dataclass
class A2AMessage:
    """
    A2A 标准消息格式。
    所有 Agent 间通信必须使用此格式，经 Inspector 校验后才能传递。
    """
    sender: str                                    # 发送方 Agent 名称
    receiver: str                                  # 接收方 Agent 名称
    message_type: MessageType                      # 消息类型
    payload: Dict[str, Any]                        # 消息内容
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""                           # 会话 ID
    task_id: str = ""                              # 关联任务 ID
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    retry_count: int = 0                           # 重试次数

    # 必填字段列表（Inspector 校验用）
    REQUIRED_FIELDS = {"sender", "receiver", "message_type", "payload", "timestamp"}

    def validate(self) -> None:
        """校验消息格式完整性，不合规则抛出 A2AValidationError"""
        # 检查必填字段
        for f in self.REQUIRED_FIELDS:
            if not getattr(self, f, None):
                raise A2AValidationError(f"A2A 消息缺少必填字段: {f}")

        # payload 不能为空
        if not self.payload:
            raise A2AValidationError("A2A 消息 payload 不能为空")

        # 禁止在 payload 中传递敏感信息
        sensitive_keys = {"api_key", "password", "secret", "token", "openai_api_key"}
        payload_keys = {k.lower() for k in self.payload.keys()}
        leaked = sensitive_keys & payload_keys
        if leaked:
            raise A2AValidationError(f"A2A 消息 payload 包含敏感字段: {leaked}")

        logger.debug(f"A2A 消息校验通过: {self.message_id} [{self.message_type}] "
                     f"{self.sender} → {self.receiver}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message_id": self.message_id,
            "session_id": self.session_id,
            "task_id": self.task_id,
            "sender": self.sender,
            "receiver": self.receiver,
            "message_type": self.message_type.value,
            "payload": self.payload,
            "timestamp": self.timestamp,
            "retry_count": self.retry_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "A2AMessage":
        return cls(
            sender=data["sender"],
            receiver=data["receiver"],
            message_type=MessageType(data["message_type"]),
            payload=data["payload"],
            message_id=data.get("message_id", str(uuid.uuid4())),
            session_id=data.get("session_id", ""),
            task_id=data.get("task_id", ""),
            timestamp=data.get("timestamp", datetime.utcnow().isoformat()),
            retry_count=data.get("retry_count", 0),
        )


class A2ABus:
    """
    简单的内存消息总线。
    Agent 通过 publish/subscribe 进行解耦通信。
    Inspector 订阅所有消息进行实时校验。
    """

    def __init__(self):
        # {receiver_name: [messages]}
        self._queues: Dict[str, List[A2AMessage]] = {}
        # 消息历史（Inspector 审计用）
        self._history: List[A2AMessage] = []

    def publish(self, message: A2AMessage) -> None:
        """发布消息到接收方队列（发布前自动校验）"""
        message.validate()

        receiver = message.receiver
        if receiver not in self._queues:
            self._queues[receiver] = []
        self._queues[receiver].append(message)
        self._history.append(message)

        logger.info(f"A2ABus 消息发布: [{message.message_type}] "
                    f"{message.sender} → {message.receiver} | id={message.message_id}")

    def consume(self, agent_name: str) -> List[A2AMessage]:
        """消费指定 Agent 的所有待处理消息"""
        messages = self._queues.pop(agent_name, [])
        if messages:
            logger.debug(f"A2ABus [{agent_name}] 消费 {len(messages)} 条消息")
        return messages

    def peek(self, agent_name: str) -> List[A2AMessage]:
        """查看但不消费消息"""
        return list(self._queues.get(agent_name, []))

    def get_history(
        self,
        task_id: Optional[str] = None,
        sender: Optional[str] = None,
    ) -> List[A2AMessage]:
        """获取消息历史，可按 task_id 或 sender 过滤"""
        history = self._history
        if task_id:
            history = [m for m in history if m.task_id == task_id]
        if sender:
            history = [m for m in history if m.sender == sender]
        return history

    def clear(self) -> None:
        self._queues.clear()
        self._history.clear()


# 全局消息总线单例
_bus_instance: Optional[A2ABus] = None


def get_bus() -> A2ABus:
    global _bus_instance
    if _bus_instance is None:
        _bus_instance = A2ABus()
    return _bus_instance
