#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=============================================================="
echo "  邮点多 Web V3.10 一键整合打包脚本 [内置 Playwright 插件]"
echo "=============================================================="
echo "  [1] 标准绿色免安装版 [推荐：内置 Playwright 驱动，复用系统 Chrome/Edge]"
echo "  [2] 完全离线全量版   [内置 Playwright 驱动 + 离线 Chromium 内核]"
read -r -p "请选择打包模式 [1/2，回车默认 1]: " PACK_MODE
PACK_MODE="${PACK_MODE:-1}"

if [ ! -f ".venv/bin/python" ]; then
    python3 -m venv .venv
fi

.venv/bin/python -m pip install --upgrade pip
.venv/bin/pip install -r requirements.txt playwright pyinstaller pillow

.venv/bin/python -c "import playwright, playwright.sync_api; print('Playwright OK:', playwright.__file__)"

OFFLINE_BROWSERS="$(pwd)/pw-browsers_build"
if [ "$PACK_MODE" = "2" ]; then
    mkdir -p "$OFFLINE_BROWSERS"
    PLAYWRIGHT_BROWSERS_PATH="$OFFLINE_BROWSERS" .venv/bin/playwright install chromium
fi

rm -rf dist_portable
.venv/bin/pyinstaller --noconfirm --clean --onedir \
    --name "YouDianDuo" \
    --add-data "static:static" \
    --collect-all playwright \
    --collect-all pyee \
    --collect-submodules openpyxl \
    --hidden-import playwright.sync_api \
    --hidden-import greenlet \
    --distpath "dist_portable" \
    bridge_server.py

mkdir -p release
if [ "$PACK_MODE" = "2" ]; then
    OUT_DIR="release/YouDianDuo_Offline_Portable"
else
    OUT_DIR="release/YouDianDuo_Portable"
fi
rm -rf "$OUT_DIR"
cp -R "dist_portable/YouDianDuo" "$OUT_DIR"

if [ "$PACK_MODE" = "2" ]; then
    cp -R "$OFFLINE_BROWSERS" "$OUT_DIR/pw-browsers"
fi

cat > "$OUT_DIR/start_youdianduo.sh" <<'EOF'
#!/usr/bin/env bash
cd "$(dirname "$0")"
if [ -d "./pw-browsers" ]; then
    export PLAYWRIGHT_BROWSERS_PATH="$(pwd)/pw-browsers"
fi
./YouDianDuo
EOF
chmod +x "$OUT_DIR/start_youdianduo.sh"

echo "[DONE] 打包完成: $OUT_DIR"
