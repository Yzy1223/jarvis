@echo off
REM J.A.R.V.I.S. 环境诊断脚本
REM 帮助诊断启动问题

chcp 65001 >nul

echo ========================================
echo   J.A.R.V.I.S. 环境诊断
echo ========================================
echo.

REM 1. 检查当前目录
echo [1/6] 检查当前目录
echo 当前目录: %CD%
echo.

REM 2. 检查 Python
echo [2/6] 检查 Python
python --version 2>nul
if errorlevel 1 (
    echo [X] Python 未安装或未添加到 PATH
    echo     请访问: https://www.python.org/downloads/
    echo     安装时务必勾选 "Add Python to PATH"
) else (
    echo [√] Python 已安装
)
echo.

REM 3. 检查 pip
echo [3/6] 检查 pip
pip --version 2>nul
if errorlevel 1 (
    echo [X] pip 未安装
) else (
    echo [√] pip 已安装
)
echo.

REM 4. 检查关键文件
echo [4/6] 检查关键文件
set FILES_OK=1

if exist "main.py" (
    echo [√] main.py 存在
) else (
    echo [X] main.py 不存在
    set FILES_OK=0
)

if exist "requirements.txt" (
    echo [√] requirements.txt 存在
) else (
    echo [X] requirements.txt 不存在
    set FILES_OK=0
)

if exist ".env.example" (
    echo [√] .env.example 存在
) else (
    echo [X] .env.example 不存在
    set FILES_OK=0
)

if exist ".env" (
    echo [√] .env 存在
) else (
    echo [!] .env 不存在 (需要创建)
)
echo.

REM 5. 检查关键依赖
echo [5/6] 检查关键依赖
python -c "import langchain" 2>nul
if errorlevel 1 (
    echo [X] langchain 未安装
    echo     运行: pip install -r requirements.txt
) else (
    echo [√] langchain 已安装
)

python -c "import langchain_openai" 2>nul
if errorlevel 1 (
    echo [X] langchain_openai 未安装
) else (
    echo [√] langchain_openai 已安装
)

python -c "import chromadb" 2>nul
if errorlevel 1 (
    echo [X] chromadb 未安装
) else (
    echo [√] chromadb 已安装
)
echo.

REM 6. 检查目录结构
echo [6/6] 检查目录结构
set DIRS_OK=1

if exist "agents" (
    echo [√] agents 目录存在
) else (
    echo [X] agents 目录不存在
    set DIRS_OK=0
)

if exist "core" (
    echo [√] core 目录存在
) else (
    echo [X] core 目录不存在
    set DIRS_OK=0
)

if exist "tools" (
    echo [√] tools 目录存在
) else (
    echo [X] tools 目录不存在
    set DIRS_OK=0
)
echo.

REM 总结
echo ========================================
echo   诊断总结
echo ========================================
echo.

if %FILES_OK%==0 (
    echo [!] 关键文件缺失，请确认你在正确的 jarvis 目录中
    echo.
    echo 当前目录: %CD%
    echo.
    echo 如果这不是 jarvis 项目目录，请:
    echo 1. 找到 jarvis 文件夹的完整路径
    echo 2. 使用命令: cd /d "完整路径"
    echo 3. 再次运行此诊断脚本
    echo.
) else if %DIRS_OK%==0 (
    echo [!] 目录结构不完整
    echo.
) else (
    echo [√] 环境检查完成！
    echo.
    echo 下一步:
    echo 1. 如果 .env 不存在，运行: copy .env.example .env
    echo 2. 编辑 .env 文件，填入你的 API Key
    echo 3. 如果依赖未安装，运行: pip install -r requirements.txt
    echo 4. 启动 CLI: python main.py
    echo.
)

pause
