from pynput.keyboard import Key, Controller


class ActionMapper:
    """手势到键盘操作的映射器"""

    # 默认映射表：手势名称 → 键盘操作
    DEFAULT_MAPPING = {
        "数字1": "left",        # PPT上一页
        "数字2": "right",       # PPT下一页
        "OK": "enter",          # 确认
        "点赞": "volume_up",    # 音量+
        "拳头": "volume_down",  # 音量-
        "手掌张开": "esc",      # 退出
        "向左挥手": "volume_down",
        "向右挥手": "volume_up",
    }

    # 键名到pynput Key对象的映射
    KEY_MAP = {
        "left": Key.left,
        "right": Key.right,
        "enter": Key.enter,
        "esc": Key.esc,
        "space": Key.space,
        "tab": Key.tab,
        "up": Key.up,
        "down": Key.down,
        "volume_up": Key.media_volume_up,
        "volume_down": Key.media_volume_down,
        "volume_mute": Key.media_volume_mute,
        "play_pause": Key.media_play_pause,
    }

    def __init__(self, mapping=None):
        """
        初始化操作映射器

        参数:
            mapping: 自定义映射字典，None则使用默认映射
        """
        self.keyboard = Controller()
        self.mapping = mapping or self.DEFAULT_MAPPING.copy()

    def execute(self, gesture):
        """
        根据手势触发对应键盘操作

        参数:
            gesture: 手势名称字符串

        返回:
            str or None: 执行的操作名称，未映射则返回None
        """
        if gesture not in self.mapping:
            return None

        action_name = self.mapping[gesture]
        key = self.KEY_MAP.get(action_name)

        if key is None:
            return None

        try:
            self.keyboard.tap(key)
            return action_name
        except Exception as e:
            print(f"操作执行失败: {e}")
            return None

    def update_mapping(self, new_mapping):
        """更新映射表"""
        self.mapping.update(new_mapping)

    def get_mapping_display(self):
        """获取用于界面显示的映射文本"""
        lines = []
        for gesture, action in self.mapping.items():
            # 将英文action转为中文显示
            cn_names = {
                "left": "← 左键(上一页)", "right": "→ 右键(下一页)",
                "enter": "↵ 回车", "esc": "Esc 退出",
                "volume_up": "🔊 音量+", "volume_down": "🔉 音量-",
                "volume_mute": "🔇 静音", "space": "空格",
                "up": "↑ 上", "down": "↓ 下",
                "play_pause": "⏯ 播放/暂停",
                "tab": "Tab",
            }
            display_name = cn_names.get(action, action)
            lines.append(f"{gesture} → {display_name}")
        return "\n".join(lines)
