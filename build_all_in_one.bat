@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"

echo ==============================================================
echo   邮点多 Web V3.10 一键整合打包脚本 [内置 Playwright 插件]
echo   目标：产出免安装绿色包，用户解压双击即可使用，无需装环境
echo ==============================================================
echo.
echo 请选择打包模式：
echo   [1] 标准绿色免安装版 [强烈推荐，约 90-130 MB]
echo       - 内置 Python + 全部依赖 + Playwright 插件与驱动
echo       - 自动调用用户电脑自带的 Edge 或 Chrome [Win10/11 均自带]
echo       - 启动快 [约1秒]，杀软误报低，自动生成可分发的 ZIP 包
echo.
echo   [2] 完全离线全量版 [约 280-360 MB]
echo       - 包含模式 1 全部内容 + 内置离线 Chromium 浏览器内核
echo       - 即使目标电脑无 Chrome/Edge 且完全断网也可运行
echo.
echo   [3] 单文件 EXE 版 [约 80-110 MB]
echo       - 单个 YouDianDuo.exe [内置 Playwright 驱动，复用本机 Edge/Chrome]
echo       - 优点是只有 1 个文件；缺点是每次双击启动需解压 5-10 秒
echo.
set "PACK_MODE="
set /p "PACK_MODE=请输入选项 [1/2/3，直接回车默认选 1]: "
if "%PACK_MODE%"=="" set "PACK_MODE=1"
if not "%PACK_MODE%"=="1" if not "%PACK_MODE%"=="2" if not "%PACK_MODE%"=="3" (
    echo [错误] 无效选项: %PACK_MODE%
    pause
    exit /b 1
)

echo.
echo [1/6] 检测本地 Python 环境...
set "SYS_PY="
where python >nul 2>&1 && set "SYS_PY=python"
if "%SYS_PY%"=="" (
    where py >nul 2>&1 && set "SYS_PY=py -3"
)
if "%SYS_PY%"=="" (
    echo [错误] 未检测到 Python。请先在打包机上安装 Python 3.10+ 并勾选 Add to PATH。
    pause
    exit /b 1
)

if not exist "%APP_DIR%\.venv\Scripts\python.exe" (
    echo [2/6] 正在创建独立打包虚拟环境 .venv ...
    %SYS_PY% -m venv "%APP_DIR%\.venv"
    if errorlevel 1 (
        echo [错误] 创建 .venv 失败。
        pause
        exit /b 1
    )
) else (
    echo [2/6] 复用已有虚拟环境 .venv ...
)

set "VENV_PY=%APP_DIR%\.venv\Scripts\python.exe"
set "VENV_PIP=%APP_DIR%\.venv\Scripts\pip.exe"
set "VENV_PYI=%APP_DIR%\.venv\Scripts\pyinstaller.exe"

echo.
echo [3/6] 安装项目依赖 + Playwright 插件 + PyInstaller ...
set "PIP_MIRROR=https://pypi.tuna.tsinghua.edu.cn/simple"
"%VENV_PY%" -m pip install --upgrade pip -i "%PIP_MIRROR%" >nul 2>&1
"%VENV_PIP%" install -r "%APP_DIR%\requirements.txt" playwright pyinstaller pillow -i "%PIP_MIRROR%"
if errorlevel 1 (
    echo [提示] 镜像源安装失败，自动切回官方 PyPI 重试...
    "%VENV_PIP%" install -r "%APP_DIR%\requirements.txt" playwright pyinstaller pillow
    if errorlevel 1 (
        echo [错误] 依赖安装失败，请检查网络连接。
        pause
        exit /b 1
    )
)

rem 校验 Playwright 是否可正常导入
"%VENV_PY%" -c "import playwright, playwright.sync_api; print('Playwright OK:', playwright.__file__)"
if errorlevel 1 (
    echo [错误] Playwright 插件导入校验失败。
    pause
    exit /b 1
)

rem 若底层 Python 来自 Anaconda/Miniconda，将 Library\bin 加入 PATH，确保 SSL/FFI/SQLite 等 DLL 被完整打入
set "CONDA_LIB_BIN="
for /f "usebackq delims=" %%i in (`"%VENV_PY%" -c "import os,sys; p=os.path.join(sys.base_prefix,'Library','bin'); print(p if os.path.isdir(p) else '')"`) do set "CONDA_LIB_BIN=%%i"
if not "%CONDA_LIB_BIN%"=="" (
    echo [提示] 检测到 Conda 环境，已自动加入 DLL 搜索目录: %CONDA_LIB_BIN%
    set "PATH=%CONDA_LIB_BIN%;%PATH%"
)

rem 若选择模式 2，则下载离线 Chromium 内核到本地 pw-browsers_build 目录
set "OFFLINE_BROWSERS=%APP_DIR%\pw-browsers_build"
if "%PACK_MODE%"=="2" (
    echo.
    echo [3.5/6] 正在下载离线 Chromium 浏览器内核到 pw-browsers_build ...
    if not exist "%OFFLINE_BROWSERS%" mkdir "%OFFLINE_BROWSERS%"
    set "PLAYWRIGHT_BROWSERS_PATH=%OFFLINE_BROWSERS%"
    set "PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright/"
    "%VENV_PY%" -m playwright install chromium
    if errorlevel 1 (
        echo [提示] 镜像下载失败，切回 Playwright 官方源重试...
        set "PLAYWRIGHT_DOWNLOAD_HOST="
        "%VENV_PY%" -m playwright install chromium
        if errorlevel 1 (
            echo [错误] 离线 Chromium 下载失败。
            pause
            exit /b 1
        )
    )
)

echo.
echo [4/6] 使用 PyInstaller 打包核心程序与 Playwright 驱动...
rem 使用纯 ASCII 公共目录作为临时编译路径，所有源文件/资源均传绝对路径，避免 --specpath 引起相对路径寻址失败
set "BUILD_TMP=%PUBLIC%\ydd_pyi_work"
if exist "%BUILD_TMP%" rmdir /s /q "%BUILD_TMP%"
mkdir "%BUILD_TMP%" >nul 2>&1

set "SRC_STATIC=%APP_DIR%\static"
set "SRC_ICON=%APP_DIR%\static\icons\icon128.png"
set "SRC_ENTRY=%APP_DIR%\bridge_server.py"

if not exist "%SRC_STATIC%" (
    echo [错误] 未找到静态资源目录: %SRC_STATIC%
    pause
    exit /b 1
)

if "%PACK_MODE%"=="3" (
    set "DIST_OUT=%APP_DIR%\dist_onefile"
    if exist "!DIST_OUT!" rmdir /s /q "!DIST_OUT!"
    "%VENV_PYI%" --noconfirm --clean --onefile ^
        --name "YouDianDuo" ^
        --icon "%SRC_ICON%" ^
        --add-data "%SRC_STATIC%;static" ^
        --collect-all playwright ^
        --collect-submodules openpyxl ^
        --hidden-import playwright.sync_api ^
        --hidden-import pyee ^
        --hidden-import greenlet ^
        --workpath "%BUILD_TMP%\build" ^
        --specpath "%BUILD_TMP%" ^
        --distpath "!DIST_OUT!" ^
        "%SRC_ENTRY%"
) else (
    set "DIST_OUT=%APP_DIR%\dist_portable"
    if exist "!DIST_OUT!" rmdir /s /q "!DIST_OUT!"
    "%VENV_PYI%" --noconfirm --clean --onedir ^
        --name "YouDianDuo" ^
        --icon "%SRC_ICON%" ^
        --add-data "%SRC_STATIC%;static" ^
        --collect-all playwright ^
        --collect-submodules openpyxl ^
        --hidden-import playwright.sync_api ^
        --hidden-import pyee ^
        --hidden-import greenlet ^
        --workpath "%BUILD_TMP%\build" ^
        --specpath "%BUILD_TMP%" ^
        --distpath "!DIST_OUT!" ^
        "%SRC_ENTRY%"
)

if errorlevel 1 (
    echo [错误] PyInstaller 打包失败，请查看上方报错日志。
    pause
    exit /b 1
)

echo.
echo [5/6] 整理免安装发布目录与傻瓜式启动脚本...
if "%PACK_MODE%"=="3" (
    set "RELEASE_DIR=%APP_DIR%\release\邮点多_单文件整合版"
    if exist "!RELEASE_DIR!" rmdir /s /q "!RELEASE_DIR!"
    mkdir "!RELEASE_DIR!"
    copy /y "!DIST_OUT!\YouDianDuo.exe" "!RELEASE_DIR!\YouDianDuo.exe" >nul
) else (
    if "%PACK_MODE%"=="2" (
        set "RELEASE_DIR=%APP_DIR%\release\邮点多_离线全量免安装版"
    ) else (
        set "RELEASE_DIR=%APP_DIR%\release\邮点多_绿色免安装版"
    )
    if exist "!RELEASE_DIR!" rmdir /s /q "!RELEASE_DIR!"
    mkdir "!RELEASE_DIR!"
    xcopy /e /i /y /q "!DIST_OUT!\YouDianDuo\*" "!RELEASE_DIR!\" >nul
    if "%PACK_MODE%"=="2" (
        echo [5.5/6] 正在复制离线 Chromium 内核到发布目录 pw-browsers ...
        xcopy /e /i /y /q "%OFFLINE_BROWSERS%\*" "!RELEASE_DIR!\pw-browsers\" >nul
    )
)

rem 生成中文傻瓜启动脚本
(
echo @echo off
echo chcp 65001 ^>nul
echo cd /d "%%~dp0"
echo if exist "%%~dp0pw-browsers" set "PLAYWRIGHT_BROWSERS_PATH=%%~dp0pw-browsers"
echo echo 正在启动 邮点多 Web V3.10，浏览器将自动打开...
echo echo [提示] 使用期间请勿关闭此黑框；用完直接关闭本窗口即可退出。
echo "%%~dp0YouDianDuo.exe"
echo if errorlevel 1 pause
) > "!RELEASE_DIR!\双击启动_邮点多.bat"

rem 生成无黑框静默启动脚本（内部仅用纯 ASCII 路径调用 YouDianDuo.exe，彻底避免 VBS 中文编码报错）
(
echo Set WshShell = CreateObject^("WScript.Shell"^)
echo WshShell.Run chr^(34^) ^& CreateObject^("Scripting.FileSystemObject"^).GetParentFolderName^(WScript.ScriptFullName^) ^& "\YouDianDuo.exe" ^& chr^(34^), 0
echo Set WshShell = Nothing
) > "!RELEASE_DIR!\无黑框启动_邮点多.vbs"

rem 生成面向终端用户的极简使用说明
(
echo 邮点多 Web V3.10 免安装整合版 - 使用说明
echo ========================================
echo 1. 请先将整个压缩包【全部解压】到电脑任意文件夹，切勿在压缩包内直接双击。
echo 2. 双击运行【双击启动_邮点多.bat】即可自动启动并在浏览器打开工作台。
echo    - 如不想看到黑色日志窗口，可双击【无黑框启动_邮点多.vbs】。
echo 3. 本版本已内置 Playwright 浏览器自动化插件，无需安装 Python 或任何组件。
echo 4. 首次爬取企查查/爱企查/天眼查时：
echo    - 点击对应站点的【纯净登录】，在弹出的 Chrome/Edge 中完成登录；
echo    - 登录成功后关闭该浏览器窗口保存 Cookie，再点击开始爬取即可。
echo 5. 浏览器登录态保存在同目录 browser_profile 文件夹内，切勿随意删除。
) > "!RELEASE_DIR!\使用说明.txt"

echo.
echo [6/6] 正在自动压缩为可直接发给用户的 ZIP 发布包...
if "%PACK_MODE%"=="3" (
    set "OUT_ZIP=%APP_DIR%\release\邮点多_V3.10_单文件整合版.zip"
) else if "%PACK_MODE%"=="2" (
    set "OUT_ZIP=%APP_DIR%\release\邮点多_V3.10_离线全量免安装版.zip"
) else (
    set "OUT_ZIP=%APP_DIR%\release\邮点多_V3.10_绿色免安装版.zip"
)
if exist "!OUT_ZIP!" del /f /q "!OUT_ZIP!"

powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -LiteralPath $env:RELEASE_DIR -DestinationPath $env:OUT_ZIP -Force"
if errorlevel 1 (
    echo [警告] PowerShell 自动压缩失败，但绿色目录已完整生成，可手动右键压缩。
)

rem 清理临时构建目录
if exist "%BUILD_TMP%" rmdir /s /q "%BUILD_TMP%"

echo.
echo ==============================================================
echo   打包完成！
echo   发布目录: !RELEASE_DIR!
echo   分发压缩包: !OUT_ZIP!
echo   直接把该 ZIP 发给用户，解压后双击「双击启动_邮点多.bat」即可！
echo ==============================================================
pause
