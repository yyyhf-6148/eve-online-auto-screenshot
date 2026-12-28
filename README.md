# EVE Auto Screenshot

一款用于 EVE Online 的 Windows 多客户端定时截图工具。支持后台窗口截图、按角色分类保存、自动清理旧图，以及中英文界面。

A Windows screenshot tool for multiple EVE Online clients, with background capture, per-character folders, automatic cleanup, and English/Chinese interfaces.

**[下载最新版本 / Download latest release](https://github.com/yyyhf-6148/eve-online-auto-screenshot/releases/latest)**

[中文使用说明](#中文使用说明) | [English Guide](#english-guide)

## 功能特性

- 自动识别所有已登录的 EVE 客户端，可多选同时截图
- 使用 `PrintWindow + PW_RENDERFULLCONTENT`，窗口在后台或被遮挡时也可截图
- 定时循环截图，也可以立即手动截图一次
- 支持 PNG、JPEG，以及只保留游戏画面的裁剪模式
- 按角色名自动创建文件夹并保存图片
- 按保留时间或角色文件夹容量自动清理旧图
- 游戏重启后按角色名自动重连新窗口
- 中文、英文界面即时切换，默认英文
- 自动保存设置，无需每次重新配置

## 中文使用说明

### 1. 下载与启动

1. 打开 [Releases 页面](https://github.com/yyyhf-6148/eve-online-auto-screenshot/releases/latest)。
2. 下载 `EVE-Screenshot.exe`。
3. 双击运行，无需安装 Python。
4. 如果 Windows 显示“已保护你的电脑”，确认文件来源后选择“更多信息”→“仍要运行”。

### 2. 使用前准备

- 先启动 EVE，并进入游戏角色。
- 游戏窗口标题应为 `EVE - 角色名`。仅打开启动器不会被识别为客户端。
- 工具会自动排除 EVE-O-Preview 的缩略图窗口。

### 3. 截图操作

1. **选择语言**：右上角 `Language / 语言` 下拉框支持 `English` 和 `中文`，首次启动默认为英文。
2. **选择客户端**：勾选需要截图的角色；可使用 `全选 / Select all`、`全不选 / Select none`，新打开客户端后点击 `刷新列表 / Refresh`。
3. **设置截图参数**：

| 选项 | 说明 |
| --- | --- |
| 截图间隔 / Capture interval | 自动截图的时间间隔，单位为秒，最小为 1 秒，默认 60 秒 |
| 保存目录 / Save directory | 图片的根保存目录，默认为程序所在目录下的 `screenshots` |
| 图片格式 / Image format | 可选 PNG 或 JPEG；JPEG 使用 92 质量保存 |
| 只截游戏画面 / Capture game area only | 默认开启，去除窗口标题栏和边框，只保存游戏客户区 |

4. **设置自动清理**（可选）：

| 模式 | 说明 |
| --- | --- |
| 不清理 / Disabled | 默认模式，不自动删除图片 |
| 按时间 / By age (hours) | 删除超过指定小时数的旧图片，例如填写 `24` 表示保留最近 24 小时 |
| 按容量 / By size (GB) | 每个角色文件夹超过指定 GB 后，从最旧图片开始删除，直到低于上限 |

> **注意：自动清理会直接删除旧图片。启用前请确认保存目录和保留规则，重要截图请先另行备份。**

5. 点击 `开始自动截图 / Start auto capture` 开始循环截图。
6. 点击 `停止 / Stop` 停止自动任务；点击 `立即截一次 / Capture once` 可立即截取当前勾选的所有客户端。
7. 底部状态栏显示已选客户端、截图数量和运行间隔，日志区显示保存结果及异常信息。

### 4. 图片保存位置

截图按角色名分文件夹保存：

```text
<保存目录>\
└── <角色名>\
    ├── <角色名>_20261228_143000_123.png
    └── <角色名>_20261228_143100_456.png
```

文件名包含日期、时间和毫秒；选择 JPEG 时扩展名为 `.jpg`。

### 5. 设置保存位置

界面设置和语言选择保存在：

```text
%APPDATA%\EVE-Screenshot\config.json
```

移动 EXE 文件不会影响设置。旧版本放在程序旁的 `eve_screenshot_config.json` 会在启动时自动读取迁移。

### 6. 常见问题

**找不到 EVE 客户端**

确认已经进入游戏角色，而不是只打开启动器；检查游戏窗口标题是否为 `EVE - 角色名`，然后点击“刷新列表”。

**窗口最小化后截图是黑色或空白**

工具支持后台及被遮挡窗口截图，但最小化窗口可能无法提供有效画面。遇到这种情况，请恢复窗口后重新截图，并留意日志中的警告。

**游戏重启后是否需要重新选择客户端**

通常不需要。工具会按角色名查找并重连新窗口；如果角色名发生变化，请刷新列表并重新勾选。

**切换语言后设置会丢失吗**

不会。语言可即时切换，截图参数、勾选状态和正在运行的任务都会保留；已经输出的历史日志不会重新翻译。

## English Guide

### 1. Download and launch

1. Open the [Releases page](https://github.com/yyyhf-6148/eve-online-auto-screenshot/releases/latest).
2. Download `EVE-Screenshot.exe`.
3. Double-click to run. Python is not required.
4. If Windows SmartScreen appears, verify the file source and select **More info** → **Run anyway**.

### 2. Before capturing

- Launch EVE and log in to a character.
- The game window title must be `EVE - CharacterName`. The launcher alone is not detected as a client.
- EVE-O-Preview thumbnail windows are excluded automatically.

### 3. Capture screenshots

1. **Choose a language**: use the **Language** selector in the upper-right corner. English and Chinese are supported; English is the default.
2. **Select clients**: check the characters to capture. Use **Select all**, **Select none**, or **Refresh** after opening another client.
3. **Configure capture options**:

| Option | Description |
| --- | --- |
| Capture interval | Interval in seconds for automatic capture. Minimum: 1 second; default: 60 seconds |
| Save directory | Root folder for images. Default: `screenshots` beside the program |
| Image format | PNG or JPEG; JPEG images are saved at quality 92 |
| Capture game area only | Enabled by default. Removes the title bar and borders, keeping only the game client area |

4. **Configure automatic cleanup** (optional):

| Mode | Description |
| --- | --- |
| Disabled | Default mode; no images are deleted automatically |
| By age (hours) | Deletes images older than the specified number of hours. For example, `24` keeps the last 24 hours |
| By size (GB) | When a character folder exceeds the specified limit, deletes the oldest images until it is below the limit |

> **Warning: automatic cleanup permanently deletes old images. Check the save directory and retention rules before enabling it, and back up important screenshots.**

5. Select **Start auto capture** to begin capturing in a loop.
6. Select **Stop** to stop automatic capture, or **Capture once** to immediately capture all selected clients.
7. The status bar shows the selected clients, capture count, and interval. The log area reports saved images and errors.

### 4. Output structure

Images are organized by character name:

```text
<Save directory>\
└── <CharacterName>\
    ├── <CharacterName>_20261228_143000_123.png
    └── <CharacterName>_20261228_143100_456.png
```

The filename contains the date, time, and milliseconds. JPEG captures use the `.jpg` extension.

### 5. Configuration

Settings and language preference are stored in:

```text
%APPDATA%\EVE-Screenshot\config.json
```

Moving the EXE does not reset your settings. A legacy `eve_screenshot_config.json` beside the program is read and migrated automatically.

### 6. Troubleshooting

**No EVE clients are listed**

Make sure you have logged in to a character, not only opened the launcher. Check that the window title is `EVE - CharacterName`, then select **Refresh**.

**Captures are black or blank while minimized**

Background and occluded windows are supported, but a minimized window may not provide a valid image. Restore the window and try again; check the log for warnings.

**Do I need to select clients again after restarting EVE**

Usually not. The tool reconnects to the new window by character name. If the character name changes, refresh the list and select the client again.

**Does changing the language reset my settings**

No. The interface changes immediately while capture settings, selected clients, and running tasks are preserved. Existing log entries remain in their original language.

## 从源码运行 / Run from source

需要 Windows 和 Python 3.13（推荐），并确保 Python 安装包含 Tkinter。

Python 3.13 on Windows is recommended, with Tkinter included in the Python installation.

```bash
py -3 -m pip install pillow
py -3 eve_screenshot.py
```

## 构建 EXE / Build the executable

```bash
py -3 -m pip install pillow pyinstaller
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --icon app.ico --name "EVE-Screenshot" eve_screenshot.py
```

生成文件位于 `dist/EVE-Screenshot.exe`。

The executable is generated at `dist/EVE-Screenshot.exe`.

## 自动发布 / Automated release

推送以 `v` 开头的 Git 标签会触发 GitHub Actions，自动构建 EXE 并发布到 Releases；普通分支推送不会触发构建。

Pushing a Git tag beginning with `v` triggers GitHub Actions to build the EXE and publish it to Releases. Regular branch pushes do not trigger a build.
