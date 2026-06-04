import numpy as np


class WaveDetector:
    """动态挥手检测器，通过连续帧中手腕x坐标的变化检测左右挥手"""

    def __init__(self, buffer_size=10, movement_threshold=0.05):
        """
        初始化挥手检测器

        参数:
            buffer_size: 保存最近多少帧的手腕x坐标
            movement_threshold: 归一化移动阈值(相对图像宽度)，小于此值不算挥手
        """
        self.x_history = []
        self.buffer_size = buffer_size
        self.threshold = movement_threshold

    def update(self, wrist_x_normalized):
        """
        输入当前帧的手腕归一化x坐标，检测挥手动作

        参数:
            wrist_x_normalized: 手腕在图像中的相对x坐标(0~1)

        返回:
            str or None: "向右挥手" / "向左挥手" / None
        """
        self.x_history.append(wrist_x_normalized)
        if len(self.x_history) > self.buffer_size:
            self.x_history.pop(0)

        # 历史帧不足时不判断
        if len(self.x_history) < self.buffer_size:
            return None

        # 计算移动范围
        x_min = min(self.x_history)
        x_max = max(self.x_history)
        if (x_max - x_min) < self.threshold:
            return None  # 移动幅度太小，不算挥手

        # 判断方向：比较前半段和后半段的平均值
        half = self.buffer_size // 2
        first_half_avg = np.mean(self.x_history[:half])
        second_half_avg = np.mean(self.x_history[half:])

        if first_half_avg < second_half_avg:
            return "向右挥手"
        else:
            return "向左挥手"

    def reset(self):
        """清空历史缓冲"""
        self.x_history.clear()
