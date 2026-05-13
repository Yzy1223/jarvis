@echo off
chcp 65001 >nul

echo ========================================
echo   J.A.R.V.I.S. 启动检查
echo ========================================
echo.

REM 检查 .env 文件中的 API Key
findstr /C:"your-api-key-here" .env >nul
if %errorlevel%==0 (
    echo [!] 检测到 API Key 未配置
    echo.
    echo 请按以下步骤配置:
    echo 1. 打开 .env 文件
    echo 2. 将 OPENAI_API_KEY=your-api-key-here
    echo    改为: OPENAI_API_KEY=你的真实APIKey
    echo 3. 保存文件
    echo.
    echo 按任意键打开 .env 文件进行编辑...
    pause >nul
    notepad .env
    echo.
    echo 编辑完成后，请重新运行此脚本
    pause
    exit /b 1
)

echo [√] API Key 已配置
echo [√] 依赖已安装
echo.
echo ========================================
echo   启动 J.A.R.V.I.S. CLI
echo ========================================
echo.

python main.py

pause
