"""统计图表视图（支持支出/收入双视图）。"""

from __future__ import annotations

import math

from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QColor, QPainter, QFont, QFontDatabase
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QTabWidget,
)

from bookkeeping.models.expense import get_monthly_summary, get_record_total


class DonutChart(QWidget):
    """环形图组件。"""

    COLORS = [
        "#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6",
        "#1abc9c", "#e67e22", "#34495e", "#e84393", "#00b894",
        "#6c5ce7", "#fd79a8", "#0984e3", "#d63031", "#636e72",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._data: list[dict] = []
        self._title = ""
        self.setMinimumSize(320, 300)

    def set_data(self, data: list[dict], title: str = "") -> None:
        self._data = data
        self._title = title
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        diameter = min(w, h) - 60
        cx, cy = w // 2 - 10, h // 2 + 10
        r = diameter // 2
        hole_r = int(r * 0.55)

        total = sum(item["total"] for item in self._data)
        if total <= 0:
            painter.setPen(Qt.GlobalColor.gray)
            painter.drawText(cx - 30, cy, "暂无数据")
            painter.end()
            return

        start_angle = 90 * 16

        for i, item in enumerate(self._data):
            ratio = item["total"] / total
            span_angle = int(ratio * 360 * 16)
            if i == len(self._data) - 1:
                span_angle = 360 * 16 - (start_angle - 90 * 16)

            color = QColor(self.COLORS[i % len(self.COLORS)])
            painter.setBrush(color)
            painter.setPen(Qt.PenStyle.NoPen)

            # 画扇形
            rect = (cx - r, cy - r, diameter, diameter)
            painter.drawPie(*rect, start_angle, span_angle)

            # 百分比标签
            if ratio >= 0.04:
                mid_angle = (start_angle + span_angle // 2) / 16
                rad = math.radians(90 - mid_angle)
                label_r = r * 0.38
                lx = cx + label_r * math.cos(rad)
                ly = cy - label_r * math.sin(rad)

                painter.setPen(QColor("white"))
                font = QFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family(), 9)
                painter.setFont(font)
                painter.drawText(
                    int(lx) - 22, int(ly) - 7, 44, 14,
                    Qt.AlignmentFlag.AlignCenter,
                    f"{ratio * 100:.1f}%",
                )

            start_angle += span_angle

        # 中心空白（环形效果）
        painter.setBrush(self.palette().window())
        painter.drawEllipse(cx - hole_r, cy - hole_r, hole_r * 2, hole_r * 2)

        # 中心文字
        painter.setPen(self.palette().windowText().color())
        title_font = QFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family(), 10, QFont.Weight.Bold)
        painter.setFont(title_font)
        painter.drawText(cx - 40, cy - 6, 80, 20, Qt.AlignmentFlag.AlignCenter, f"¥ {total:,.0f}")

        painter.end()


class StatisticsView(QWidget):
    """统计页面。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._setup_ui()
        self._load_data()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # ── 筛选 ──
        filter_group = QGroupBox("统计月份")
        filter_grid = QGridLayout(filter_group)
        current_year = QDate.currentDate().year()

        filter_grid.addWidget(QLabel("年份："), 0, 0)
        self.year_combo = QComboBox()
        for y in range(current_year - 5, current_year + 2):
            self.year_combo.addItem(str(y), y)
        self.year_combo.setCurrentIndex(self.year_combo.findData(current_year))
        filter_grid.addWidget(self.year_combo, 0, 1)

        filter_grid.addWidget(QLabel("月份："), 0, 2)
        self.month_combo = QComboBox()
        for m in range(1, 13):
            self.month_combo.addItem(f"{m}月", m)
        self.month_combo.setCurrentIndex(QDate.currentDate().month() - 1)
        filter_grid.addWidget(self.month_combo, 0, 3)

        self.query_btn = QPushButton("查 询")
        self.query_btn.setStyleSheet(
            "background-color: #3498db; color: white; padding: 5px 20px; border-radius: 4px; font-weight: bold;"
        )
        self.query_btn.clicked.connect(self._load_data)
        filter_grid.addWidget(self.query_btn, 0, 4)
        filter_grid.setColumnStretch(5, 1)

        layout.addWidget(filter_group)

        # ── 总收支概览 ──
        overview = QHBoxLayout()
        self.expense_total_label = QLabel("总支出：¥ 0.00")
        self.expense_total_label.setStyleSheet(
            "color: #e74c3c; font-size: 18px; font-weight: bold; padding: 8px 12px; "
            "background: #fdf0ef; border-radius: 6px;"
        )
        self.income_total_label = QLabel("总收入：¥ 0.00")
        self.income_total_label.setStyleSheet(
            "color: #27ae60; font-size: 18px; font-weight: bold; padding: 8px 12px; "
            "background: #eafaf1; border-radius: 6px;"
        )
        self.net_label = QLabel("结余：¥ 0.00")
        self.net_label.setStyleSheet(
            "font-size: 18px; font-weight: bold; padding: 8px 12px; border-radius: 6px;"
        )
        overview.addWidget(self.expense_total_label)
        overview.addWidget(self.income_total_label)
        overview.addWidget(self.net_label)
        overview.addStretch()
        layout.addLayout(overview)

        # ── 图表 Tab ──
        self.chart_tabs = QTabWidget()

        # 支出
        expense_tab = QWidget()
        expense_layout = QHBoxLayout(expense_tab)
        self.expense_chart = DonutChart()
        self.expense_table = QTableWidget()
        self.expense_table.setColumnCount(4)
        self.expense_table.setHorizontalHeaderLabels(["分类", "笔数", "金额", "占比"])
        self.expense_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.expense_table.setAlternatingRowColors(True)
        self.expense_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.expense_table.verticalHeader().setVisible(False)
        self.expense_table.setMaximumWidth(400)
        expense_layout.addWidget(self.expense_chart)
        expense_layout.addWidget(self.expense_table)
        self.chart_tabs.addTab(expense_tab, "📉 支出分析")

        # 收入
        income_tab = QWidget()
        income_layout = QHBoxLayout(income_tab)
        self.income_chart = DonutChart()
        self.income_table = QTableWidget()
        self.income_table.setColumnCount(4)
        self.income_table.setHorizontalHeaderLabels(["分类", "笔数", "金额", "占比"])
        self.income_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.income_table.setAlternatingRowColors(True)
        self.income_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.income_table.verticalHeader().setVisible(False)
        self.income_table.setMaximumWidth(400)
        income_layout.addWidget(self.income_chart)
        income_layout.addWidget(self.income_table)
        self.chart_tabs.addTab(income_tab, "📈 收入分析")

        layout.addWidget(self.chart_tabs)

    def _load_data(self) -> None:
        year = self.year_combo.currentData()
        month = self.month_combo.currentData()

        # 总览
        expense_total = get_record_total(year=year, month=month, record_type="expense")
        income_total = get_record_total(year=year, month=month, record_type="income")
        net = income_total - expense_total

        self.expense_total_label.setText(f"总支出：¥ {expense_total:,.2f}")
        self.income_total_label.setText(f"总收入：¥ {income_total:,.2f}")

        net_color = "#27ae60" if net >= 0 else "#e74c3c"
        net_bg = "#eafaf1" if net >= 0 else "#fdf0ef"
        self.net_label.setText(f"结余：¥ {net:,.2f}")
        self.net_label.setStyleSheet(
            f"color: {net_color}; font-size: 18px; font-weight: bold; padding: 8px 12px; background: {net_bg}; border-radius: 6px;"
        )

        # 支出分析
        expense_summary = get_monthly_summary(year, month, record_type="expense")
        self.expense_chart.set_data(expense_summary, "支出分布")
        self._fill_summary_table(self.expense_table, expense_summary)

        # 收入分析
        income_summary = get_monthly_summary(year, month, record_type="income")
        self.income_chart.set_data(income_summary, "收入分布")
        self._fill_summary_table(self.income_table, income_summary)

    def _fill_summary_table(self, table: QTableWidget, data: list[dict]) -> None:
        total = sum(item["total"] for item in data)
        table.setRowCount(len(data))
        for i, item in enumerate(data):
            icon = item.get("parent_icon", "")
            name = f"{icon} {item['parent_name']}" if icon else item["parent_name"]
            table.setItem(i, 0, QTableWidgetItem(name))
            table.setItem(i, 1, QTableWidgetItem(str(item["count"])))
            table.setItem(i, 2, QTableWidgetItem(f"¥ {item['total']:,.2f}"))
            ratio = item["total"] / total if total > 0 else 0
            table.setItem(i, 3, QTableWidgetItem(f"{ratio * 100:.1f}%"))
