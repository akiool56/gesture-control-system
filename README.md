# Gesture Control System 🖐️

基于机器视觉的手势识别控制系统，用普通摄像头实时识别手势，映射为键盘操作，实现无接触操控。

[English](README_EN.md) | 中文

---

## ✨ 功能特性

- **静态手势识别**：数字 1~4、OK、👍 点赞、✊ 拳头、🖐️ 手掌张开
- **动态手势识别**：👋 向左/向右挥手（带持续显示机制）
- **手势→操作映射**：识别手势后自动触发键盘操作（PPT 翻页、音量调节等）
- **实时可视化**：摄像头画面 + 手部 21 关键点标注 + 手势标签 + 操作日志
- **三档性能模式**：高精度 / 均衡 / 低配优化，普通 CPU 笔记本可流畅运行（≥ 25 FPS）
- **防抖机制**：手势稳定 5 帧后才触发，避免误操作
- **中文界面**：完整中文 GUI，中文手势名称显示

---

## 📋 手势映射表

| 手势 | 键盘操作 | 功能 |
|------|---------|------|
| ☝️ 数字 1（食指） | `←` Left | PPT 上一页 |
| ✌️ 数字 2（食指+中指） | `→` Right | PPT 下一页 |
| 👌 OK 手势 | `Enter` | 确认 / 开始 |
| 👍 点赞 | `Volume +` | 音量增加 |
| ✊ 拳头 | `Volume -` | 音量减少 |
| 🖐️ 手掌张开 | `Esc` | 退出 / 结束 |
| 👋 向左挥手 | `Volume -` | 音量减少 |
| 👋 向右挥手 | `Volume +` | 音量增加 |

> 💡 映射关系可在 `optimizer/action_mapper.py` 中自定义修改。

---

## 🛠️ 技术栈

| 组件 | 用途 |
|------|------|
| **Python 3.10+** | 开发语言 |
| **MediaPipe 0.10.30+** (Tasks API) | 手部 21 个 3D 关键点检测 |
| **OpenCV** | 摄像头读取、图像预处理、标注绘制 |
| **NumPy** | 坐标计算 |
| **PyQt5** | 图形界面 |
| **pynput** | 模拟键盘操作 |

> ⚠️ **注意**：本项目适配 MediaPipe Tasks API (0.10.30+)，旧版教程中使用的 `mp.solutions` 已在该版本中移除。详见[技术说明](#技术说明)。

---

## 🚀 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/your-username/gesture-control-system.git
cd gesture-control-system
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

或使用清华镜像加速：

```bash
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
```

### 3. 运行程序

```bash
python main.py
```

### 4. 使用方法

1. 启动程序后点击「▶ 启动摄像头」
2. 对着摄像头做出手势
3. 手势稳定约 0.2 秒后自动触发对应操作
4. 打开 PPT 可测试翻页，观察系统音量条可测试音量调节

---

## 📁 项目结构

```
gesture-control-system/
├── main.py                     # 程序入口
├── requirements.txt            # 依赖列表
├── README.md
├── LICENSE
├── .gitignore
│
├── gui/
│   ├── __init__.py
│   └── main_window.py         # PyQt5 主窗口（界面 + 实时识别逻辑）
│
├── detectors/
│   ├── __init__.py
│   └── hand_detector.py       # 手部关键点检测器（MediaPipe Tasks API 封装）
│
├── recognizer/
│   ├── __init__.py
│   ├── gesture_recognizer.py  # 静态手势识别（几何规则判断）
│   └── wave_detector.py       # 动态挥手检测（滑动窗口 + hold 机制）
│
├── optimizer/
│   ├── __init__.py
│   └── action_mapper.py       # 手势 → 键盘操作映射器
│
└── utils/
    ├── __init__.py
    └── performance.py         # 性能优化配置
```

---

## ⚙️ 性能模式

| 模式 | 缩放比 | 检测频率 | 适用设备 |
|------|--------|----------|----------|
| 🎯 高精度 | 100% | 每帧 | 性能较好的电脑 |
| ⚖️ 均衡（推荐） | 65% | 隔帧 | 普通笔记本 |
| ⚡ 低配优化 | 45% | 隔帧 | 低配 / 老旧电脑 |

切换方式：界面左下角「性能模式」下拉框选择后即时生效。

---

## 🔧 技术说明

### MediaPipe Tasks API 迁移

MediaPipe 从 0.10.30 版本开始移除了 `mp.solutions` 接口，全面迁移至 **Tasks API**。本项目已完全适配新 API：

```python
# ❌ 旧版（已废弃）
import mediapipe as mp
with mp.solutions.hands.Hands() as hands:
    ...

# ✅ 新版（本项目使用）
from mediapipe.tasks.python.vision import HandLandmarker, HandLandmarkerOptions
from mediapipe.tasks.python import BaseOptions

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
    running_mode=RunningMode.VIDEO,
    num_hands=1,
)
detector = HandLandmarker.create_from_options(options)
```

### 手势识别原理

1. **手部检测**：MediaPipe HandLandmarker 返回每只手 21 个关键点（手腕 1 个 + 每根手指 4 个）
2. **手指状态判断**：比较指尖 vs 指关节的 y 坐标（食指~小指）；比较拇指尖 vs 掌心距离（拇指）
3. **手势分类**：基于手指伸展状态的几何规则，按优先级匹配（OK > 点赞 > 拳头 > 手掌张开 > 数字手势）
4. **动态手势**：通过滑动窗口追踪手腕 x 坐标变化，判断挥手方向

---

## 🐛 常见问题

### `No module named 'cv2'`
使用安装了依赖的 Python 环境运行：
```bash
# Windows
C:\Users\YourName\AppData\Local\Python\pythoncore-3.14-64\python.exe main.py
```

### `module 'mediapipe' has no attribute 'solutions'`
安装的 MediaPipe ≥ 0.10.30，已移除 `mp.solutions`。请确保使用本项目最新代码（已适配 Tasks API）。

### 摄像头无法打开
- 检查摄像头是否被其他程序占用（微信、QQ、浏览器等）
- 尝试修改 `gui/main_window.py` 中 `cv2.VideoCapture(0)` 的参数为 `1` 或 `2`

### 中文显示为方块/问号
程序已内置 PIL 绘制中文的解决方案，如遇问题请提交 Issue。

---

## 📝 TODO

- [ ] 支持双手手势
- [ ] 手势映射图形化配置界面
- [ ] 更多手势类型（用 ML 分类器替代规则判断）
- [ ] 打包为可执行文件（PyInstaller）
- [ ] 支持更多操作系统（macOS、Linux）

---

## 📄 许可证

[MIT License](LICENSE)

---

## 🙏 致谢

- [Google MediaPipe](https://developers.google.com/mediapipe) — 提供优秀的手部关键点检测模型
- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) — GUI 框架
- [pynput](https://pynput.readthedocs.io/) — 键盘模拟

---

## 📬 联系

如有问题或建议，欢迎提交 [Issue](https://github.com/your-username/gesture-control-system/issues) 或 Pull Request！
