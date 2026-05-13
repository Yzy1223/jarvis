"""
Shell 命令执行工具
在受限环境中执行终端命令（安装依赖、构建、测试等）
"""
import subprocess
from typing import Any, Dict, Optional
from pathlib import Path
from loguru import logger

from protocols.mcp import MCPToolCall, MCPContext, MCPCallLog, MCPStatus


# 命令白名单（仅允许这些命令前缀）
COMMAND_WHITELIST = {
    "pip", "python", "python3",
    "npm", "yarn", "pnpm", "node",
    "git",
    "pytest", "unittest",
    "ls", "dir", "pwd", "cd", "cat", "echo",
    "mkdir", "touch",
}

# 命令黑名单（绝对禁止）
COMMAND_BLACKLIST = {
    "rm -rf", "format", "del /f /s", "dd if=", "mkfs",
    "> /dev/", "shutdown", "reboot", "halt",
}


class ShellExecTool:
    """
    Shell 命令执行工具。
    所有命令必须在项目目录内执行，受白名单/黑名单约束。
    """

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or Path.cwd()
        self._call_log = MCPCallLog()

    def execute(
        self,
        command: str,
        context: MCPContext,
        cwd: Optional[str] = None,
        timeout: int = 60,
    ) -> Dict[str, Any]:
        """
        执行 shell 命令。
        返回 {"status": "success"|"failed", "stdout": str, "stderr": str, "exit_code": int}
        """
        # 创建 MCP 工具调用记录
        mcp_call = MCPToolCall(
            tool_name="shell_exec",
            parameters={"command": command, "cwd": cwd, "timeout": timeout},
            context=context,
        )

        try:
            # 校验 MCP 格式
            mcp_call.validate()

            # 安全检查
            self._validate_command(command)

            # 确定工作目录
            work_dir = self._resolve_cwd(cwd)

            # 执行命令
            logger.info(f"执行命令: {command} | cwd={work_dir}")
            result = subprocess.run(
                command,
                shell=True,
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=timeout,
            )

            output = {
                "status": "success" if result.returncode == 0 else "failed",
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode,
            }

            if result.returncode == 0:
                mcp_call.mark_success(output)
            else:
                mcp_call.mark_failed(f"命令退出码: {result.returncode}\n{result.stderr}")

            self._call_log.record(mcp_call)
            return output

        except subprocess.TimeoutExpired:
            error = f"命令超时（{timeout}s）"
            mcp_call.mark_failed(error)
            self._call_log.record(mcp_call)
            logger.error(error)
            return {"status": "failed", "error": error}

        except Exception as e:
            error = f"命令执行异常: {str(e)}"
            mcp_call.mark_failed(error)
            self._call_log.record(mcp_call)
            logger.error(error)
            return {"status": "failed", "error": error}

    def _validate_command(self, command: str) -> None:
        """安全检查：白名单 + 黑名单"""
        cmd_lower = command.lower().strip()

        # 黑名单检查
        for blocked in COMMAND_BLACKLIST:
            if blocked in cmd_lower:
                raise PermissionError(f"禁止执行破坏性命令: {blocked}")

        # 白名单检查（命令前缀）
        cmd_prefix = cmd_lower.split()[0] if cmd_lower else ""
        if cmd_prefix and cmd_prefix not in COMMAND_WHITELIST:
            raise PermissionError(
                f"命令 '{cmd_prefix}' 不在白名单内。"
                f"允许的命令: {COMMAND_WHITELIST}"
            )

    def _resolve_cwd(self, cwd: Optional[str]) -> Path:
        """解析工作目录，必须在项目根目录内"""
        if not cwd:
            return self.project_root

        target = (self.project_root / cwd).resolve()
        # 确保不越界到项目外
        if not str(target).startswith(str(self.project_root)):
            raise PermissionError(f"工作目录越界: {target}")

        return target
