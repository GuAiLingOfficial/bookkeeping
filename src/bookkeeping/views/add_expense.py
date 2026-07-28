"""添加/编辑记账记录的对话框。"""

from __future__ import annotations

from datetime import date as Date

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWidget,
    QHBoxLayout,
    QPushButton,
)

from bookkeeping.models.expense import (
    get_parent_categories,
    get_sub_categories,
    get_record_by_id,
    add_record,
    update_record,
)


class RecordDialog(QDialog):
    """添加或编辑记账记录（支出/收入）。"""

    MODE_ADD = "add"
    MODE_EDIT = "edit"

    def __init__(
        self,
        parent: QWidget | None = None,
        mode: str = MODE_ADD,
        record_id: int | None = None,
    ) -> None:
        super().__init__(parent)
        self._mode = mode
        self._record_id = record_id
        self._result_id: int | None = None

        if mode == self.MODE_EDIT and record_id is not None:
            self.setWindowTitle("编辑记录")
        else:
            self.setWindowTitle("记一笔")

        self.setMinimumWidth(420)
        self._setup_ui()

        if mode == self.MODE_EDIT and record_id is not None:
            self._load_record(record_id)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # ── 类型切换（支出/收入） ──
        type_layout = QHBoxLayout()
        self.expense_btn = QPushButton("支出")
        self.expense_btn.setCheckable(True)
        self.expense_btn.setChecked(True)
        self.expense_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.income_btn = QPushButton("收入")
        self.income_btn.setCheckable(True)
        self.income_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.expense_btn.clicked.connect(lambda: self._switch_type("expense"))
        self.income_btn.clicked.connect(lambda: self._switch_type("income"))

        type_layout.addWidget(self.expense_btn)
        type_layout.addWidget(self.income_btn)
        layout.addLayout(type_layout)

        # ── 表单 ──
        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(0.01, 9999999.99)
        self.amount_spin.setPrefix("¥ ")
        self.amount_spin.setDecimals(2)
        self.amount_spin.setValue(0.00)
        self.amount_spin.selectAll()
        form.addRow("金额：", self.amount_spin)

        self.parent_combo = QComboBox()
        self.parent_combo.currentIndexChanged.connect(self._on_parent_changed)
        form.addRow("分类：", self.parent_combo)

        self.sub_combo = QComboBox()
        form.addRow("子分类：", self.sub_combo)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        form.addRow("日期：", self.date_edit)

        self.note_edit = QLineEdit()
        self.note_edit.setPlaceholderText("可选备注…")
        form.addRow("备注：", self.note_edit)

        layout.addLayout(form)

        # ── 按钮 ──
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self._on_accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

        # 初始化分类
        self._switch_type("expense")
        self.amount_spin.setFocus()

    def _switch_type(self, record_type: str) -> None:
        self.expense_btn.setChecked(record_type == "expense")
        self.income_btn.setChecked(record_type == "income")
        self._record_type = record_type

        # 更新样式
        expense_style = (
            "background-color: #e74c3c; color: white; font-weight: bold; padding: 6px 20px; border: none; border-radius: 4px;"
            if record_type == "expense"
            else "background-color: #f0f0f0; color: #666; padding: 6px 20px; border: 1px solid #ccc; border-radius: 4px;"
        )
        income_style = (
            "background-color: #2ecc71; color: white; font-weight: bold; padding: 6px 20px; border: none; border-radius: 4px;"
            if record_type == "income"
            else "background-color: #f0f0f0; color: #666; padding: 6px 20px; border: 1px solid #ccc; border-radius: 4px;"
        )
        self.expense_btn.setStyleSheet(expense_style)
        self.income_btn.setStyleSheet(income_style)

        # 重新加载分类
        self.parent_combo.blockSignals(True)
        self.parent_combo.clear()
        self.parent_combo.addItem("-- 请选择 --", None)
        for cat in get_parent_categories(record_type):
            label = f"{cat.icon} {cat.name}" if cat.icon else cat.name
            self.parent_combo.addItem(label, cat.id)
        self.parent_combo.blockSignals(False)
        self._on_parent_changed(0)

    def _on_parent_changed(self, index: int) -> None:
        self.sub_combo.clear()
        parent_id = self.parent_combo.itemData(index)
        if parent_id is None:
            self.sub_combo.setEnabled(False)
            return
        self.sub_combo.setEnabled(True)
        for sub in get_sub_categories(parent_id):
            self.sub_combo.addItem(sub.name, sub.id)

    def _load_record(self, record_id: int) -> None:
        """编辑模式：回填数据。"""
        record = get_record_by_id(record_id)
        if record is None:
            return

        self._switch_type(record.record_type)
        self.amount_spin.setValue(record.amount)

        # 找到对应的一级分类
        for i in range(self.parent_combo.count()):
            if self.parent_combo.itemText(i).endswith(record.parent_category_name):
                self.parent_combo.setCurrentIndex(i)
                break

        # 找到对应的子分类
        for i in range(self.sub_combo.count()):
            if self.sub_combo.itemText(i) == record.category_name:
                self.sub_combo.setCurrentIndex(i)
                break

        qdate = QDate.fromString(record.spent_at, "yyyy-MM-dd")
        if qdate.isValid():
            self.date_edit.setDate(qdate)

        self.note_edit.setText(record.note)

    def _on_accept(self) -> None:
        amount = self.amount_spin.value()
        sub_id = self.sub_combo.currentData()

        if amount <= 0:
            QMessageBox.warning(self, "输入错误", "请输入金额（大于 0）。")
            self.amount_spin.setFocus()
            return
        if sub_id is None:
            QMessageBox.warning(self, "输入错误", "请选择分类。")
            return

        record_type = getattr(self, "_record_type", "expense")
        spent_at = self.date_edit.date().toString("yyyy-MM-dd")
        note = self.note_edit.text().strip()

        if self._mode == self.MODE_EDIT and self._record_id is not None:
            update_record(self._record_id, amount, sub_id, record_type, note, spent_at)
            self._result_id = self._record_id
        else:
            self._result_id = add_record(amount, sub_id, record_type, note, spent_at)

        self.accept()

    @property
    def result_id(self) -> int | None:
        return self._result_id
