[app]

# 应用名称（安装在手机桌面上显示的名字）
title = 录音播放器

# 包名，格式：域名反写.应用名，唯一标识，改了会被当成新应用
package.name = recorderplayer
package.domain = org.recorderplayer

# 源码目录与入口
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,otf,ttf
source.exclude_exts = spec
source.exclude_dirs = tests,bin,build,.github

# 版本
version = 0.1

# 依赖库（Python for Android 会自动安装）
requirements = python3,kivy,plyer

# 竖屏
orientation = portrait

# 全屏
fullscreen = 0

# Android 权限：读取音频 / 外部存储
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_AUDIO

# Android API 级别（34 是比较稳定的版本，兼容性好）
android.api = 34
android.minapi = 21
android.ndk = 25b

# 自动接受 Android SDK 许可证，否则云端编译会因 build-tools 未安装而失败
android.accept_sdk_license = True

# 只编译 arm64-v8a 单架构（覆盖绝大多数现代手机），编译更快、内存占用更低、云端成功率更高
android.archs = arm64-v8a

# AndroidX
android.enable_androidx = True

# 图标（可选，留空用默认）
# icon.filename = icon.png

# 是否请求焦点
android.allow_backup = True

[buildozer]

log_level = 2
warn_on_root = 1
