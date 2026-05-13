"""
文件写入工具
创建或覆盖文件，限制在项目目录内
"""
from typing import Any, Dict
from pathlib import Path
from loguru import logger

from protocols.mcp import MCPToolCall, MCPContext, MCPCallLog


class FileWriteTool:
    """
    文件写入工具。
    所有写入操作限制在项目目录内，禁止写入系统目录。
    """

    def __init__(self, project_root: Path):
        self.project_root = project_root.resolve()
        self._call_log = MCPCallLog()

    def write(
        self,
        file_path: str,
        content: str,
        context: MCPContext,
        mode: str = "w",
    ) -> Dict[str, Any]:
        """
        写入文件。
        mode: "w" 覆盖，"a" 追加
        返回 {"status": "success"|"failed", "path": str}
        """
        mcp_call = MCPToolCall(
            tool_name="file_write",
            parameters={"file_path": file_path, "mode": mode, "content_length": len(content)},
            context=context,
        )

        try:
            mcp_call.validate()

            # 解析并校验路径
            target = self._resolve_path(file_path)

            # 确保父目录存在
            target.parent.mkdir(parents=True, exist_ok=True)

            # 写入文件
            target.write_text(content, encoding="utf-8")
            logger.info(f"文件已写入: {target} ({len(content)} 字符)")

            result = {"status": "success", "path": str(target)}
            mcp_call.mark_success(result)
            self._call_log.record(mcp_call)
            return result

        except Exception as e:
            error = f"文件写入失败: {str(e)}"
            mcp_call.mark_failed(error)
            self._call_log.record(mcp_call)
            logger.error(error)
            return {"status": "failed", "error": error}

    def _resolve_path(self, file_path: str) -> Path:
        """解析文件路径，必须在项目根目录内"""
        target = (self.project_root / file_path).resolve()

        # 禁止越界
        if not str(target).startswith(str(self.project_root)):
            raise PermissionError(f"文件路径越界: {target}")

        # 禁止写入敏感文件
        sensitive_names = {".env", "secrets", "credentials", "id_rsa", "private_key"}
        if target.name.lower() in sensitive_names:
            raise PermissionError(f"禁止写入敏感文件: {target.name}")

        return target
