# voice-input — Windows 本地离线中文语音输入

按住 **右 Ctrl** 说话，松开后自动识别并**粘贴到光标处**。全程本地运行，无需联网，不经过任何云端服务。

## 特点

- **本地离线**：[Paraformer](https://github.com/modelscope/FunASR) 中文模型 int8 量化版，短句识别延迟 0.1~0.4 秒
- **中英混说**：模型为中英混合词表，"打开 git 提交一下" 这类混说直接出，不是翻译
- **全局通用**：对任何能接收粘贴的输入框生效——IDE、终端、浏览器、微信、记事本……
- **设备自适应**：每次录音时新建音频流，插拔/更换麦克风（如换耳机）无需重启
- **虚拟声卡自避**：装了 Voicemeeter / VB-Cable / OBS 等虚拟音频的机器，默认输入常是"永远静音"的虚拟设备；启动时自动改选真实麦克风，环境变量 `VOICE_DEVICE=设备索引或名字片段` 可强制指定
- **听觉反馈**：高音"嘟"=开始录音，低音"嘟"=松开确认，低音长嘟=麦克风打开失败

## 环境

- Windows 10 / 11（依赖 `winsound`，暂不支持 macOS / Linux）
- Python 3.8+（开发环境 3.11）
- 任何可用麦克风

## 安装

```bash
pip install -r requirements.txt
python download_model.py     # 下载模型（约 232MB，从 hf-mirror / huggingface 自动重试）
```

也可手动下载这两个文件放到本目录（内网/离线机器可先在有网机器下载后拷贝）：

| 文件 | 大小 | 地址 |
|---|---|---|
| `model.int8.onnx` | ~232MB | `https://hf-mirror.com/csukuangfj/sherpa-onnx-paraformer-zh-2023-09-14/resolve/main/model.int8.onnx` |
| `tokens.txt` | ~76KB | 同上，把文件名换成 `tokens.txt` |

模型仓库：[csukuangfj/sherpa-onnx-paraformer-zh-2023-09-14](https://huggingface.co/csukuangfj/sherpa-onnx-paraformer-zh-2023-09-14)（huggingface.co 可直连时把 hf-mirror.com 换成 huggingface.co；也可从 [k2-fsa/sherpa-onnx Releases](https://github.com/k2-fsa/sherpa-onnx/releases) 下载同名压缩包）

## 使用

```bash
python voice_input.py
```

1. 光标点进任意输入框
2. **按住右 Ctrl** → 听到"嘟" → 说话
3. **松开右 Ctrl** → 听到低"嘟" → 文字自动粘贴到光标处

双击 `启动或者重启.bat` 后为后台运行（pythonw，无窗口无任务栏图标），停止用 `停止.bat`。想看实时输出可以直接前台跑 `python voice_input.py`（`Ctrl+C` 退出）。

附带的 Windows 脚本（双击运行）：

| 脚本 | 作用 |
|---|---|
| `启动或重启.bat` | 杀掉旧实例并启动新的（遇到任何问题先双击它） |
| `停止.bat` | 停止服务 |
| `查看状态.bat` | 显示进程状态 + 日志最后 10 行 |

## 故障排查

| 现象 | 原因与处理 |
|---|---|
| 按键没有嘟声 | 服务没在运行 → 启动或重启.bat |
| 按下时低音长嘟 | 麦克风打开失败 → 检查耳机/麦克风连接、是否被其他应用独占 |
| 有嘟声但没出字 | `查看状态.bat` 看日志：`未收集到音频`=麦克风问题；`空结果`=说话太短/太小声 |
| 出字但没粘贴到目标窗口 | 确认光标在输入框里；个别终端不认 Ctrl+V，改用支持粘贴的终端 |

日志文件为同目录 `run.log`，包含每次识别的文本、音频峰值、耗时，方便定位。

## 工程上的三个坑（为什么会写成这样）

1. **`keyboard.on_release` 在部分 Windows 机器上永远不触发**（`on_press` 正常）。改用 `keyboard.hook` 自己按 `event_type` 分发 down/up。
2. **ctypes 手写剪贴板在 x64 下句柄被截断**，`SetClipboardData` 静默失败（校验读回为空）。用 pyperclip。
3. **常驻 PortAudio 音频流在麦克风拔插后直接失效**（回调归零且不报错）。改为每次按下时新建流、松开即关，顺带解决了设备热切换问题。

另外测过 Windows 自带的方案都不适合此场景：Win+H 语音输入依赖云端；SAPI 离线听写（Win7 时代引擎）识别质量不可用；WinRT `SpeechRecognizer` 离线听写在部分系统上返回 `0x80045509`。

## 许可

- 代码：MIT
- 模型：遵循 [sherpa-onnx-paraformer-zh-2023-09-14](https://huggingface.co/csukuangfj/sherpa-onnx-paraformer-zh-2023-09-14) 原始许可（Apache-2.0）
