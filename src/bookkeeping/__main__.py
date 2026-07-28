#!/usr/bin/env python3
"""黑马记账 - 程序入口。"""

import sys
from pathlib import Path

# 确保 src 目录在 sys.path 中
_src_dir = Path(__file__).resolve().parent.parent
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

from bookkeeping.database.connection import init_database
from bookkeeping.main_window import MainWindow


def main() -> None:
    init_database()

    app = QApplication(sys.argv)
    app.setApplicationName("黑马记账")
    app.setApplicationDisplayName("黑马记账")
    app.setStyle("Fusion")

    # 中文字体
    from PySide6.QtGui import QFont
    font = QFont("Microsoft YaHei UI", 9)
    app.setFont(font)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
