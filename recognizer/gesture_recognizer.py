import numpy as np


class GestureRecognizer:
    """基于关键点几何规则的静态手势识别器"""

    # 支持的手势列表（用于界面显示等）
    SUPPORTED_GESTURES = [
        "拳头", "手掌张开", "数字1", "数字2", "数字3", "数字4",
        "OK", "点赞",
    ]

    def recognize(self, positions):
        """
        根据21个手部关键点识别手势

        参数:
            positions: 字典 {id: (x, y)}，包含21个关键点的像素坐标

        返回:
            str: 识别出的手势名称
        """
        if not positions or 4 not in positions or 8 not in positions:
            return "未检测到手"

        # 判断每根手指是否伸直
        fingers_up = [
            self._is_thumb_up(positions),       # 拇指
            positions[8][1] < positions[6][1],   # 食指：指尖y < PIP关节y
            positions[12][1] < positions[10][1], # 中指
            positions[16][1] < positions[14][1], # 无名指
            positions[20][1] < positions[18][1], # 小指
        ]
        count_up = sum(fingers_up)

        # ----- 特定手势判断（按优先级排列） -----

        # OK手势：拇指尖和食指尖距离很近，且中指/无名指/小指伸直
        dist_thumb_index = self._distance(positions[4], positions[8])
        norm = self._distance(positions[0], positions[9])  # 手腕到中指MCP作为归一化参考
        if dist_thumb_index < 0.2 * norm and fingers_up[2] and fingers_up[3] and fingers_up[4]:
            return "OK"

        # 拳头：0个手指竖起
        if count_up == 0:
            return "拳头"

        # 点赞：只有拇指竖起
        if fingers_up[0] and count_up == 1:
            return "点赞"

        # 数字1：只有食指竖起
        if count_up == 1 and fingers_up[1]:
            return "数字1"

        # 数字2：食指+中指竖起
        if count_up == 2 and fingers_up[1] and fingers_up[2]:
            return "数字2"

        # 数字3：食指+中指+无名指竖起
        if count_up == 3 and fingers_up[1] and fingers_up[2] and fingers_up[3]:
            return "数字3"

        # 数字4：除拇指外四指竖起
        if count_up == 4 and fingers_up[1] and fingers_up[2] and fingers_up[3] and fingers_up[4]:
            return "数字4"

        # 手掌张开：5个手指竖起
        if count_up == 5:
            return "手掌张开"

        # 兜底：显示竖起手指数
        return f"{count_up}指"

    def _is_thumb_up(self, positions):
        """
        判断拇指是否竖起

        使用拇指尖与拇指IP关节的y坐标比较，
        并辅助x坐标偏移判断以增加鲁棒性
        """
        # 基本判断：拇指尖在IP关节上方(y更小)
        y_check = positions[4][1] < positions[3][1]

        # 辅助判断：拇指尖偏离手掌中心的程度
        # 拇指尖到手腕的x距离 > 拇指IP到手腕的x距离 → 拇指伸展
        palm_center_x = (positions[0][0] + positions[9][0]) / 2
        thumb_tip_dist = abs(positions[4][0] - palm_center_x)
        thumb_ip_dist = abs(positions[3][0] - palm_center_x)
        x_check = thumb_tip_dist > thumb_ip_dist

        # 两个条件满足任一即判定拇指竖起（宽松模式，减少漏检）
        return y_check or x_check

    @staticmethod
    def _distance(p1, p2):
        """计算两点之间的欧氏距离"""
        return ((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2) ** 0.5
