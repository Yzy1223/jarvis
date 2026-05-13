"""
无头浏览器控制工具
用于前端测试、截图、页面验证
仅限本地地址，禁止访问外部网络
"""
import asyncio
from typing import Any, Dict, Optional
from loguru import logger

from protocols.mcp import MCPToolCall, MCPContext, MCPCallLog


# 允许访问的地址前缀（仅本地）
ALLOWED_URL_PREFIXES = (
    "http://localhost",
    "http://127.0.0.1",
    "https://localhost",
    "https://127.0.0.1",
)


class BrowserActionTool:
    """
    无头浏览器工具（基于 Playwright）。
    仅限本地地址，用于前端测试和截图。
    """

    def __init__(self):
        self._call_log = MCPCallLog()
        self._browser = None

    def _validate_url(self, url: str) -> None:
        if not any(url.startswith(prefix) for prefix in ALLOWED_URL_PREFIXES):
            raise PermissionError(
                f"禁止访问非本地地址: {url}。"
                f"仅允许: {ALLOWED_URL_PREFIXES}"
            )

    def screenshot(
        self,
        url: str,
        context: MCPContext,
        output_path: str = "screenshot.png",
        wait_ms: int = 1000,
    ) -> Dict[str, Any]:
        """截取页面截图"""
        mcp_call = MCPToolCall(
            tool_name="browser_action",
            parameters={"action": "screenshot", "url": url, "output_path": output_path},
            context=context,
        )

        try:
            mcp_call.validate()
            self._validate_url(url)

            result = asyncio.run(self._async_screenshot(url, output_path, wait_ms))
            mcp_call.mark_success(result)
            self._call_log.record(mcp_call)
            return result

        except Exception as e:
            error = f"截图失败: {str(e)}"
            mcp_call.mark_failed(error)
            self._call_log.record(mcp_call)
            logger.error(error)
            return {"status": "failed", "error": error}

    def get_page_text(
        self,
        url: str,
        context: MCPContext,
    ) -> Dict[str, Any]:
        """获取页面文本内容（用于验证渲染结果）"""
        mcp_call = MCPToolCall(
            tool_name="browser_action",
            parameters={"action": "get_text", "url": url},
            context=context,
        )

        try:
            mcp_call.validate()
            self._validate_url(url)

            result = asyncio.run(self._async_get_text(url))
            mcp_call.mark_success(result)
            self._call_log.record(mcp_call)
            return result

        except Exception as e:
            error = f"获取页面文本失败: {str(e)}"
            mcp_call.mark_failed(error)
            self._call_log.record(mcp_call)
            logger.error(error)
            return {"status": "failed", "error": error}

    async def _async_screenshot(
        self, url: str, output_path: str, wait_ms: int
    ) -> Dict[str, Any]:
        try:
            from playwright.async_api import async_playwright
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url)
                await page.wait_for_timeout(wait_ms)
                await page.screenshot(path=output_path, full_page=True)
                await browser.close()
                logger.info(f"截图已保存: {output_path}")
                return {"status": "success", "path": output_path, "url": url}
        except ImportError:
            return {"status": "failed", "error": "Playwright 未安装，请运行: pip install playwright && playwright install"}

    async def _async_get_text(self, url: str) -> Dict[str, Any]:
        try:
            from playwright.async_api import async_playwright
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url)
                text = await page.inner_text("body")
                await browser.close()
                return {"status": "success", "text": text, "url": url}
        except ImportError:
            return {"status": "failed", "error": "Playwright 未安装"}
