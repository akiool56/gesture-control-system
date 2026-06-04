# Gesture Control System 🖐️

A vision-based hand gesture recognition and control system that uses a regular webcam to recognize hand gestures in real-time and maps them to keyboard operations for touchless control.

中文 | [English](README.md)

---

## ✨ Features

- **Static gesture recognition**: Numbers 1–4, OK, 👍 thumbs up, ✊ fist, 🖐️ open palm
- **Dynamic gesture recognition**: 👋 wave left/right (with hold display mechanism)
- **Gesture-to-action mapping**: Recognized gestures automatically trigger keyboard actions (PPT navigation, volume control, etc.)
- **Real-time visualization**: Camera feed + 21 hand landmarks + gesture label + action log
- **Three performance modes**: High-accuracy / Balanced / Low-spec, runs smoothly on regular CPU laptops (≥ 25 FPS)
- **Debounce mechanism**: Actions trigger only after the gesture is stable for 5 frames

---

## 📋 Gesture Mapping

| Gesture | Key | Action |
|---------|-----|--------|
| ☝️ Number 1 (index finger) | `←` Left | PPT previous slide |
| ✌️ Number 2 (index + middle) | `→` Right | PPT next slide |
| 👌 OK gesture | `Enter` | Confirm |
| 👍 Thumbs up | `Volume +` | Volume up |
| ✊ Fist | `Volume -` | Volume down |
| 🖐️ Open palm | `Esc` | Exit |
| 👋 Wave left | `Volume -` | Volume down |
| 👋 Wave right | `Volume +` | Volume up |

> 💡 Mapping can be customized in `optimizer/action_mapper.py`.

---

## 🚀 Quick Start

```bash
git clone https://github.com/akiool56/gesture-control-system.git
cd gesture-control-system
pip install -r requirements.txt
python main.py
```

---

## 🛠️ Tech Stack

- **Python 3.10+**
- **MediaPipe 0.10.30+** (Tasks API) — Hand landmark detection (21 3D keypoints)
- **OpenCV** — Camera capture, image processing
- **PyQt5** — GUI framework
- **pynput** — Keyboard simulation
- **NumPy** — Coordinate computation

> ⚠️ This project uses the **MediaPipe Tasks API**. The legacy `mp.solutions` API has been removed in MediaPipe ≥ 0.10.30.

---

## 📁 Project Structure

```
gesture-control-system/
├── main.py                     # Entry point
├── gui/main_window.py          # PyQt5 main window
├── detectors/hand_detector.py  # Hand landmark detector (MediaPipe Tasks API)
├── recognizer/
│   ├── gesture_recognizer.py   # Static gesture recognition (geometric rules)
│   └── wave_detector.py        # Dynamic wave detection (sliding window)
├── optimizer/action_mapper.py  # Gesture → keyboard mapping
└── utils/performance.py        # Performance optimization config
```

---

## ⚙️ Performance Modes

| Mode | Scale | Detection | Target |
|------|-------|-----------|--------|
| 🎯 High Accuracy | 100% | Every frame | Powerful PC |
| ⚖️ Balanced (default) | 65% | Every 2nd frame | Regular laptop |
| ⚡ Low-spec | 45% | Every 2nd frame | Low-end / old laptop |

---

## 🔧 How It Works

1. **Hand detection**: MediaPipe HandLandmarker returns 21 keypoints per hand
2. **Finger state**: Compare fingertip vs. PIP joint y-coordinates; compare thumb tip distance to palm center
3. **Gesture classification**: Geometric rules based on finger states, priority matching (OK > Thumbs Up > Fist > Open Palm > Numbers)
4. **Dynamic gestures**: Track wrist x-coordinate changes via sliding window to detect wave direction

---

## 🐛 Troubleshooting

- **`No module named 'cv2'`**: Make sure you're using the correct Python environment
- **`module 'mediapipe' has no attribute 'solutions'`**: You have MediaPipe ≥ 0.10.30. This project has been fully adapted to the Tasks API
- **Camera not opening**: Check if another app is using it, or change `cv2.VideoCapture(0)` to `VideoCapture(1)`

---

## 📝 TODO

- [ ] Dual-hand gesture support
- [ ] Graphical gesture mapping configuration
- [ ] More gesture types (ML classifier instead of rules)
- [ ] Package as executable (PyInstaller)
- [ ] Cross-platform support (macOS, Linux)

---

## 📄 License

[MIT License](LICENSE)

---

## 🙏 Acknowledgements

- [Google MediaPipe](https://developers.google.com/mediapipe) — Hand landmark detection model
- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) — GUI framework
- [pynput](https://pynput.readthedocs.io/) — Keyboard simulation

---

## 📬 Contact

Found a bug or have a suggestion? Feel free to open an [Issue](https://github.com/akiool56/gesture-control-system/issues) or Pull Request!