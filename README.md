# 录音播放器（云端免环境打包版）

一个用 Kivy 写的安卓录音播放器，配合 GitHub Actions 在云端自动编译 APK，
**电脑上不需要装 WSL、不需要装 buildozer、不需要装 Android SDK**。

## 功能

- 自动扫描手机 `Music/`、`Recordings/`、`Download(s)/` 目录下的录音文件
- 自动连播：一首放完无缝切下一首
- 随机播放：点「随机」按钮打乱顺序
- 进度条可拖动跳转、音量滑块、上一首/下一首
- 竖屏界面，点文件列表直接播放

## 文件说明

| 文件 | 作用 |
| --- | --- |
| `main.py` | App 全部代码（带界面） |
| `buildozer.spec` | 打包配置（应用名、权限、竖屏等） |
| `.github/workflows/build-apk.yml` | 云端编译配置（核心） |

## 如何拿到 APK（3 步，全程不用装环境）

### 第 1 步：把代码推到 GitHub

本地 Git 仓库已经初始化好并提交了全部文件，你只需要：

**①** 打开 https://github.com/new 新建一个仓库
- Repository name 填 `recorder-player`（或其它你喜欢的名字）
- 选 **Public**（推荐，下载 APK 不用登录）
- **不要**勾选 "Add a README file" 等任何初始化选项
- 点 Create repository

**②** 在本文件夹打开命令行，执行（把 `recorder-player` 换成你建仓库时的名字）：

```bash
git remote add origin https://github.com/siler396/recorder-player.git
git push -u origin main
```

> 你的 Git 已保存 GitHub 凭据（用户名 `siler396`），推送时应该不需要再输密码。若提示登录，按提示在浏览器完成授权即可。

### 第 2 步：等云端自动编译

push 之后，打开仓库页面 → 顶部 **Actions** 标签，会看到一个名为
`Build Android APK` 的任务正在跑。首次编译大约 5~15 分钟（要下载 Android SDK/NDK）。
绿色对勾 = 编译成功。

### 第 3 步：下载 APK 装到手机

在本次运行页面往下拉，找到 **Artifacts** 区域的 `recorder-player-apk`，
点击下载得到一个 zip，解压后里面就是 `.apk` 文件。

把 apk 传到手机（微信/QQ/数据线都行），点击安装。
首次安装需要允许「安装未知来源应用」；打开 App 后允许存储/音频权限，即可扫描到录音。

## 以后改了代码怎么办

改完 `main.py` 后：

```bash
git add .
git commit -m "update player"
git push
```

push 后 Actions 自动重新编译，几分钟后去下载新 APK 即可。

## 常见问题

- **编译失败红色叉**：点进任务看日志。最常见的失败原因是包名/权限配置改动，或网络波动；重新 Run workflow 一般能解决。
- **扫描不到录音**：确认文件在 `Music/`、`Recordings/`、`Download(s)/` 下，且格式为 mp3/wav/m4a/aac/ogg/flac/wma/amr；并确认已授权存储/音频权限。
- **Artifacts 下载需要登录**：未登录 GitHub 时下载按钮可能不可用，登录后再下载。
- **手动触发**：Actions 页面左侧选 `Build Android APK` → 右侧 `Run workflow`，不用改代码也能重新编译。

## 本地编译（可选，非必须）

如果你以后想在本机编译，安装 buildozer 后执行：

```bash
pip install buildozer cython==0.29.37
buildozer android debug
```

产物在 `bin/` 目录。
