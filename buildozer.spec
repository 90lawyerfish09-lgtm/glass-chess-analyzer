[app]
title = Glass Chess Analyzer
package.name = glasschess
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,txt,pgn
version = 0.1.0
requirements = python3,kivy,python-chess
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.api = 35
android.minapi = 23
android.archs = arm64-v8a
android.accept_sdk_license = True
p4a.bootstrap = sdl2
source.exclude_dirs = .venv,bin,__pycache__

[buildozer]
log_level = 2
warn_on_root = 1
