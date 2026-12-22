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
