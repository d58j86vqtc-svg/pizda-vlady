[app]
title = pizda vlady
package.name = pizdavlady
package.domain = org.vladygames
source.dir = .
source.include_exts = py,png,jpg,jpeg,webp,mp3,txt
version = 1.0.0
requirements = python3,pygame
orientation = landscape
fullscreen = 1
presplash_color = #08080c

# Android build settings
android.api = 35
android.minapi = 23
android.ndk = 27c
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.private_storage = True
android.allow_backup = False

# Avoid bundling desktop-only files.
exclude_dirs = .git,.buildozer,__pycache__

[buildozer]
log_level = 2
warn_on_root = 1
