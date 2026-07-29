"""贪吃蛇小游戏 — 基于 PySide6 QPainter 绘制。"""

from __future__ import annotations

import random
from typing import List, Tuple

from PySide6.QtCore import Qt, QTimer, QSize, Signal
from PySide6.QtGui import QPainter, QColor, QKeyEvent, QFont, QPen
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class _SnakeCanvas(QWidget):
    """贪吃蛇游戏画布（内部控件）。"""

    score_changed = Signal(int)

    # 网格尺寸
    GRID_COLS = 20
    GRID_ROWS = 20
    TICK_MS = 150

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(500, 500)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._snake: List[Tuple[int, int]] = []
        self._direction = (1, 0)
        self._next_direction = (1, 0)
        self._food = (0, 0)
        self._score = 0
        self._game_over = False
        self._paused = False

        # 预创建字体（避免每帧重复构造）
        self._font_game_over = QFont("Microsoft YaHei", 20)
        self._font_paused = QFont("Microsoft YaHei", 16)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

        self.reset_game()

    # ── 公开方法 ──

    def reset_game(self) -> None:
        """重置到初始状态。"""
        self._snake = [(10, 10), (9, 10), (8, 10)]
        self._direction = (1, 0)
        self._next_direction = (1, 0)
        self._food = self._place_food()
        self._score = 0
        self._game_over = False
        self._paused = False
        # 注意：不在这里启动计时器，由 start() 或 showEvent 负责
        self.score_changed.emit(0)
        self.update()

    def start(self) -> None:
        """启动游戏（对话框显示时调用）。"""
        self._timer.start(self.TICK_MS)
        self.setFocus()

    def stop(self) -> None:
        """停止游戏（对话框关闭时调用）。"""
        self._timer.stop()

    # ── 内部逻辑 ──

    def _place_food(self) -> Tuple[int, int]:
        """在空格上随机放置食物。"""
        # 尝试随机放置 100 次，不行就顺序扫描（防止蛇占满网格时死循环）
        cells = self.GRID_COLS * self.GRID_ROWS
        if len(self._snake) >= cells:
            raise RuntimeError("没有空位放置食物")
        for _ in range(100):
            pos = (random.randint(0, self.GRID_COLS - 1),
                   random.randint(0, self.GRID_ROWS - 1))
            if pos not in self._snake:
                return pos
        # 随机失败 → 顺序扫描兜底
        for x in range(self.GRID_COLS):
            for y in range(self.GRID_ROWS):
                pos = (x, y)
                if pos not in self._snake:
                    return pos
        raise RuntimeError("没有空位放置食物")

    def _tick(self) -> None:
        """定时器触发：更新一帧游戏逻辑。"""
        if self._game_over or self._paused:
            self.update()
            return

        self._direction = self._next_direction
        hx, hy = self._snake[0]
        dx, dy = self._direction
        new_head = (hx + dx, hy + dy)

        # 撞墙
        if (new_head[0] < 0 or new_head[0] >= self.GRID_COLS or
                new_head[1] < 0 or new_head[1] >= self.GRID_ROWS):
            self._game_over = True
            self.update()
            return

        # 撞自身（排除蛇尾，因为尾部会先移走 → 下一帧才真正检查）
        if new_head in self._snake[:-1]:
            self._game_over = True
            self.update()
            return

        self._snake.insert(0, new_head)

        if new_head == self._food:
            self._score += 1
            self._food = self._place_food()
            self.score_changed.emit(self._score)
        else:
            self._snake.pop()

        self.update()

    # ── 绘制 ──

    def paintEvent(self, event) -> None:  # noqa: N802
        """用 QPainter 绘制游戏画面。"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        rect = self.rect()
        cell_w = rect.width() / self.GRID_COLS
        cell_h = rect.height() / self.GRID_ROWS

        # —— 背景 ——
        painter.fillRect(rect, QColor(30, 30, 35))

        # —— 网格线 ——
        painter.setPen(QPen(QColor(45, 45, 50), 0.5))
        for x in range(self.GRID_COLS + 1):
            painter.drawLine(int(x * cell_w), 0, int(x * cell_w), rect.height())
        for y in range(self.GRID_ROWS + 1):
            painter.drawLine(0, int(y * cell_h), rect.width(), int(y * cell_h))

        # —— 蛇 ——
        for i, (x, y) in enumerate(self._snake):
            if i == 0:  # 蛇头
                color = QColor(60, 220, 100)
            else:
                g = int(180 - (i / len(self._snake)) * 80)
                color = QColor(40, g, 80)
            margin = 1 if i == 0 else 2
            painter.fillRect(
                int(x * cell_w) + margin,
                int(y * cell_h) + margin,
                int(cell_w) - margin * 2,
                int(cell_h) - margin * 2,
                color,
            )

        # —— 食物 ——
        fx, fy = self._food
        painter.setBrush(QColor(255, 70, 70))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(
            int(fx * cell_w) + 3,
            int(fy * cell_h) + 3,
            int(cell_w) - 6,
            int(cell_h) - 6,
        )

        # —— 游戏结束遮罩 ——
        if self._game_over:
            painter.fillRect(rect, QColor(0, 0, 0, 150))
            painter.setPen(QColor(255, 255, 255))
            painter.setFont(self._font_game_over)
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter,
                             f"游戏结束\n\n得分: {self._score}\n\n按 空格键 重新开始")

        # —— 暂停遮罩 ——
        if self._paused and not self._game_over:
            painter.fillRect(rect, QColor(0, 0, 0, 100))
            painter.setPen(QColor(200, 200, 200))
            painter.setFont(self._font_paused)
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter,
                             "暂停中…\n\n按 空格键 继续")

    # ── 键盘控制 ──

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()

        # 空格：暂停 / 重新开始
        if key == Qt.Key.Key_Space:
            if self._game_over:
                self.reset_game()
                self.start()
            else:
                self._paused = not self._paused
            self.update()
            return

        # 方向控制（仅游戏进行中有效）
        if not self._game_over and not self._paused:
            if key == Qt.Key.Key_Up and self._direction != (0, 1):
                self._next_direction = (0, -1)
                return
            if key == Qt.Key.Key_Down and self._direction != (0, -1):
                self._next_direction = (0, 1)
                return
            if key == Qt.Key.Key_Left and self._direction != (1, 0):
                self._next_direction = (-1, 0)
                return
            if key == Qt.Key.Key_Right and self._direction != (-1, 0):
                self._next_direction = (1, 0)
                return

        # 未处理的按键（Esc 等）传递给父级处理
        super().keyPressEvent(event)

    def sizeHint(self) -> QSize:  # type: ignore[override]
        return self.minimumSize()


class SnakeGameDialog(QDialog):
    """贪吃蛇游戏对话框。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("🐍 贪吃蛇")
        self.setFixedSize(540, 620)
        self.setModal(False)  # 非模态，可同时操作主窗口
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 10, 20, 15)
        layout.setSpacing(8)

        # ── 顶栏：标题 + 得分 ──
        header = QHBoxLayout()
        title = QLabel("🐍 贪吃蛇")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #4CAF50;")

        self._score_label = QLabel("得分: 0")
        self._score_label.setStyleSheet("font-size: 16px; color: #FFD700;")

        header.addWidget(title)
        header.addStretch()
        header.addWidget(self._score_label)
        layout.addLayout(header)

        # ── 画布 ──
        self._canvas = _SnakeCanvas(self)
        self._canvas.score_changed.connect(self._on_score_changed)
        layout.addWidget(self._canvas, 1)

        # ── 底栏：操作提示 ──
        tips = QLabel(
            "⬆⬇⬅➡  方向键控制移动  │  空格键 暂停／继续  │  Esc 关闭"
        )
        tips.setStyleSheet("font-size: 12px; color: #888; padding: 4px 0;")
        tips.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(tips)

    # ── 生命周期 ──

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._canvas.start()

    def closeEvent(self, event) -> None:  # noqa: N802
        self._canvas.stop()
        super().closeEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        """兜底：Esc 一键关闭。"""
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    # ── 信号处理 ──

    def _on_score_changed(self, score: int) -> None:
        self._score_label.setText(f"得分: {score}")


# ── 独立运行入口（调试用） ──

if __name__ == "__main__":
    app = QApplication([])
    dlg = SnakeGameDialog()
    dlg.show()
    app.exec()
