import sys
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QTimer, Qt

import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    HandLandmarker, HandLandmarkerOptions,
    RunningMode
)
from mediapipe.tasks.python.vision import drawing_utils as mp_draw

from pynput.keyboard import Key, Controller


# ==================== 中文绘制工具 ====================

def put_chinese_text(img, text, position, font_size=28, color=(0, 255, 0)):
    """用 PIL 在 OpenCV 图像上绘制中文文字"""
    pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_img)

    # 尝试多个中文字体路径
    font_paths = [
        "C:/Windows/Fonts/msyh.ttc",       # 微软雅黑
        "C:/Windows/Fonts/simhei.ttf",      # 黑体
        "C:/Windows/Fonts/simsun.ttc",      # 宋体
    ]
    font = None
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, font_size)
                break
            except Exception:
                continue
    if font is None:
        font = ImageFont.load_default()

    draw.text(position, text, font=font, fill=color[::-1])  # BGR→RGB
    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)


# ==================== 手势识别与检测类 ====================

class HandDetector:
    """手部关键点检测器（适配 MediaPipe Tasks API）"""
    def __init__(self, max_hands=1, detect_conf=0.5, track_conf=0.5):
        model_path = os.path.join(
            os.path.dirname(mp.__file__), 'hand_landmarker.task'
        )
        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detect_conf,
            min_tracking_confidence=track_conf,
        )
        self.detector = HandLandmarker.create_from_options(options)
        self.last_results = None
        self.img_h, self.img_w = None, None

    def process(self, img, draw=True):
        self.img_h, self.img_w = img.shape[:2]
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        )
        ts_ms = int(cv2.getTickCount() / cv2.getTickFrequency() * 1000)
        self.last_results = self.detector.detect_for_video(mp_image, ts_ms)

        hands_list = []
        if self.last_results and self.last_results.hand_landmarks:
            for hand_landmarks in self.last_results.hand_landmarks:
                if draw:
                    mp_draw.draw_landmarks(
                        img,
                        hand_landmarks,
                        mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS,
                        mp_draw.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                        mp_draw.DrawingSpec(color=(255, 255, 0), thickness=2),
                    )
                hands_list.append(hand_landmarks)
        return hands_list

    def get_positions(self, hand_landmarks):
        if not hand_landmarks or self.img_w is None:
            return {}
        pos = {}
        for i, lm in enumerate(hand_landmarks):
            pos[i] = (lm.x, lm.y)  # 保留归一化坐标
        return pos

    def get_pixel_positions(self, hand_landmarks):
        """获取像素坐标（用于绘制等）"""
        if not hand_landmarks or self.img_w is None:
            return {}
        pos = {}
        for i, lm in enumerate(hand_landmarks):
            pos[i] = (int(lm.x * self.img_w), int(lm.y * self.img_h))
        return pos

    def close(self):
        try:
            self.detector.close()
        except Exception:
            pass


class GestureRecognizer:
    """静态手势识别器 — 改进版"""

    def recognize(self, positions, handedness="Right"):
        """
        用归一化坐标判断手势，更精准
        positions: {id: (norm_x, norm_y)} 归一化坐标
        handedness: "Right" 或 "Left"，影响拇指判断
        """
        if not positions or 4 not in positions or 0 not in positions:
            return "未检测到手"

        # 计算手掌参考尺寸（腕部到中指根的距离）
        palm_size = self._dist(positions[0], positions[9])
        if palm_size < 0.01:
            return "未检测到手"

        # ---- 判断每根手指是否伸展 ----
        # 拇指：根据左右手采用不同判断逻辑
        # 右手：拇指伸展时 tip(4) 的 x > ip(3) 的 x（在画面中，因为镜像，实际上相反）
        # 用 thumb_tip 到掌心(9) 的距离 vs thumb_ip 到掌心的距离
        thumb_tip_dist = self._dist(positions[4], positions[9])
        thumb_ip_dist = self._dist(positions[3], positions[9])
        thumb_extended = thumb_tip_dist > thumb_ip_dist * 1.1

        # 其他四指：tip 的 y < pip 的 y（y 轴向下，tip 在上方 = 伸展）
        index_extended = positions[8][1] < positions[6][1]
        middle_extended = positions[12][1] < positions[10][1]
        ring_extended = positions[16][1] < positions[14][1]
        pinky_extended = positions[20][1] < positions[18][1]

        fingers_up = [thumb_extended, index_extended, middle_extended,
                      ring_extended, pinky_extended]
        cnt = sum(fingers_up)

        # ---- 手势判定（优先级从高到低）----

        # OK 手势：拇指尖和食指尖距离很近，其他三指伸展
        thumb_index_dist = self._dist(positions[4], positions[8])
        if thumb_index_dist < palm_size * 0.35 and middle_extended and ring_extended and pinky_extended:
            return "OK"

        # 点赞：拇指伸展且朝上（tip 高于 IP 关节），其他手指不必严格收拢
        # 关键判定：拇指尖 y 明显高于拇指 IP（朝上），且拇指尖远离掌心
        thumb_tip_above_ip = positions[4][1] < positions[3][1]  # tip 在 IP 上方
        thumb_tip_above_mcp = positions[4][1] < positions[2][1]  # tip 在 MCP 上方
        if thumb_extended and thumb_tip_above_ip and thumb_tip_above_mcp:
            # 拇指朝上，只要其他手指没全伸展就算点赞
            other_extended = sum([index_extended, middle_extended, ring_extended, pinky_extended])
            if other_extended <= 2:
                return "点赞"

        # 拳头：所有手指都收拢
        if cnt == 0:
            return "拳头"

        # 手掌张开：5指全伸展
        if cnt == 5:
            return "手掌张开"

        # 数字1：仅食指伸展
        if index_extended and not middle_extended and not ring_extended and not pinky_extended and not thumb_extended:
            return "数字1"

        # 数字2：食指+中指伸展
        if index_extended and middle_extended and not ring_extended and not pinky_extended:
            return "数字2"

        # 数字3：食指+中指+无名指伸展
        if index_extended and middle_extended and ring_extended and not pinky_extended:
            return "数字3"

        # 数字4：4指伸展（不含拇指）
        if index_extended and middle_extended and ring_extended and pinky_extended and not thumb_extended:
            return "数字4"

        # 兜底
        if cnt >= 4:
            return "手掌张开"
        return f"{cnt}指"

    @staticmethod
    def _dist(p1, p2):
        return ((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2) ** 0.5


class WaveDetector:
    """动态挥手检测器 — 带持续显示"""
    def __init__(self, buf=10, thresh=0.05, hold_ms=1000):
        self.history = []
        self.buf = buf
        self.thresh = thresh
        self.hold_ms = hold_ms       # 挥手后持续显示时长（毫秒）
        self._last_wave = None       # 上次检测到的挥手方向
        self._wave_time = 0          # 挥手检测到的时间戳（ms）

    def update(self, wrist_x):
        now = int(cv2.getTickCount() / cv2.getTickFrequency() * 1000)

        # 如果在持续显示期内，继续返回上次挥手方向
        if self._last_wave and (now - self._wave_time) < self.hold_ms:
            # 持续期内继续采集数据但不再覆盖结果
            self.history.append(wrist_x)
            if len(self.history) > self.buf:
                self.history.pop(0)
            return self._last_wave

        # 持续期结束，清空上次记录
        if self._last_wave and (now - self._wave_time) >= self.hold_ms:
            self._last_wave = None
            self.history.clear()

        # 正常检测逻辑
        self.history.append(wrist_x)
        if len(self.history) > self.buf:
            self.history.pop(0)
        if len(self.history) < self.buf:
            return None
        if max(self.history) - min(self.history) < self.thresh:
            return None

        half = self.buf // 2
        if np.mean(self.history[:half]) < np.mean(self.history[half:]):
            result = "向右挥手"
        else:
            result = "向左挥手"

        # 检测到挥手，记录方向和时间，清空缓冲
        self._last_wave = result
        self._wave_time = now
        self.history.clear()
        return result

    def reset(self):
        self.history.clear()
        self._last_wave = None
        self._wave_time = 0


class ActionMapper:
    """手势-操作映射器"""
    def __init__(self):
        self.keyboard = Controller()
        self.mapping = {
            "数字1":     Key.left,
            "数字2":     Key.right,
            "OK":        Key.enter,
            "点赞":      "volume_up",
            "拳头":      "volume_down",
            "手掌张开":  Key.esc,
            "向左挥手":  "volume_down",
            "向右挥手":  "volume_up",
        }

    def execute(self, gesture):
        if gesture not in self.mapping:
            return None
        action = self.mapping[gesture]
        try:
            if isinstance(action, Key):
                self.keyboard.tap(action)
            elif action == "volume_up":
                self.keyboard.tap(Key.media_volume_up)
            elif action == "volume_down":
                self.keyboard.tap(Key.media_volume_down)
            return action
        except Exception as e:
            print(f"操作错误: {e}")
            return None


# ==================== PyQt5 主窗口 ====================

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("手势识别控制系统")
        self.setGeometry(100, 100, 1300, 780)

        # 初始化识别模块
        self.detector = HandDetector(max_hands=1, detect_conf=0.5, track_conf=0.5)
        self.recognizer = GestureRecognizer()
        self.wave_detector = WaveDetector(buf=8, thresh=0.04)
        self.mapper = ActionMapper()

        # 状态变量
        self.cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.frame_cnt = 0
        self.current_gesture = "无"
        self.gesture_stable_count = 0
        self.last_triggered_gesture = None
        self.performance = "medium"
        self.last_positions = None
        self._closed = False  # 防止重复关闭

        self.init_ui()

    def init_ui(self):
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        main_layout = QtWidgets.QHBoxLayout(central)
        main_layout.setSpacing(10)

        # ========== 左侧控制面板 ==========
        left_panel = QtWidgets.QVBoxLayout()
        left_panel.setAlignment(Qt.AlignTop)

        # 摄像头控制
        cam_group = QtWidgets.QGroupBox("📹 摄像头控制")
        cam_layout = QtWidgets.QVBoxLayout()
        self.btn_start = QtWidgets.QPushButton("▶ 启动摄像头")
        self.btn_start.setMinimumHeight(36)
        self.btn_start.clicked.connect(self.toggle_camera)
        cam_layout.addWidget(self.btn_start)

        self.btn_exit = QtWidgets.QPushButton("🚪 退出程序")
        self.btn_exit.setMinimumHeight(36)
        self.btn_exit.setStyleSheet(
            "QPushButton { background-color: #d9534f; color: white; font-weight: bold; }"
            "QPushButton:hover { background-color: #c9302c; }")
        self.btn_exit.clicked.connect(self.safe_exit)
        cam_layout.addWidget(self.btn_exit)

        cam_group.setLayout(cam_layout)
        left_panel.addWidget(cam_group)

        # 性能模式
        perf_group = QtWidgets.QGroupBox("⚙ 性能模式")
        perf_layout = QtWidgets.QVBoxLayout()
        self.cb_perf = QtWidgets.QComboBox()
        self.cb_perf.addItems(["高精度", "均衡 (推荐)", "低配优化"])
        self.cb_perf.setCurrentIndex(1)
        self.cb_perf.currentIndexChanged.connect(self.change_performance)
        perf_layout.addWidget(QtWidgets.QLabel("选择适合你电脑的配置:"))
        perf_layout.addWidget(self.cb_perf)
        perf_group.setLayout(perf_layout)
        left_panel.addWidget(perf_group)

        # 手势映射说明 — 加大字体和图标
        map_group = QtWidgets.QGroupBox("🎯 手势操作说明")
        map_layout = QtWidgets.QVBoxLayout()
        gestures_info = [
            ("☝️ 伸出食指", "← 上一页(PPT)"),
            ("✌️ 伸出两指", "→ 下一页(PPT)"),
            ("👌 OK手势", "↵ 回车确认"),
            ("👍 点赞", "🔊 音量+"),
            ("✊ 握拳", "🔉 音量-"),
            ("🖐️ 张开手掌", "Esc 退出全屏"),
            ("👋 向左挥手", "🔉 音量-"),
            ("👋 向右挥手", "🔊 音量+"),
        ]
        for gesture, action in gestures_info:
            row = QtWidgets.QHBoxLayout()
            g_label = QtWidgets.QLabel(gesture)
            g_label.setStyleSheet("font-size: 14px; font-weight: bold;")
            g_label.setMinimumWidth(130)
            a_label = QtWidgets.QLabel(action)
            a_label.setStyleSheet("font-size: 13px; color: #2a6; font-weight: bold;")
            row.addWidget(g_label)
            row.addWidget(a_label)
            row.addStretch()
            map_layout.addLayout(row)

        map_group.setLayout(map_layout)
        left_panel.addWidget(map_group)

        self.btn_reset = QtWidgets.QPushButton("🔄 重置挥手缓冲")
        self.btn_reset.clicked.connect(self.reset_wave)
        left_panel.addWidget(self.btn_reset)

        left_panel.addStretch()
        main_layout.addLayout(left_panel, stretch=2)

        # ========== 中间视频区域 ==========
        mid_panel = QtWidgets.QVBoxLayout()
        self.video_label = QtWidgets.QLabel("🖐️ 摄像头未开启\n请点击左侧「启动摄像头」")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setStyleSheet(
            "border: 2px solid #aaa; background: #222; color: #aaa; font-size: 16px;")
        self.video_label.setMinimumSize(640, 480)
        mid_panel.addWidget(self.video_label, stretch=1)

        self.status_label = QtWidgets.QLabel("就绪 | 性能模式: 均衡")
        self.status_label.setStyleSheet("color: gray; padding: 4px; font-size: 13px;")
        mid_panel.addWidget(self.status_label)
        main_layout.addLayout(mid_panel, stretch=4)

        # ========== 右侧日志面板 ==========
        right_panel = QtWidgets.QVBoxLayout()

        self.gesture_label = QtWidgets.QLabel("当前手势: 无")
        self.gesture_label.setStyleSheet(
            "font-size: 22px; font-weight: bold; padding: 8px; color: #333;")
        right_panel.addWidget(self.gesture_label)

        self.action_label = QtWidgets.QLabel("最近操作: 无")
        self.action_label.setStyleSheet(
            "font-size: 15px; color: #2a6; padding: 4px; font-weight: bold;")
        right_panel.addWidget(self.action_label)

        log_group = QtWidgets.QGroupBox("📋 操作日志")
        log_layout = QtWidgets.QVBoxLayout()
        self.log_text = QtWidgets.QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(300)
        self.log_text.setStyleSheet("font-size: 12px;")
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        right_panel.addWidget(log_group)

        right_panel.addStretch()
        main_layout.addLayout(right_panel, stretch=2)

    # ========== 安全退出 ==========
    def safe_exit(self):
        """安全退出程序，释放所有资源"""
        if self._closed:
            return
        self._closed = True
        # 先停计时器，停止回调
        if self.timer.isActive():
            self.timer.stop()
        # 释放摄像头
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None
        # MediaPipe detector.close() 可能阻塞，放子线程里
        import threading
        def _close_detector():
            try:
                self.detector.close()
            except Exception:
                pass
        t = threading.Thread(target=_close_detector, daemon=True)
        t.start()
        # 强制退出，不等子线程
        os._exit(0)

    def closeEvent(self, event):
        """窗口关闭事件 — 和 safe_exit 同样逻辑"""
        if self._closed:
            event.accept()
            return
        self._closed = True
        if self.timer.isActive():
            self.timer.stop()
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None
        import threading
        def _close_detector():
            try:
                self.detector.close()
            except Exception:
                pass
        t = threading.Thread(target=_close_detector, daemon=True)
        t.start()
        event.accept()
        os._exit(0)

    # ========== 功能函数 ==========
    def toggle_camera(self):
        if self.timer.isActive():
            self.timer.stop()
            if self.cap:
                self.cap.release()
                self.cap = None
            self.btn_start.setText("▶ 启动摄像头")
            self.status_label.setText("摄像头已停止")
            self.video_label.setText("🖐️ 摄像头已关闭")
            self.video_label.setStyleSheet(
                "border: 2px solid #aaa; background: #f0f0f0; color: #666; font-size: 16px;")
        else:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                self.status_label.setText("❌ 无法打开摄像头，请检查设备")
                return
            self.timer.start(33)
            self.btn_start.setText("⏹ 停止摄像头")
            self.status_label.setText(
                "运行中... | 性能模式: " +
                {"high": "高精度", "medium": "均衡", "low": "低配优化"}.get(self.performance, "均衡"))

    def change_performance(self, idx):
        modes = {0: "high", 1: "medium", 2: "low"}
        lbls = {0: "高精度", 1: "均衡", 2: "低配优化"}
        self.performance = modes[idx]
        if self.timer.isActive():
            self.status_label.setText(f"运行中... | 性能模式: {lbls[idx]}")

    def reset_wave(self):
        self.wave_detector.reset()
        self.log_text.append("🔄 挥手检测缓冲已重置")

    def update_frame(self):
        if self.cap is None or self._closed:
            return
        ret, frame = self.cap.read()
        if not ret:
            return
        self.frame_cnt += 1

        # 性能缩放
        scale_map = {"high": 1.0, "medium": 0.65, "low": 0.45}
        scale = scale_map.get(self.performance, 0.65)

        if scale < 1.0:
            small = cv2.resize(frame,
                (int(frame.shape[1] * scale), int(frame.shape[0] * scale)))
        else:
            small = frame

        # 隔帧检测（性能优化）
        detect_now = not (
            self.performance in ("medium", "low") and self.frame_cnt % 2 != 0
        )

        gesture = "无"
        positions = self.last_positions

        if detect_now:
            hands = self.detector.process(small, draw=True)
            if hands:
                hand_lms = hands[0]
                # 用归一化坐标做手势识别（不受缩放影响）
                positions = self.detector.get_positions(hand_lms)

                self.last_positions = positions
                gesture = self.recognizer.recognize(positions)

                # 动态挥手检测
                if 0 in positions:
                    wave = self.wave_detector.update(positions[0][0])
                    if wave:
                        gesture = wave
            else:
                self.last_positions = None
        else:
            if positions:
                gesture = self.recognizer.recognize(positions)

        # 判断是否是挥手手势（动态手势）
        is_wave = gesture in ("向左挥手", "向右挥手")

        # 防抖逻辑：挥手手势由 WaveDetector 内部管理持续时间，不受 5 帧防抖约束
        if is_wave:
            # 挥手：立刻触发，不受稳定帧数限制
            self.current_gesture = gesture
            self.gesture_stable_count = 0
            if gesture != self.last_triggered_gesture:
                action = self.mapper.execute(gesture)
                if action:
                    action_name = {
                        Key.left: "← 上一页", Key.right: "→ 下一页",
                        Key.enter: "↵ 回车", Key.esc: "Esc 退出全屏",
                        "volume_up": "🔊 音量+", "volume_down": "🔉 音量-",
                    }.get(action, str(action))
                    self.log_text.append(f"✅ {gesture} → {action_name}")
                    self.action_label.setText(f"最近操作: {action_name}")
                self.last_triggered_gesture = gesture
        else:
            # 静态手势：5 帧防抖
            if gesture == self.current_gesture and gesture != "无":
                self.gesture_stable_count += 1
            else:
                self.current_gesture = gesture
                self.gesture_stable_count = 0

            TRIGGER_FRAMES = 5
            if (self.gesture_stable_count == TRIGGER_FRAMES
                    and gesture != "无"
                    and gesture != self.last_triggered_gesture):
                action = self.mapper.execute(gesture)
                if action:
                    action_name = {
                        Key.left: "← 上一页", Key.right: "→ 下一页",
                        Key.enter: "↵ 回车", Key.esc: "Esc 退出全屏",
                        "volume_up": "🔊 音量+", "volume_down": "🔉 音量-",
                    }.get(action, str(action))
                    self.log_text.append(f"✅ {gesture} → {action_name}")
                    self.action_label.setText(f"最近操作: {action_name}")
                self.last_triggered_gesture = gesture

            if gesture == "无":
                self.last_triggered_gesture = None

        # 叠加中文文字（用 PIL 绘制，不会出现问号）
        mode_labels = {"high": "高精度", "medium": "均衡", "low": "低配优化"}
        if gesture != "无":
            frame = put_chinese_text(frame, f"手势: {gesture}", (20, 20),
                                     font_size=32, color=(0, 255, 0))
        else:
            frame = put_chinese_text(frame, "手势: 未检测到", (20, 20),
                                     font_size=28, color=(128, 128, 128))
        frame = put_chinese_text(frame, f"模式: {mode_labels.get(self.performance, '均衡')}",
                                 (20, 60), font_size=20, color=(255, 200, 0))

        self.display_frame(frame)
        self.gesture_label.setText(f"当前手势: {gesture}")

    def display_frame(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        label_w = self.video_label.width()
        label_h = self.video_label.height()
        if label_w < 1 or label_h < 1:
            return
        scale = min(label_w / w, label_h / h)
        new_w, new_h = int(w * scale), int(h * scale)
        if new_w < 1 or new_h < 1:
            return
        resized = cv2.resize(rgb, (new_w, new_h))
        qimg = QtGui.QImage(resized.data, new_w, new_h,
                            new_w * ch, QtGui.QImage.Format_RGB888)
        self.video_label.setPixmap(QtGui.QPixmap.fromImage(qimg))


# ==================== 程序入口 ====================

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    font = app.font()
    font.setFamily("Microsoft YaHei")
    font.setPointSize(10)
    app.setFont(font)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())
