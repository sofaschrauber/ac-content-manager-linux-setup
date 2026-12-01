#!/usr/bin/env bash
# Baut das AppImage "Assetto-Corsa-Content-Manager-einrichten-<Version>-x86_64.AppImage".
# Aufruf im Projektordner:  bash build/baue-appimage.sh
# Braucht Internet (Python, PySide6 und appimagetool werden geladen) und "uv"
# (pip install uv). Läuft auf einem normalen x86_64-Linux, auch in GitHub Actions.
set -euo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="$(python3 -c "import re;print(re.search(r'VERSION = \"([^\"]+)\"', open('$HERE/ac_content_manager_setup/core.py').read()).group(1))")"
WORK="${WORK:-$HERE/build/work}"
OUT="$HERE/Assetto-Corsa-Content-Manager-einrichten-$VERSION-x86_64.AppImage"

rm -rf "$WORK"; mkdir -p "$WORK/AppDir/usr"
cd "$WORK"

# 1. Mitgeliefertes Python (verschiebbar) und die Pakete
UV_PYTHON_INSTALL_DIR="$WORK/pyroot" uv python install 3.12
cp -a "$WORK"/pyroot/cpython-3.12.*-linux-x86_64-gnu "$WORK/AppDir/usr/python"
PY="$WORK/AppDir/usr/python/bin/python3.12"
uv pip install --python "$PY" --break-system-packages -q PySide6-Essentials "$HERE"

# 2. Verkleinern: nur QtCore, QtGui und QtWidgets werden gebraucht
SP="$WORK/AppDir/usr/python/lib/python3.12/site-packages/PySide6"
cd "$SP"
for f in Qt*.abi3.so; do n="${f%.abi3.so}"; case "$n" in QtCore|QtGui|QtWidgets) ;; *) rm -f "$f" "$n.pyi";; esac; done
rm -rf Qt/qml Qt/translations Qt/metatypes Qt/libexec Qt/resources \
       Qt/plugins/{designer,qmltooling,sqldrivers,tls,printsupport,networkinformation,egldeviceintegrations,vectorimageformats}
rm -f Qt/plugins/imageformats/libqsvg.so Qt/plugins/iconengines/libqsvgicon.so
cd Qt/lib
rm -f libQt6Quick* libQt6Qml* libQt6Designer* libQt6Help* libQt6Sql* libQt6Test* libQt6Network* \
      libQt6Concurrent* libQt6PrintSupport* libQt6UiTools* libQt6Labs* libQt6OpenGLWidgets* \
      libQt6Xml* libQt6ShaderTools* libQt6Svg*
cd "$WORK"
find AppDir -name "__pycache__" -prune -exec rm -rf {} +
rm -rf AppDir/usr/python/{include,share} AppDir/usr/python/lib/python3.12/{test,idlelib,tkinter} \
       AppDir/usr/python/lib/python3.12/site-packages/pip

# 3. Start, Menü-Eintrag, Symbol
cat > AppDir/AppRun <<'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
export APPDIR="$HERE"
exec "$HERE/usr/python/bin/python3.12" -m ac_content_manager_setup "$@"
EOF
chmod +x AppDir/AppRun
cp "$HERE/build/ac-content-manager-linux-setup.desktop" "$HERE/build/ac-content-manager-linux-setup.png" AppDir/
cp "$HERE/build/ac-content-manager-linux-setup.png" AppDir/.DirIcon

# 4. Kurzer Start-Test ohne Fenster
QT_QPA_PLATFORM=offscreen "$PY" -c "from PySide6.QtWidgets import QApplication; from ac_content_manager_setup import gui; a=QApplication([]); gui.MainWindow(); print('Start-Test ok')"

# 5. Einpacken
curl -fsSL -o appimagetool https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
chmod +x appimagetool
ARCH=x86_64 ./appimagetool --appimage-extract-and-run --no-appstream AppDir "$OUT"
echo "Fertig: $OUT"
