@echo off
chcp 65001 >nul
title 帝国知识库

echo ========================================
echo        帝国知识库 - Imperial Knowledge Archive
echo ========================================
echo.

:: 设置Python路径
set PYTHON_PATH=E:\py项目\python.exe

:: 检查Python
if not exist "%PYTHON_PATH%" (
    echo [ERROR] 未检测到Python
    echo 路径: %PYTHON_PATH%
    pause
    exit /b 1
)

echo [INFO] Python路径: %PYTHON_PATH%
echo.

:: 检查依赖
echo [INFO] 检查依赖...
"%PYTHON_PATH%" -c "import fastapi" >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] 正在安装依赖...
    "%PYTHON_PATH%" -m pip install fastapi uvicorn sqlalchemy pydantic python-multipart aiofiles pyyaml watchdog --quiet
)
echo [OK] 依赖检查完成
echo.

:: 启动后端
echo [INFO] 正在启动后端服务...
cd /d "%~dp0backend"
start /B "" "%PYTHON_PATH%" -m uvicorn main:app --host 0.0.0.0 --port 8000

:: 等待启动
echo [INFO] 等待后端启动...
timeout /t 5 /nobreak >nul

:: 检查后端
curl -s http://localhost:8000/health >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] 后端启动失败
    echo 请检查端口8000是否被占用
    pause
    exit /b 1
)
echo [OK] 后端服务启动成功
echo.

:: 打开前端
echo [INFO] 正在打开前端界面...
start "" "http://localhost:8000/app"

echo ========================================
echo  帝国知识库已启动！
echo  后端API: http://localhost:8000
echo  前端界面: 已在新窗口打开
echo ========================================
echo.
echo 按任意键关闭服务...
pause >nul

:: 关闭后端
taskkill /F /IM python.exe /FI "WINDOWTITLE eq 帝国知识库*" >nul 2>&1
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING') do taskkill /F /PID %%a >nul 2>&1
echo [OK] 服务已关闭
