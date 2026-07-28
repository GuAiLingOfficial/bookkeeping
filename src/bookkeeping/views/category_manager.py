"""分类管理对话框——增删改自建分类。"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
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
)

from bookkeeping.models.expense import (
    Category,
    get_all_categories,
    get_parent_categories,
    add_category,
    update_category,
    delete_category,
    get_category_usage_count,
)


class CategoryManagerDialog(QDialog):
    """分类管理对话框——增删改自建分类。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("分类管理")
        self.setMinimumSize(720, 580)
        self._add_record_type = "expense"
        self._setup_ui()
        self._load_categories()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # ── 说明 ──
        info = QLabel("💡 预置分类不可修改，自建分类可以自由增删改")
        info.setStyleSheet("color: #7f8c8d; font-size: 13px; padding: 4px 0;")
        layout.addWidget(info)

        # ── 分类表格 ──
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["图标", "分类名称", "上级分类", "类型", "来源", "操作"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

        # ── 新建分类 ──
        add_group = QGroupBox("新建分类")
        add_layout = QFormLayout(add_group)
        add_layout.setSpacing(8)

        # 类型选择
        type_layout = QHBoxLayout()
        self.type_expense_btn = QPushButton("💰 支出")
        self.type_expense_btn.setCheckable(True)
        self.type_expense_btn.setChecked(True)
        self.type_expense_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.type_income_btn = QPushButton("💵 收入")
        self.type_income_btn.setCheckable(True)
        self.type_income_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.type_expense_btn.clicked.connect(lambda: self._switch_add_type("expense"))
        self.type_income_btn.clicked.connect(lambda: self._switch_add_type("income"))
        type_layout.addWidget(self.type_expense_btn)
        type_layout.addWidget(self.type_income_btn)
        add_layout.addRow("类型：", type_layout)

        self.add_name_input = QLineEdit()
        self.add_name_input.setPlaceholderText("输入分类名称…")
        add_layout.addRow("名称：", self.add_name_input)

        self.add_parent_combo = QComboBox()
        self.add_parent_combo.addItem("作为一级分类（创建新大类）", None)
        add_layout.addRow("上级分类：", self.add_parent_combo)

        self.add_icon_input = QLineEdit()
        self.add_icon_input.setPlaceholderText("输入图标表情，如 🐱（可选）")
        self.add_icon_input.setMaxLength(2)
        add_layout.addRow("图标：", self.add_icon_input)

        add_btn = QPushButton("➕ 添加分类")
        add_btn.setStyleSheet(
            "QPushButton { background-color: #2ecc71; color: white; font-weight: bold; "
            "padding: 6px 20px; border: none; border-radius: 4px; }"
            "QPushButton:hover { background-color: #27ae60; }"
        )
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._add_category)
        add_layout.addRow("", add_btn)

        layout.addWidget(add_group)

        # ── 底部 ──
        button_box = QDialogButtonBox(QDialogButtonBox.Close)
        button_box.rejected.connect(self.accept)
        layout.addWidget(button_box)

        self._switch_add_type("expense")

    def _switch_add_type(self, record_type: str) -> None:
        """切换新建分类的类型（支出/收入）。"""
        expense_style = (
            "background-color: #e74c3c; color: white; font-weight: bold; padding: 4px 16px; border: none; border-radius: 4px;"
            if record_type == "expense"
            else "background-color: #f0f0f0; color: #666; padding: 4px 16px; border: 1px solid #ccc; border-radius: 4px;"
        )
        income_style = (
            "background-color: #2ecc71; color: white; font-weight: bold; padding: 4px 16px; border: none; border-radius: 4px;"
            if record_type == "income"
            else "background-color: #f0f0f0; color: #666; padding: 4px 16px; border: 1px solid #ccc; border-radius: 4px;"
        )
        self.type_expense_btn.setStyleSheet(expense_style)
        self.type_income_btn.setStyleSheet(income_style)
        self._add_record_type = record_type
        self._refresh_parent_combo(record_type)

    def _refresh_parent_combo(self, record_type: str) -> None:
        """刷新上级分类下拉。"""
        current = self.add_parent_combo.currentData()
        self.add_parent_combo.clear()
        self.add_parent_combo.addItem("作为一级分类（创建新大类）", None)
        for cat in get_parent_categories(record_type):
            label = f"{cat.icon} {cat.name}" if cat.icon else cat.name
            self.add_parent_combo.addItem(label, cat.id)
        # 恢复选中
        for i in range(self.add_parent_combo.count()):
            if self.add_parent_combo.itemData(i) == current:
                self.add_parent_combo.setCurrentIndex(i)
                break

    def _load_categories(self) -> None:
        """加载所有分类到表格。"""
        all_cats = get_all_categories()
        parents = [c for c in all_cats if c.parent_id is None]
        child_map: dict[int, list[Category]] = {}
        for c in all_cats:
            if c.parent_id is not None:
                child_map.setdefault(c.parent_id, []).append(c)

        # 构建 parent_id → parent_name 映射
        parent_name_map: dict[int, str] = {p.id: p.name for p in parents}

        # 组装有序行列表：(Category, parent_name_or_None)
        ordered: list[tuple[Category, str | None]] = []
        for p in parents:
            ordered.append((p, None))
            for child in child_map.get(p.id, []):
                ordered.append((child, parent_name_map.get(child.parent_id, "")))

        self.table.setRowCount(len(ordered))
        for i, (cat, parent_name) in enumerate(ordered):
            is_sub = parent_name is not None

            # 图标
            self.table.setItem(i, 0, QTableWidgetItem(cat.icon or ""))

            # 名称（子分类加缩进）
            prefix = "  ├ " if is_sub else ""
            name_item = QTableWidgetItem(f"{prefix}{cat.name}")
            self.table.setItem(i, 1, name_item)

            # 上级分类
            self.table.setItem(i, 2, QTableWidgetItem(parent_name if is_sub else "—"))

            # 类型
            type_text = ""
            if cat.record_type == "expense":
                type_text = "支出"
            elif cat.record_type == "income":
                type_text = "收入"
            self.table.setItem(i, 3, QTableWidgetItem(type_text))

            # 来源
            source = "预置" if cat.is_preset else "自建"
            source_item = QTableWidgetItem(source)
            source_item.setForeground(
                Qt.GlobalColor.darkGray if cat.is_preset else Qt.GlobalColor.darkGreen
            )
            self.table.setItem(i, 4, source_item)

            # 操作按钮（仅自建分类）
            if not cat.is_preset:
                op_layout = QHBoxLayout()
                op_layout.setContentsMargins(2, 2, 2, 2)
                op_layout.setSpacing(4)

                edit_btn = QPushButton("✏️")
                edit_btn.setFixedSize(28, 28)
                edit_btn.setToolTip("编辑")
                edit_btn.setStyleSheet(
                    "background: #3498db; color: white; border: none; border-radius: 4px;"
                )
                edit_btn.clicked.connect(lambda checked, cid=cat.id: self._edit_category(cid))
                op_layout.addWidget(edit_btn)

                del_btn = QPushButton("🗑️")
                del_btn.setFixedSize(28, 28)
                del_btn.setToolTip("删除")
                del_btn.setStyleSheet(
                    "background: #e74c3c; color: white; border: none; border-radius: 4px;"
                )
                del_btn.clicked.connect(lambda checked, cid=cat.id: self._delete_category(cid))
                op_layout.addWidget(del_btn)

                op_widget = QWidget()
                op_widget.setLayout(op_layout)
                self.table.setCellWidget(i, 5, op_widget)
            else:
                self.table.setItem(i, 5, QTableWidgetItem(""))

        self.table.resizeRowsToContents()

    def _add_category(self) -> None:
        """添加自建分类。"""
        name = self.add_name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "输入错误", "请输入分类名称。")
            self.add_name_input.setFocus()
            return

        parent_id = self.add_parent_combo.currentData()
        icon = self.add_icon_input.text().strip()

        if parent_id is not None:
            record_type = ""  # 子分类继承父类
        else:
            record_type = self._add_record_type

        try:
            new_id = add_category(
                name=name, record_type=record_type, parent_id=parent_id, icon=icon
            )
            self.add_name_input.clear()
            self.add_icon_input.clear()
            self._load_categories()
            QMessageBox.information(self, "添加成功", f"已添加分类「{name}」")
        except Exception as e:
            QMessageBox.critical(self, "添加失败", f"添加分类时出错：\n{e}")

    def _edit_category(self, category_id: int) -> None:
        """编辑自建分类。"""
        from bookkeeping.models.expense import get_category

        cat = get_category(category_id)
        if cat is None or cat.is_preset:
            return

        dialog = EditCategoryDialog(self, cat)
        if dialog.exec():
            new_name = dialog.name_input.text().strip()
            new_icon = dialog.icon_input.text().strip()
            if not new_name:
                QMessageBox.warning(self, "输入错误", "分类名称不能为空。")
                return
            if update_category(category_id, new_name, new_icon):
                self._load_categories()

    def _delete_category(self, category_id: int) -> None:
        """删除自建分类。"""
        usage = get_category_usage_count(category_id)
        if usage > 0:
            QMessageBox.warning(
                self, "无法删除",
                f"该分类下已有 {usage} 条记账记录，请先删除或修改这些记录后再试。",
            )
            return

        reply = QMessageBox.question(
            self, "确认删除",
            "确定要删除该分类吗？\n（如果有子分类也会一并删除）",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        success, msg = delete_category(category_id)
        if success:
            self._load_categories()
        else:
            QMessageBox.warning(self, "删除失败", msg)


class EditCategoryDialog(QDialog):
    """编辑分类名称/图标的小对话框。"""

    def __init__(self, parent: QWidget | None, cat: Category) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"编辑分类")
        self.setMinimumWidth(320)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self.name_input = QLineEdit(cat.name)
        self.name_input.selectAll()
        form.addRow("名称：", self.name_input)

        self.icon_input = QLineEdit(cat.icon)
        self.icon_input.setPlaceholderText("输入图标表情，如 🐱（可选）")
        self.icon_input.setMaxLength(2)
        form.addRow("图标：", self.icon_input)

        layout.addLayout(form)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

        self.name_input.setFocus()
