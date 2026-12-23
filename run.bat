@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

rem --- 定位真实 Python：先查 PATH（跳过微软商店占位程序），
rem --- 再扫描常见安装位置 -------------------------------------------------
set "PYEXE="
for /f "delims=" %%i in ('where python 2^>nul') do (
    if not defined PYEXE (
        echo %%i | find /i "WindowsApps" >nul || set "PYEXE=%%i"
    )
)
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
if not defined PYEXE if exist "C:\Anaconda3\python.exe" set "PYEXE=C:\Anaconda3\python.exe"
if not defined PYEXE if exist "D:\Anaconda3\python.exe" set "PYEXE=D:\Anaconda3\python.exe"
if not defined PYEXE if exist "%LOCALAPPDATA%\anaconda3\python.exe" set "PYEXE=%LOCALAPPDATA%\anaconda3\python.exe"
if not defined PYEXE if exist "C:\ProgramData\anaconda3\python.exe" set "PYEXE=C:\ProgramData\anaconda3\python.exe"

if not defined PYEXE (
    echo [ERROR] 未找到 Python 3.10+。
    echo 请从 https://www.python.org/downloads/ 安装并勾选 "Add to PATH"，然后重新双击本文件。
    pause
    exit /b 1
)

echo [INFO] Python: %PYEXE%
echo [INFO] 检查依赖 ...
rem 检查依赖是否存在，且 streamlit 版本满足下限（应用使用了 1.47+ 的 width 参数）
"%PYEXE%" -c "import pandas, plotly, streamlit, requests, kaleido; assert tuple(map(int, streamlit.__version__.split('.')[:2])) >= (1, 47)" >nul 2>&1
if errorlevel 1 (
    echo [INFO] 依赖缺失或版本过旧，正在安装/升级（requirements.txt）...
    "%PYEXE%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] 依赖安装失败，请检查网络后重试。
        pause
        exit /b 1
    )
)
echo [INFO] 启动 Streamlit 应用（浏览器未自动打开时可访问 http://localhost:8501）...
echo [INFO] 首次使用请在应用左侧栏点击「更新数据」拉取 FRED 数据。
"%PYEXE%" -m streamlit run app.py
echo.
echo ===== 应用已退出 =====
pause
