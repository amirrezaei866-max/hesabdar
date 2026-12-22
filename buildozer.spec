**۱) `buildozer.spec`** (روت ریپو)

```ini
[app]

title = Hesabdari Forooshgah
package.name = hesabdar
package.domain = org.hesabdar

source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,atlas,ttf,otf,txt
source.exclude_dirs = .git,.github,bin,.buildozer,__pycache__,invoices,exports
source.exclude_patterns = shop.db,crash_log.txt,*.pyc

version = 1.0.0
requirements = python3,kivy,arabic-reshaper,python-bidi

orientation = portrait
fullscreen = 0

android.api = 35
android.build_tools = 35.0.0
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
```

**۲) `.github/workflows/build-apk.yml`**

```yaml
name: Build Hesabdar APK

on:
  workflow_dispatch:
  push:
    branches: [ main ]

jobs:
  build:
    runs-on: ubuntu-22.04
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up Java
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: "17"

      - name: Install system dependencies
        run: |
          sudo apt-get update
          sudo apt-get install -y \
            build-essential git zip unzip openjdk-17-jdk \
            python3-pip python3-venv python3-dev \
            libffi-dev libssl-dev libsqlite3-dev zlib1g-dev \
            libncurses5-dev libncursesw5-dev libtinfo6

      - name: Install Buildozer
        run: |
          python3 -m pip install --user --upgrade pip
          python3 -m pip install --user buildozer==1.5.0 Cython==0.29.36

      - name: Locate project (buildozer.spec)
        run: |
          if [ -f bulldozer.spec ]; then mv bulldozer.spec buildozer.spec; echo "renamed bulldozer.spec -> buildozer.spec"; fi
          SPEC=$(find . -name buildozer.spec -not -path "./.git/*" | head -n 1)
          if [ -z "$SPEC" ]; then echo "buildozer.spec NOT FOUND"; find . -maxdepth 3 -type f | head -n 50; exit 1; fi
          DIR=$(dirname "$SPEC")
          echo "PROJECT_DIR=$DIR" >> "$GITHUB_ENV"
          echo "Project dir: $DIR"
          ls -la "$DIR"

      - name: Download fresh Vazir font (do not bundle a local copy)
        run: |
          mkdir -p "$PROJECT_DIR/fonts"
          curl -L --fail -o "$PROJECT_DIR/fonts/Vazir.ttf" "https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/fonts/ttf/Vazirmatn-Regular.ttf"
          python3 -c "d=open('$PROJECT_DIR/fonts/Vazir.ttf','rb').read(4); assert d in (b'\x00\x01\x00\x00', b'OTTO', b'true'), d; print('Vazir.ttf OK')"
          ls -lh "$PROJECT_DIR/fonts/Vazir.ttf"

      - name: Build debug APK
        run: |
          export PATH="$HOME/.local/bin:$PATH"
          cd "$PROJECT_DIR"
          buildozer android debug
          cp bin/*.apk "$GITHUB_WORKSPACE/hesabdar.apk"
          ls -lh "$GITHUB_WORKSPACE/hesabdar.apk"

      - name: Upload APK
        uses: actions/upload-artifact@v4
        with:
          name: hesabdar-debug-apk
          path: hesabdar.apk
          if-no-files-found: error
```