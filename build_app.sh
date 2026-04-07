#!/bin/bash
# ============================================
# PDF Grid Merger - macOS .app 빌드 스크립트
# ============================================
# 사용법: 터미널에서 아래 명령 실행
#   chmod +x build_app.sh
#   ./build_app.sh
# ============================================

set -e

echo "=========================================="
echo " PDF Grid Merger - macOS 앱 빌드"
echo "=========================================="
echo ""

# 1. Python3 확인
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3이 설치되어 있지 않습니다."
    echo "   https://www.python.org/downloads/ 에서 설치해주세요."
    exit 1
fi

PYTHON_VER=$(python3 --version)
echo "✅ $PYTHON_VER 감지됨"

# 2. 스크립트 위치 확인
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

# 3. 가상환경 생성 및 활성화
if [ ! -d "$VENV_DIR" ]; then
    echo ""
    echo "🐍 가상환경 생성 중..."
    python3 -m venv "$VENV_DIR"
fi

echo ""
echo "🐍 가상환경 활성화..."
source "$VENV_DIR/bin/activate"

# 4. 필요 패키지 설치
echo ""
echo "📦 필요 패키지 설치 중..."
pip install --upgrade pip pypdf pyinstaller
APP_SCRIPT="$SCRIPT_DIR/pdf_grid_merger.py"

if [ ! -f "$APP_SCRIPT" ]; then
    echo "❌ pdf_grid_merger.py 파일을 찾을 수 없습니다."
    echo "   build_app.sh와 같은 폴더에 pdf_grid_merger.py를 넣어주세요."
    exit 1
fi

echo "✅ pdf_grid_merger.py 확인됨"

# 5. 앱 빌드
echo ""
echo "🔨 앱 빌드 중... (1~2분 소요)"
echo ""

cd "$SCRIPT_DIR"

pyinstaller \
    --windowed \
    --name "PDF Grid Merger" \
    --noconfirm \
    --clean \
    --hidden-import pypdf \
    --hidden-import tkinter \
    --osx-bundle-identifier "com.pdfgridmerger.app" \
    pdf_grid_merger.py

# 6. 결과 확인
APP_PATH="$SCRIPT_DIR/dist/PDF Grid Merger.app"

if [ -d "$APP_PATH" ]; then
    echo ""
    echo "=========================================="
    echo "✅ 빌드 성공!"
    echo "=========================================="
    echo ""
    echo "📍 앱 위치:"
    echo "   $APP_PATH"
    echo ""
    echo "📌 사용 방법:"
    echo "   1. Finder에서 dist 폴더를 열어 'PDF Grid Merger' 앱을 확인"
    echo "   2. 더블클릭으로 실행"
    echo "   3. 필요시 Applications 폴더로 복사하여 사용"
    echo ""
    echo "⚠️  처음 실행 시 보안 경고가 뜨면:"
    echo "   시스템 설정 > 개인정보 보호 및 보안 > '확인 없이 열기' 클릭"
    echo ""

    # dist 폴더 Finder에서 열기
    open "$SCRIPT_DIR/dist"
else
    echo ""
    echo "❌ 빌드 실패. 위의 오류 메시지를 확인해주세요."
    exit 1
fi
