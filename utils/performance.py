import cv2


class PerformanceOptimizer:
    """性能优化器，针对低配置设备调整检测参数"""

    # 三档性能配置
    CONFIGS = {
        "high": {
            "label": "高精度",
            "resize_ratio": 1.0,       # 原始分辨率
            "detect_interval": 1,      # 每帧都检测
            "max_hands": 2,            # 双手检测
            "min_confidence": 0.7,     # 高置信度阈值
        },
        "medium": {
            "label": "均衡",
            "resize_ratio": 0.6,       # 缩放到60%
            "detect_interval": 2,      # 隔帧检测
            "max_hands": 1,            # 单手检测
            "min_confidence": 0.5,
        },
        "low": {
            "label": "低配优化",
            "resize_ratio": 0.4,       # 缩放到40%
            "detect_interval": 3,      # 每3帧检测一次
            "max_hands": 1,
            "min_confidence": 0.3,
        },
    }

    def __init__(self, level="medium"):
        """
        初始化性能优化器

        参数:
            level: 性能级别 "high" / "medium" / "low"
        """
        self.level = level
        self.config = self.CONFIGS.get(level, self.CONFIGS["medium"])
        self.frame_counter = 0

    def should_detect(self):
        """
        判断当前帧是否需要执行检测

        返回:
            bool: True=需要检测, False=跳过
        """
        self.frame_counter += 1
        interval = self.config["detect_interval"]
        if interval <= 1:
            return True
        return self.frame_counter % interval == 0

    def resize_frame(self, frame):
        """
        按配置缩放帧图像

        参数:
            frame: BGR格式的numpy图像

        返回:
            缩放后的图像
        """
        ratio = self.config["resize_ratio"]
        if ratio >= 1.0:
            return frame
        h, w = frame.shape[:2]
        new_w, new_h = int(w * ratio), int(h * ratio)
        return cv2.resize(frame, (new_w, new_h))

    def get_scale_ratio(self):
        """获取当前缩放比例"""
        return self.config["resize_ratio"]

    def set_level(self, level):
        """切换性能级别"""
        if level in self.CONFIGS:
            self.level = level
            self.config = self.CONFIGS[level]
            self.frame_counter = 0

    def get_detect_confidence(self):
        """获取当前配置的检测置信度"""
        return self.config["min_confidence"]

    def get_max_hands(self):
        """获取当前配置的最大检测手数"""
        return self.config["max_hands"]
