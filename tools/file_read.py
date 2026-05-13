"""
文件读取工具
读取文件内容，禁止读取敏感文件
"""
from typing import Any, Dict, Optional
from pathlib import Path
from loguru import logger

from protocols.mcp import MCPToolCall, MCPContext, MCPCallLog


# 禁止读取的文件名/扩展名
SENSITIVE_FILES = {".env", ".env.local", ".env.production", "secrets", "credentials"}
SENSITIVE_EXTENSIONS = {".pem", ".key", ".p12", ".pfx"}


class FileReadTool:
    """
    文件读取工具。
    禁止读取 .env 等敏感文件。
    """

    def __init__(self, project_root: Path):
        self.project_root = project_root.resolve()
        self._call_log = MCPCallLog()

    def read(
        self,
        file_path: str,
        context: MCPContext,
        encoding: str = "utf-8",
        max_size_kb: int = 512,
    ) -> Dict[str, Any]:
        """
        读取文件内容。
        返回 {"status": "success"|"failed", "content": str, "path": str}
        """
        mcp_call = MCPToolCall(
            tool_name="file_read",
            parameters={"file_path": file_path, "encoding": encoding},
            context=context,
        )

        try:
            mcp_call.validate()

            target = self._resolve_path(file_path)

            if not target.exists():
                raise FileNotFoundError(f"文件不存在: {target}")

            # 文件大小限制
            size_kb = target.stat().st_size / 1024
            if size_kb > max_size_kb:
                raise ValueError(f"文件过大: {size_kb:.1f}KB > {max_size_kb}KB")

            content = target.read_text(encoding=encoding)
            logger.info(f"文件已读取: {target} ({len(content)} 字符)")

            result = {"status": "success", "content": content, "path": str(target)}
            mcp_call.mark_success(result)
            self._call_log.record(mcp_call)
            return result

        except Exception as e:
            error = f"文件读取失败: {str(e)}"
            mcp_call.mark_failed(error)
            self._call_log.record(mcp_call)
            logger.error(error)
            return {"status": "failed", "error": error, "content": ""}

    def list_dir(self, dir_path: str, context: MCPContext) -> Dict[str, Any]:
        """列出目录内容"""
        try:
            target = self._resolve_path(dir_path)
            if not target.is_dir():
                return {"status": "failed", "error": f"不是目录: {dir_path}"}

            entries = [
                {"name": p.name, "type": "dir" if p.is_dir() else "file", "size_kb": round(p.stat().st_size / 1024, 2)}
                for p in sorted(target.iterdir())
            ]
            return {"status": "success", "path": str(target), "entries": entries}
        except Exception as e:
            return {"status": "failed", "error": str(e)}

    def _resolve_path(self, file_path: str) -> Path:
        target = (self.project_root / file_path).resolve()

        if not str(target).startswith(str(self.project_root)):
            raise PermissionError(f"文件路径越界: {target}")

        if target.name.lower() in SENSITIVE_FILES:
            raise PermissionError(f"禁止读取敏感文件: {target.name}")

        if target.suffix.lower() in SENSITIVE_EXTENSIONS:
            raise PermissionError(f"禁止读取敏感文件类型: {target.suffix}")

        return target
