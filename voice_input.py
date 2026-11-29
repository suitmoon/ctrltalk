import sys
import os
import time
import threading

import numpy as np
import sounddevice as sd
import winsound
import keyboard
import pyperclip

if sys.stdout is None:  # pythonw 且未重定向时, 给 print 一个可用对象
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
    sys.stderr = sys.stdout
sys.stdout.reconfigure(encoding="utf-8")

MODEL_DIR = os.environ.get("VOICE_MODEL_DIR", os.path.dirname(os.path.abspath(__file__)))
SAMPLE_RATE = 16000
HOTKEY = "right ctrl"

from sherpa_onnx import OfflineRecognizer


def pick_input_device():
    """选录音设备: 默认输入可能是 Voicemeeter 等虚拟设备(静音), 优先挑真实麦克风."""
    env = os.environ.get("VOICE_DEVICE", "")
    devs = sd.query_devices()
    if env:  # 指定索引或名字片段
        if env.isdigit() and int(env) < len(devs):
            return int(env), devs[int(env)]["name"]
        for i in range(len(devs)):
            d = devs[i]
            if d["max_input_channels"] > 0 and env.lower() in d["name"].lower():
                return i, d["name"]
        print(f"[设备] VOICE_DEVICE={env} 未找到, 回退自动选择", flush=True)
    for i in range(len(devs)):
        d = devs[i]
        n = d["name"]
        if d["max_input_channels"] <= 0 or "mapper" in n.lower():
            continue
        if any(k in n.lower() for k in ("voicemeeter", "virtual", "虚拟", "vb-audio")):
            continue
        return i, n
    return None, "系统默认"


INPUT_DEVICE, INPUT_NAME = pick_input_device()
print(f"录音设备: [{INPUT_DEVICE}] {INPUT_NAME}", flush=True)

print("加载模型中...", flush=True)
recognizer = OfflineRecognizer.from_paraformer(
    paraformer=MODEL_DIR + r"\model.int8.onnx",
    tokens=MODEL_DIR + r"\tokens.txt",
    num_threads=4,
)
print("模型就绪", flush=True)


def get_clipboard():
    return pyperclip.paste()


def set_clipboard(text):
    pyperclip.copy(text)


def recognize(samples):
    stream = recognizer.create_stream()
    stream.accept_waveform(SAMPLE_RATE, samples)
    recognizer.decode_stream(stream)
    return stream.result.text.strip()


state = {"recording": False, "chunks": [], "busy": False, "cb_total": 0, "cb_rec": 0, "stream": None}
lock = threading.Lock()


def audio_callback(indata, frames, t, status):
    try:
        with lock:
            state["cb_total"] += 1
            if state["recording"]:
                state["chunks"].append(indata.copy())
                state["cb_rec"] += 1
    except Exception as ex:
        print(f"[音频回调异常] {ex}", flush=True)


def on_press(e):
    if state["busy"] or e.name != HOTKEY:
        return
    with lock:
        if state["recording"]:
            return
        try:
            stream = sd.InputStream(
                samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=audio_callback,
                device=INPUT_DEVICE
            )
            stream.start()
        except Exception as ex:
            print(f"[开流失败] {ex}", flush=True)
            winsound.Beep(300, 300)
            return
        state["stream"] = stream
        state["recording"] = True
        state["chunks"] = []
        state["cb_rec"] = 0
    winsound.Beep(880, 120)
    print("[录音中] 说话... 松开右Ctrl结束", flush=True)


def on_release(e):
    if e.name != HOTKEY:
        return
    with lock:
        if not state["recording"]:
            return
        state["recording"] = False
        chunks = state["chunks"]
        state["chunks"] = []
        cbt, cbr = state["cb_total"], state["cb_rec"]
        stream = state.get("stream")
        state["stream"] = None
    try:
        if stream:
            stream.stop()
            stream.close()
    except Exception:
        pass
    print(f"[松开] 回调总数={cbt} 录音中回调={cbr} 块数={len(chunks)}", flush=True)
    winsound.Beep(600, 80)
    if not chunks:
        print("[未收集到音频] 可能麦克风被占用", flush=True)
        return
    state["busy"] = True
    audio = np.concatenate(chunks).reshape(-1)
    peak = float(np.abs(audio).max())
    t0 = time.time()
    try:
        text = recognize(audio)
    except Exception as ex:
        print(f"[识别出错] {ex}", flush=True)
        state["busy"] = False
        return
    dt = time.time() - t0
    state["busy"] = False
    if not text:
        print(f"[空结果] peak={peak:.3f} ({dt:.1f}s)", flush=True)
        return
    set_clipboard(text)
    time.sleep(0.05)
    check = get_clipboard()
    if check != text:
        print(f"[剪贴板校验失败] 期望[{text[:20]}] 实际[{check[:20]}]", flush=True)
    keyboard.send("ctrl+v")
    print(f"[已粘贴] {text}  (peak={peak:.3f} 识别耗时 {dt:.1f}s 音频 {len(audio)/SAMPLE_RATE:.1f}s)", flush=True)


def on_key_event(e):
    if e.name != HOTKEY:
        return
    if e.event_type == "down":
        on_press(e)
    elif e.event_type == "up":
        on_release(e)


keyboard.hook(on_key_event, suppress=False)

print(f"语音输入已启动: 按住[{HOTKEY}]说话, 松开自动粘贴到光标处. Ctrl+C退出", flush=True)
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    pass
