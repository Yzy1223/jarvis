"""
agent.md KV 缓存机制
将 agent.md 的行为规范解析后缓存，避免每次重复读取消耗 Token
优先使用内存缓存，可选 Redis
"""
import json
import os
from pathlib import Path
from typing import Dict, Optional
from loguru import logger


class AgentMdCache:
    """
    agent.md 行为规范缓存。
    首次加载时解析 agent.md 并存入内存（或 Redis），
    后续所有 Agent 直接从缓存中提取规则片段。
    """

    _memory_cache: Dict[str, str] = {}  # 类级别内存缓存，所有实例共享
    _loaded: bool = False
    AGENT_MD_PATH = Path(__file__).parent.parent / "agent.md"

    def __init__(self, use_redis: bool = False):
        self.use_redis = use_redis
        self._redis_client = None

        if use_redis:
            self._init_redis()

        if not AgentMdCache._loaded:
            self._load_and_cache()

    def _init_redis(self) -> None:
        try:
            import redis
            from config.settings import settings
            self._redis_client = redis.from_url(settings.redis_url)
            self._redis_client.ping()
            logger.info("Redis 缓存连接成功")
        except Exception as e:
            logger.warning(f"Redis 连接失败，降级为内存缓存: {e}")
            self.use_redis = False

    def _load_and_cache(self) -> None:
        """读取 agent.md 并解析为 KV 结构存入缓存"""
        if not self.AGENT_MD_PATH.exists():
            logger.warning(f"agent.md 不存在: {self.AGENT_MD_PATH}，使用默认规则")
            self._set_defaults()
            AgentMdCache._loaded = True
            return

        content = self.AGENT_MD_PATH.read_text(encoding="utf-8")
        parsed = self._parse_agent_md(content)

        for key, value in parsed.items():
            self._set(key, value)

        AgentMdCache._loaded = True
        logger.info(f"agent.md 已加载并缓存，共 {len(parsed)} 条规则")

    def _parse_agent_md(self, content: str) -> Dict[str, str]:
        """
        将 agent.md 的 Markdown 内容解析为 KV 结构。
        以 ## 标题作为 key，内容作为 value。
        """
        rules = {}
        current_key = None
        current_lines = []

        for line in content.splitlines():
            if line.startswith("## "):
                if current_key:
                    rules[current_key] = "\n".join(current_lines).strip()
                current_key = line[3:].strip().lower().replace(" ", "_")
                current_lines = []
            elif current_key:
                current_lines.append(line)

        if current_key:
            rules[current_key] = "\n".join(current_lines).strip()

        return rules

    def _set(self, key: str, value: str) -> None:
        if self.use_redis and self._redis_client:
            self._redis_client.set(f"agent_md:{key}", value)
        else:
            AgentMdCache._memory_cache[key] = value

    def _get(self, key: str) -> Optional[str]:
        if self.use_redis and self._redis_client:
            val = self._redis_client.get(f"agent_md:{key}")
            return val.decode("utf-8") if val else None
        return AgentMdCache._memory_cache.get(key)

    def _set_defaults(self) -> None:
        """agent.md 不存在时的默认规则"""
        defaults = {
            "safety": "禁止访问系统目录；禁止读取 .env 等敏感文件；所有操作限制在项目目录内。",
            "output_format": "所有输出必须为结构化 JSON 或 Markdown；禁止裸文本输出。",
            "tool_constraints": "工具调用必须经过 Inspector 校验；禁止绕过安全策略。",
            "interaction": "与用户交互时保持简洁、专业；不确定时主动询问而非猜测。",
        }
        for k, v in defaults.items():
            self._set(k, v)

    def get_rules(self) -> Dict[str, str]:
        """获取全部规则"""
        if self.use_redis and self._redis_client:
            keys = self._redis_client.keys("agent_md:*")
            return {
                k.decode().replace("agent_md:", ""): self._redis_client.get(k).decode()
                for k in keys
            }
        return dict(AgentMdCache._memory_cache)

    def get_rule(self, key: str) -> Optional[str]:
        """获取单条规则"""
        return self._get(key)

    def invalidate(self) -> None:
        """缓存失效，强制重新加载（agent.md 更新后调用）"""
        AgentMdCache._loaded = False
        AgentMdCache._memory_cache.clear()
        if self.use_redis and self._redis_client:
            keys = self._redis_client.keys("agent_md:*")
            if keys:
                self._redis_client.delete(*keys)
        self._load_and_cache()
        logger.info("agent.md 缓存已刷新")
