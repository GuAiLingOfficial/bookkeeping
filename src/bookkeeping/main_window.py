"""黑马记账主窗口。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPalette, QColor
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QPushButton,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QHBoxLayout,
    QLabel,
)

from bookkeeping.views.expense_list import ExpenseListView
from bookkeeping.views.statistics import StatisticsView
from bookkeeping.views.add_expense import RecordDialog
from bookkeeping.views.category_manager import CategoryManagerDialog
from bookkeeping.views.snake_game import SnakeGameDialog

# ── 主题样式表 ──

LIGHT_STYLE = """
QMainWindow, QWidget {
    background-color: #f5f6fa;
}
QGroupBox {
    font-weight: bold;
    border: 1px solid #dcdde1;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 14px;
    background-color: #ffffff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #2c3e50;
}
QTableWidget {
    background-color: #ffffff;
    alternate-background-color: #f8f9fa;
    border: 1px solid #dcdde1;
    border-radius: 6px;
    gridline-color: #ecf0f1;
    selection-background-color: #3498db;
    selection-color: white;
}
QTableWidget::item {
    padding: 4px 8px;
}
QHeaderView::section {
    background-color: #2c3e50;
    color: white;
    padding: 6px;
    font-weight: bold;
    border: none;
    border-right: 1px solid #34495e;
}
QComboBox {
    padding: 4px 8px;
    border: 1px solid #bdc3c7;
    border-radius: 4px;
    background: white;
    min-height: 22px;
}
QComboBox:hover {
    border-color: #3498db;
}
QLineEdit {
    padding: 4px 8px;
    border: 1px solid #bdc3c7;
    border-radius: 4px;
    background: white;
}
QLineEdit:focus {
    border-color: #3498db;
}
QPushButton {
    padding: 4px 12px;
    border-radius: 4px;
}
QTabWidget::pane {
    border: none;
    background: transparent;
}
QTabBar::tab {
    padding: 8px 20px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    background: #ecf0f1;
    color: #7f8c8d;
    font-weight: bold;
}
QTabBar::tab:selected {
    background: #3498db;
    color: white;
}
QTabBar::tab:hover:!selected {
    background: #d5dbdb;
}
QDoubleSpinBox {
    padding: 4px 8px;
    border: 1px solid #bdc3c7;
    border-radius: 4px;
    background: white;
}
QDateEdit {
    padding: 4px 8px;
    border: 1px solid #bdc3c7;
    border-radius: 4px;
    background: white;
}
QStatusBar {
    background: #2c3e50;
    color: white;
}
QLabel {
    color: #2c3e50;
}
"""

DARK_STYLE = """
QMainWindow, QWidget {
    background-color: #1a1a2e;
    color: #e0e0e0;
}
QGroupBox {
    font-weight: bold;
    border: 1px solid #2d2d44;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 14px;
    background-color: #16213e;
    color: #e0e0e0;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #a0a0b0;
}
QTableWidget {
    background-color: #1a1a2e;
    alternate-background-color: #16213e;
    border: 1px solid #2d2d44;
    border-radius: 6px;
    gridline-color: #2d2d44;
    selection-background-color: #0f3460;
    selection-color: white;
    color: #e0e0e0;
}
QTableWidget::item {
    padding: 4px 8px;
}
QHeaderView::section {
    background-color: #0f3460;
    color: #e0e0e0;
    padding: 6px;
    font-weight: bold;
    border: none;
    border-right: 1px solid #1a1a2e;
}
QComboBox {
    padding: 4px 8px;
    border: 1px solid #2d2d44;
    border-radius: 4px;
    background: #16213e;
    color: #e0e0e0;
    min-height: 22px;
}
QComboBox:hover {
    border-color: #e94560;
}
QComboBox QAbstractItemView {
    background: #16213e;
    color: #e0e0e0;
    selection-background-color: #0f3460;
}
QLineEdit {
    padding: 4px 8px;
    border: 1px solid #2d2d44;
    border-radius: 4px;
    background: #16213e;
    color: #e0e0e0;
}
QLineEdit:focus {
    border-color: #e94560;
}
QPushButton {
    padding: 4px 12px;
    border-radius: 4px;
    color: #e0e0e0;
}
QTabWidget::pane {
    border: none;
    background: transparent;
}
QTabBar::tab {
    padding: 8px 20px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    background: #16213e;
    color: #7f8c8d;
    font-weight: bold;
}
QTabBar::tab:selected {
    background: #e94560;
    color: white;
}
QTabBar::tab:hover:!selected {
    background: #2d2d44;
}
QDoubleSpinBox {
    padding: 4px 8px;
    border: 1px solid #2d2d44;
    border-radius: 4px;
    background: #16213e;
    color: #e0e0e0;
}
QDateEdit {
    padding: 4px 8px;
    border: 1px solid #2d2d44;
    border-radius: 4px;
    background: #16213e;
    color: #e0e0e0;
}
QDateEdit QCalendarWidget {
    background: #16213e;
    color: #e0e0e0;
}
QStatusBar {
    background: #0f3460;
    color: #a0a0b0;
}
QLabel {
    color: #e0e0e0;
}
QDialog {
    background: #1a1a2e;
}
"""


class MainWindow(QMainWindow):
    """应用主窗口。"""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("黑马记账")
        self.setMinimumSize(1000, 700)
        self._dark_mode = False
        self._snake_dialog: SnakeGameDialog | None = None
        self._setup_ui()
        self._apply_theme()

    def _setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # ── 顶栏：标题 + 操作按钮 ──
        top_bar = QHBoxLayout()

        title = QLabel("🐴 黑马记账")
        title.setStyleSheet("font-size: 22px; font-weight: bold; padding: 4px 0;")

        self.add_btn = QPushButton("＋ 记一笔")
        self.add_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #2ecc71;
                color: white;
                font-size: 15px;
                font-weight: bold;
                padding: 10px 30px;
                border: none;
                border-radius: 8px;
                min-width: 140px;
            }
            QPushButton:hover {
                background-color: #27ae60;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
            """
        )
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.clicked.connect(self._on_add_record)

        self.dark_btn = QPushButton("🌙 深色")
        self.dark_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #34495e;
                color: white;
                padding: 10px 18px;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2c3e50;
            }
            """
        )
        self.dark_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dark_btn.clicked.connect(self._toggle_dark_mode)

        top_bar.addWidget(title)
        top_bar.addStretch()
        top_bar.addWidget(self.dark_btn)
        top_bar.addSpacing(4)

        self.cat_btn = QPushButton("📂 分类管理")
        self.cat_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #9b59b6;
                color: white;
                padding: 10px 16px;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
            """
        )
        self.cat_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cat_btn.clicked.connect(self._on_manage_categories)
        top_bar.addWidget(self.cat_btn)

        self.snake_btn = QPushButton("🐍 贪吃蛇")
        self.snake_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #27ae60;
                color: white;
                padding: 10px 16px;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #219a52;
            }
            """
        )
        self.snake_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.snake_btn.clicked.connect(self._on_open_snake_game)
        top_bar.addWidget(self.snake_btn)

        top_bar.addSpacing(8)
        top_bar.addWidget(self.add_btn)

        layout.addLayout(top_bar)

        # ── 选项卡 ──
        self.tabs = QTabWidget()
        self.tabs.setFont(QFont("Microsoft YaHei UI", 10))

        self.expense_list_view = ExpenseListView()
        self.statistics_view = StatisticsView()

        self.tabs.addTab(self.expense_list_view, "📋 账单明细")
        self.tabs.addTab(self.statistics_view, "📊 统计图表")

        layout.addWidget(self.tabs)

        # ── 状态栏 ──
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    def _on_add_record(self) -> None:
        dialog = RecordDialog(self, mode=RecordDialog.MODE_ADD)
        if dialog.exec():
            self.status_bar.showMessage(f"已添加记录（ID: {dialog.result_id}）", 5000)
            self._refresh_views()

    def _on_manage_categories(self) -> None:
        """打开分类管理对话框，关闭后刷新。"""
        dialog = CategoryManagerDialog(self)
        if dialog.exec():
            self._refresh_views()
        else:
            # 也可能有修改（用户点了关闭，但可能已保存了修改）
            self._refresh_views()

    def _on_open_snake_game(self) -> None:
        """打开贪吃蛇小游戏（非模态，单实例）。"""
        if self._snake_dialog is not None and self._snake_dialog.isVisible():
            self._snake_dialog.raise_()
            self._snake_dialog.activateWindow()
            return
        self._snake_dialog = SnakeGameDialog(self)
        self._snake_dialog.show()

    def _toggle_dark_mode(self) -> None:
        self._dark_mode = not self._dark_mode
        self.dark_btn.setText("☀️ 浅色" if self._dark_mode else "🌙 深色")
        self._apply_theme()

    def _apply_theme(self) -> None:
        app = QApplication.instance()
        if app is None:
            return
        if self._dark_mode:
            app.setStyleSheet(DARK_STYLE)
        else:
            app.setStyleSheet(LIGHT_STYLE)

    def _refresh_views(self) -> None:
        self.expense_list_view.refresh_category_combo()
        self.expense_list_view._load_data()
        self.statistics_view._load_data()
