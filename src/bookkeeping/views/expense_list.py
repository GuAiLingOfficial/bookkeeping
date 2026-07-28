"""记账记录列表视图。"""

from __future__ import annotations

import csv
import os
from datetime import datetime

from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QAbstractItemView,
    QCheckBox,
)

from bookkeeping.models.expense import (
    get_records,
    get_record_total,
    get_parent_categories,
    delete_record,
    get_all_records_for_export,
)


class ExpenseListView(QWidget):
    """账单明细列表页面。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._setup_ui()
        now = QDate.currentDate()
        self._current_year = now.year()
        self._current_month = now.month()
        self._load_data()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # ── 筛选栏 ──
        filter_group = QGroupBox("筛选条件")
        filter_grid = QGridLayout(filter_group)

        filter_grid.addWidget(QLabel("年份："), 0, 0)
        self.year_combo = QComboBox()
        current_year = QDate.currentDate().year()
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

        filter_grid.addWidget(QLabel("类型："), 0, 4)
        self.type_combo = QComboBox()
        self.type_combo.addItem("全部", None)
        self.type_combo.addItem("💰 支出", "expense")
        self.type_combo.addItem("💵 收入", "income")
        filter_grid.addWidget(self.type_combo, 0, 5)

        filter_grid.addWidget(QLabel("分类："), 0, 6)
        self.category_combo = QComboBox()
        self.category_combo.addItem("全部", None)
        for cat in get_parent_categories():
            label = f"{cat.icon} {cat.name}" if cat.icon else cat.name
            self.category_combo.addItem(label, cat.id)
        filter_grid.addWidget(self.category_combo, 0, 7)

        # 搜索
        filter_grid.addWidget(QLabel("搜索："), 1, 0)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索备注或金额…")
        self.search_input.returnPressed.connect(self._load_data)
        filter_grid.addWidget(self.search_input, 1, 1, 1, 3)

        self.query_btn = QPushButton("查 询")
        self.query_btn.setStyleSheet(
            "background-color: #3498db; color: white; padding: 5px 20px; border-radius: 4px; font-weight: bold;"
        )
        self.query_btn.clicked.connect(self._load_data)
        filter_grid.addWidget(self.query_btn, 1, 4, 1, 1)

        # 导出按钮
        self.export_btn = QPushButton("📤 导出 CSV")
        self.export_btn.setStyleSheet(
            "background-color: #f39c12; color: white; padding: 5px 20px; border-radius: 4px; font-weight: bold;"
        )
        self.export_btn.clicked.connect(self._export_csv)
        filter_grid.addWidget(self.export_btn, 1, 6, 1, 2)

        layout.addWidget(filter_group)

        # ── 汇总栏 ──
        summary = QHBoxLayout()
        self.expense_label = QLabel("支出：¥ 0.00")
        self.expense_label.setStyleSheet("color: #e74c3c; font-size: 15px; font-weight: bold; padding: 4px;")
        self.income_label = QLabel("收入：¥ 0.00")
        self.income_label.setStyleSheet("color: #2ecc71; font-size: 15px; font-weight: bold; padding: 4px;")
        summary.addWidget(self.expense_label)
        summary.addWidget(self.income_label)
        summary.addStretch()
        layout.addLayout(summary)

        # ── 表格 ──
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(["日期", "类型", "分类", "子分类", "金额", "备注", "操作"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

    def refresh_category_combo(self) -> None:
        """在分类管理后刷新筛选栏的分类下拉。"""
        current = self.category_combo.currentData()
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("全部", None)
        for cat in get_parent_categories():
            label = f"{cat.icon} {cat.name}" if cat.icon else cat.name
            self.category_combo.addItem(label, cat.id)
        # 尝试恢复选中
        for i in range(self.category_combo.count()):
            if self.category_combo.itemData(i) == current:
                self.category_combo.setCurrentIndex(i)
                break
        self.category_combo.blockSignals(False)

    def _load_data(self) -> None:
        year = self.year_combo.currentData()
        month = self.month_combo.currentData()
        rec_type = self.type_combo.currentData()
        cat_id = self.category_combo.currentData()
        keyword = self.search_input.text().strip() or None

        records = get_records(
            year=year,
            month=month,
            record_type=rec_type,
            parent_category_id=cat_id,
            keyword=keyword,
            limit=500,
        )

        self.table.setRowCount(len(records))
        for i, rec in enumerate(records):
            # 日期
            self.table.setItem(i, 0, QTableWidgetItem(rec.spent_at))

            # 类型（支出/收入）
            type_text = "支出" if rec.record_type == "expense" else "收入"
            type_item = QTableWidgetItem(type_text)
            type_item.setForeground(
                Qt.GlobalColor.red if rec.record_type == "expense" else Qt.GlobalColor.darkGreen
            )
            self.table.setItem(i, 1, type_item)

            # 一级分类
            icon = rec.parent_category_icon or ""
            self.table.setItem(i, 2, QTableWidgetItem(f"{icon} {rec.parent_category_name}" if icon else rec.parent_category_name))
            # 子分类
            self.table.setItem(i, 3, QTableWidgetItem(rec.category_name))

            # 金额
            prefix = "- " if rec.record_type == "expense" else "+ "
            amount_item = QTableWidgetItem(f"{prefix}¥ {rec.amount:.2f}")
            amount_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            amount_item.setForeground(
                Qt.GlobalColor.red if rec.record_type == "expense" else Qt.GlobalColor.darkGreen
            )
            self.table.setItem(i, 4, amount_item)

            # 备注
            self.table.setItem(i, 5, QTableWidgetItem(rec.note))

            # 操作按钮（编辑 + 删除）
            op_layout = QHBoxLayout()
            op_layout.setContentsMargins(2, 2, 2, 2)
            op_layout.setSpacing(4)

            edit_btn = QPushButton("✏️")
            edit_btn.setFixedSize(28, 28)
            edit_btn.setToolTip("编辑")
            edit_btn.setStyleSheet("background: #3498db; color: white; border: none; border-radius: 4px;")
            edit_btn.clicked.connect(lambda checked, rid=rec.id: self._edit_record(rid))
            op_layout.addWidget(edit_btn)

            del_btn = QPushButton("🗑️")
            del_btn.setFixedSize(28, 28)
            del_btn.setToolTip("删除")
            del_btn.setStyleSheet("background: #e74c3c; color: white; border: none; border-radius: 4px;")
            del_btn.clicked.connect(lambda checked, rid=rec.id: self._delete_record(rid))
            op_layout.addWidget(del_btn)

            op_widget = QWidget()
            op_widget.setLayout(op_layout)
            self.table.setCellWidget(i, 6, op_widget)

        # 汇总
        expense_total = get_record_total(year=year, month=month, record_type="expense", parent_category_id=cat_id)
        income_total = get_record_total(year=year, month=month, record_type="income", parent_category_id=cat_id)
        self.expense_label.setText(f"支出：¥ {expense_total:.2f}")
        self.income_label.setText(f"收入：¥ {income_total:.2f}")

    def _edit_record(self, record_id: int) -> None:
        from bookkeeping.views.add_expense import RecordDialog

        dialog = RecordDialog(self, mode=RecordDialog.MODE_EDIT, record_id=record_id)
        if dialog.exec():
            self._load_data()

    def _delete_record(self, record_id: int) -> None:
        reply = QMessageBox.question(
            self, "确认删除", "确定要删除这条记录吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            delete_record(record_id)
            self._load_data()

    def _export_csv(self) -> None:
        year = self.year_combo.currentData()
        month = self.month_combo.currentData()
        rec_type = self.type_combo.currentData()

        default_name = f"黑马记账_{year}-{month:02d}.csv"
        path, _ = QFileDialog.getSaveFileName(self, "导出 CSV", default_name, "CSV 文件 (*.csv)")
        if not path:
            return

        records = get_all_records_for_export(year=year, month=month, record_type=rec_type)

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["日期", "类型", "一级分类", "子分类", "金额", "备注", "创建时间"])
                for rec in records:
                    type_label = "支出" if rec.record_type == "expense" else "收入"
                    amount = f"-{rec.amount:.2f}" if rec.record_type == "expense" else f"{rec.amount:.2f}"
                    writer.writerow([
                        rec.spent_at,
                        type_label,
                        rec.parent_category_name,
                        rec.category_name,
                        amount,
                        rec.note,
                        rec.created_at,
                    ])
            QMessageBox.information(self, "导出成功", f"已导出 {len(records)} 条记录到：\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "导出失败", f"写入文件时出错：\n{e}")
