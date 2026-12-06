[app]

# Title of your application
title = Retro Pong

# Package name
package.name = retropong

# Package domain (needed for android/ios packaging)
package.domain = org.retropong

# Source code where the main.py live
source.dir = .

# Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,wav

# Application versioning (method 1)
version = 1.0

# Application requirements
requirements = python3,kivy==2.3.0

# Supported orientation (landscape, portrait or all)
orientation = landscape

# Indicate if the application should be fullscreen or not
fullscreen = 1

# Android specific
android.api = 33
android.minapi = 21
android.ndk = 25b
android.build_tools_version = 34.0.0
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a

# (bool) enables Android auto backup feature (Android API >=23)
android.allow_backup = True

[buildozer]

# Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 0
