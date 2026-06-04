"""
手势识别控制系统 - 主程序入口

基于 MediaPipe Hands + 几何规则 + PyQt5
支持静态手势识别（数字1~4、OK、点赞、拳头、手掌张开）
和动态挥手检测，并将手势映射为键盘操作
"""
import sys
import os

# 将项目根目录加入 sys.path，确保模块导入正常
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.main_window import MainWindow
from PyQt5 import QtWidgets


def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")

    # 设置全局字体
    font = app.font()
    font.setFamily("Microsoft YaHei")
    font.setPointSize(9)
    app.setFont(font)

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
