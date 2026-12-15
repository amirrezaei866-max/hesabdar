[app]

# Persian display name on Android (title). Package name stays ASCII (library builds crunch on non-ASCII package names.)
# package.name is ASCII only.

title = حسابداری فروشگاه
package.name = shopaccounting
package.domain = org.example

source.dir = .
source.include_exts = py,png,jpg,kv,ttf,json,md,txt

version = 0.1.0

requirements = python3,kivy==2.3.0

orientation = portrait
fullscreen = 0

# No permissions requested (add explicitly later if needed)
android.permissions =

# Current Buildozer / python-for-android compatible levels
android.api = 34
android.minapi = 21
android.ndk = 25b

android.accept_sdk_license = True
android.log_level = 2

# Bundle fonts folder (Vazir) if present
# (source.include_exts / source.dir covers fonts/Vazir.ttf)

[buildozer]
log_level = 2
warn_on_root = 1
