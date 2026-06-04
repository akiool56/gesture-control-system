"""
手部关键点检测器 - 适配 MediaPipe Tasks API (0.10.30+)
使用归一化坐标进行手势识别，避免缩放干扰
"""
import os
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    HandLandmarker, HandLandmarkerOptions, RunningMode
)
from mediapipe.tasks.python.vision import drawing_utils as mp_draw


class HandDetector:
    """手部关键点检测器"""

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
        """获取归一化坐标 {id: (norm_x, norm_y)}，不受图像缩放影响"""
        if not hand_landmarks or self.img_w is None:
            return {}
        pos = {}
        for i, lm in enumerate(hand_landmarks):
            pos[i] = (lm.x, lm.y)
        return pos

    def get_pixel_positions(self, hand_landmarks):
        """获取像素坐标（用于绘制）"""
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
