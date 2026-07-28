"""数据模型层：封装对记录和分类数据的 CRUD 操作。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date as Date
from typing import Any

from bookkeeping.database.connection import get_connection


@dataclass
class Category:
    """分类数据类。"""

    id: int = 0
    name: str = ""
    parent_id: int | None = None
    icon: str = ""
    record_type: str = ""
    is_preset: bool = True


@dataclass
class Record:
    """记账记录（支出或收入）。"""

    id: int = 0
    amount: float = 0.0
    category_id: int = 0
    record_type: str = "expense"  # "expense" | "income"
    note: str = ""
    spent_at: str = ""
    created_at: str = ""
    category_name: str = ""
    parent_category_name: str = ""
    parent_category_icon: str = ""


# ── 分类查询 ──


def get_all_categories() -> list[Category]:
    """获取所有分类。"""
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, name, parent_id, icon, record_type, is_preset FROM categories ORDER BY id"
    ).fetchall()
    return [_row_to_category(row) for row in rows]


def get_parent_categories(record_type: str | None = None) -> list[Category]:
    """获取一级大类，可选按类型筛选（支持预置和自建分类）。"""
    conn = get_connection()
    if record_type:
        rows = conn.execute(
            "SELECT id, name, parent_id, icon, record_type, is_preset FROM categories WHERE parent_id IS NULL AND record_type = ? ORDER BY id",
            (record_type,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, name, parent_id, icon, record_type, is_preset FROM categories WHERE parent_id IS NULL ORDER BY id"
        ).fetchall()
    return [_row_to_category(row) for row in rows]


def get_sub_categories(parent_id: int) -> list[Category]:
    """获取指定大类下的二级小类。"""
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, name, parent_id, icon, record_type, is_preset FROM categories WHERE parent_id = ? ORDER BY id",
        (parent_id,),
    ).fetchall()
    return [_row_to_category(row) for row in rows]


def get_category(category_id: int) -> Category | None:
    """获取单个分类。"""
    conn = get_connection()
    row = conn.execute(
        "SELECT id, name, parent_id, icon, record_type, is_preset FROM categories WHERE id = ?",
        (category_id,),
    ).fetchone()
    return _row_to_category(row) if row else None


# ── 分类增删改 ──


def add_category(
    name: str,
    record_type: str = "",
    parent_id: int | None = None,
    icon: str = "",
) -> int:
    """添加自建分类，返回新分类 ID。"""
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO categories (name, parent_id, icon, record_type, is_preset) VALUES (?, ?, ?, ?, 0)",
        (name, parent_id, icon, record_type),
    )
    conn.commit()
    return cursor.lastrowid  # type: ignore[return-value]


def update_category(category_id: int, name: str, icon: str = "") -> bool:
    """修改自建分类的名称和图标（预置分类拒绝修改）。"""
    conn = get_connection()
    cat = get_category(category_id)
    if cat is None or cat.is_preset:
        return False
    conn.execute(
        "UPDATE categories SET name = ?, icon = ? WHERE id = ?",
        (name, icon, category_id),
    )
    conn.commit()
    return True


def delete_category(category_id: int) -> tuple[bool, str]:
    """删除自建分类。如果已被记录使用则拒绝删除。

    返回 (成功?, 消息)。
    """
    conn = get_connection()
    cat = get_category(category_id)
    if cat is None or cat.is_preset:
        return False, "预置分类不可删除"

    # 统计使用该分类的记录数（含子分类）
    usage = get_category_usage_count(category_id)
    if usage > 0:
        return False, f"该分类下已有 {usage} 条记账记录，无法删除"

    # 如果有子分类，一并删除（子分类也被检查过使用情况）
    conn.execute("DELETE FROM categories WHERE parent_id = ?", (category_id,))
    conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()
    return True, "已删除"


def get_category_usage_count(category_id: int) -> int:
    """统计使用该分类的记录数（含其子分类）。"""
    conn = get_connection()
    row = conn.execute(
        """SELECT COUNT(*) AS cnt FROM expenses
           WHERE category_id = ?
           OR category_id IN (SELECT id FROM categories WHERE parent_id = ?)""",
        (category_id, category_id),
    ).fetchone()
    return row["cnt"]


# ── 记录增删改 ──


def add_record(
    amount: float,
    category_id: int,
    record_type: str = "expense",
    note: str = "",
    spent_at: str | None = None,
) -> int:
    """添加一条记录，返回新记录 ID。"""
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO expenses (amount, category_id, record_type, note, spent_at) VALUES (?, ?, ?, ?, ?)",
        (amount, category_id, record_type, note, spent_at or Date.today().isoformat()),
    )
    conn.commit()
    return cursor.lastrowid  # type: ignore[return-value]


def update_record(
    record_id: int,
    amount: float,
    category_id: int,
    record_type: str,
    note: str,
    spent_at: str,
) -> None:
    """修改一条记录。"""
    conn = get_connection()
    conn.execute(
        "UPDATE expenses SET amount=?, category_id=?, record_type=?, note=?, spent_at=? WHERE id=?",
        (amount, category_id, record_type, note, spent_at, record_id),
    )
    conn.commit()


def delete_record(record_id: int) -> None:
    """删除一条记录。"""
    conn = get_connection()
    conn.execute("DELETE FROM expenses WHERE id = ?", (record_id,))
    conn.commit()


# ── 记录查询 ──


def get_records(
    year: int | None = None,
    month: int | None = None,
    record_type: str | None = None,
    category_id: int | None = None,
    parent_category_id: int | None = None,
    keyword: str | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[Record]:
    """查询记录，支持多种筛选条件。"""
    conn = get_connection()
    where: list[str] = []
    params: list[Any] = []

    if year is not None and month is not None:
        where.append("strftime('%Y-%m', e.spent_at) = ?")
        params.append(f"{year:04d}-{month:02d}")
    elif year is not None:
        where.append("strftime('%Y', e.spent_at) = ?")
        params.append(f"{year:04d}")

    if record_type:
        where.append("e.record_type = ?")
        params.append(record_type)

    if category_id is not None:
        where.append("e.category_id = ?")
        params.append(category_id)
    elif parent_category_id is not None:
        where.append("c.parent_id = ?")
        params.append(parent_category_id)

    if keyword:
        where.append("(e.note LIKE ? OR CAST(e.amount AS TEXT) LIKE ?)")
        params.extend([f"%{keyword}%", f"%{keyword}%"])

    where_sql = (" WHERE " + " AND ".join(where)) if where else ""

    sql = f"""
        SELECT
            e.id, e.amount, e.category_id, e.record_type, e.note, e.spent_at, e.created_at,
            c.name AS category_name,
            p.name AS parent_category_name,
            p.icon AS parent_category_icon
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        LEFT JOIN categories p ON c.parent_id = p.id
        {where_sql}
        ORDER BY e.spent_at DESC, e.id DESC
        LIMIT ? OFFSET ?
    """
    params.extend([limit, offset])
    rows = conn.execute(sql, params).fetchall()
    return [_row_to_record(row) for row in rows]


def get_record_by_id(record_id: int) -> Record | None:
    """根据 ID 获取单条记录（含编辑回填用）。"""
    conn = get_connection()
    row = conn.execute(
        """
        SELECT
            e.id, e.amount, e.category_id, e.record_type, e.note, e.spent_at, e.created_at,
            c.name AS category_name,
            p.name AS parent_category_name,
            p.icon AS parent_category_icon
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        LEFT JOIN categories p ON c.parent_id = p.id
        WHERE e.id = ?
        """,
        (record_id,),
    ).fetchone()
    return _row_to_record(row) if row else None


# ── 统计 ──


def get_record_total(
    year: int | None = None,
    month: int | None = None,
    record_type: str | None = None,
    parent_category_id: int | None = None,
) -> float:
    """符合条件的金额总和。"""
    conn = get_connection()
    where: list[str] = []
    params: list[Any] = []

    if year is not None and month is not None:
        where.append("strftime('%Y-%m', e.spent_at) = ?")
        params.append(f"{year:04d}-{month:02d}")

    if record_type:
        where.append("e.record_type = ?")
        params.append(record_type)

    if parent_category_id is not None:
        where.append("c.parent_id = ?")
        params.append(parent_category_id)

    where_sql = (" WHERE " + " AND ".join(where)) if where else ""
    sql = f"""
        SELECT COALESCE(SUM(e.amount), 0) AS total
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        {where_sql}
    """
    row = conn.execute(sql, params).fetchone()
    return row["total"]


def get_monthly_summary(year: int, month: int, record_type: str | None = None) -> list[dict[str, Any]]:
    """月度按一级分类汇总。"""
    conn = get_connection()
    where = "strftime('%Y-%m', e.spent_at) = ?"
    params: list[Any] = [f"{year:04d}-{month:02d}"]
    if record_type:
        where += " AND e.record_type = ?"
        params.append(record_type)

    rows = conn.execute(
        f"""
        SELECT
            p.id AS parent_id,
            p.name AS parent_name,
            p.icon AS parent_icon,
            COUNT(e.id) AS count,
            SUM(e.amount) AS total
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        JOIN categories p ON c.parent_id = p.id
        WHERE {where}
        GROUP BY p.id
        ORDER BY total DESC
        """,
        params,
    ).fetchall()
    return [dict(row) for row in rows]


def get_all_records_for_export(
    year: int | None = None,
    month: int | None = None,
    record_type: str | None = None,
) -> list[Record]:
    """导出用：获取全部记录（无 limit）。"""
    conn = get_connection()
    where: list[str] = []
    params: list[Any] = []

    if year is not None and month is not None:
        where.append("strftime('%Y-%m', e.spent_at) = ?")
        params.append(f"{year:04d}-{month:02d}")
    elif year is not None:
        where.append("strftime('%Y', e.spent_at) = ?")
        params.append(f"{year:04d}")

    if record_type:
        where.append("e.record_type = ?")
        params.append(record_type)

    where_sql = (" WHERE " + " AND ".join(where)) if where else ""
    sql = f"""
        SELECT
            e.id, e.amount, e.category_id, e.record_type, e.note, e.spent_at, e.created_at,
            c.name AS category_name,
            p.name AS parent_category_name,
            p.icon AS parent_category_icon
        FROM expenses e
        JOIN categories c ON e.category_id = c.id
        LEFT JOIN categories p ON c.parent_id = p.id
        {where_sql}
        ORDER BY e.spent_at DESC, e.id DESC
    """
    rows = conn.execute(sql, params).fetchall()
    return [_row_to_record(row) for row in rows]


# ── 内部辅助 ──


def _row_to_category(row: sqlite3.Row) -> Category:
    return Category(
        id=row["id"],
        name=row["name"],
        parent_id=row["parent_id"],
        icon=row["icon"],
        record_type=row["record_type"],
        is_preset=bool(row["is_preset"]),
    )


def _row_to_record(row: sqlite3.Row) -> Record:
    return Record(
        id=row["id"],
        amount=row["amount"],
        category_id=row["category_id"],
        record_type=row["record_type"],
        note=row["note"],
        spent_at=row["spent_at"],
        created_at=row["created_at"],
        category_name=row["category_name"],
        parent_category_name=row["parent_category_name"],
        parent_category_icon=row["parent_category_icon"],
    )
