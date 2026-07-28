"""
数据库模块测试。

使用临时数据库测试，避免影响实际数据。
注意：connection.py 默认使用文件数据库，测试时通过 monkeypatch 替换为内存数据库。
"""

import sqlite3

import pytest

from bookkeeping.database.connection import _create_tables, _seed_categories


@pytest.fixture
def conn():
    """提供内存数据库连接。"""
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    yield connection
    connection.close()


def test_create_tables(conn: sqlite3.Connection) -> None:
    """测试建表语句能否正常执行。"""
    _create_tables(conn)

    # 验证表存在
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    table_names = [row["name"] for row in tables]
    assert "categories" in table_names
    assert "expenses" in table_names


def test_seed_categories(conn: sqlite3.Connection) -> None:
    """测试默认分类数据是否正确插入。"""
    _create_tables(conn)
    _seed_categories(conn)

    # 验证一级分类（支出 + 收入）
    parents = conn.execute(
        "SELECT name FROM categories WHERE parent_id IS NULL ORDER BY id"
    ).fetchall()
    parent_names = [row["name"] for row in parents]

    # 支出大类
    assert "餐饮美食" in parent_names
    assert "交通出行" in parent_names
    assert "购物消费" in parent_names
    # 收入大类
    assert "工资收入" in parent_names
    assert "投资收益" in parent_names

    # 验证二级分类
    meal_id = conn.execute(
        "SELECT id FROM categories WHERE name = ?", ("餐饮美食",)
    ).fetchone()["id"]
    sub_names = conn.execute(
        "SELECT name FROM categories WHERE parent_id = ? ORDER BY id",
        (meal_id,),
    ).fetchall()
    subs = [row["name"] for row in sub_names]
    assert "早餐" in subs
    assert "午餐" in subs
    assert "晚餐" in subs


def test_seed_categories_idempotent(conn: sqlite3.Connection) -> None:
    """测试分类初始化幂等 —— 多次调用不应重复插入。"""
    _create_tables(conn)
    _seed_categories(conn)
    count1 = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]

    _seed_categories(conn)
    count2 = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]

    assert count1 == count2, "重复 seed 不应增加数据"


def test_foreign_key_enforcement(conn: sqlite3.Connection) -> None:
    """测试外键约束（expenses.category_id 必须存在）。"""
    _create_tables(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO expenses (amount, category_id) VALUES (?, ?)",
            (10.0, 999),  # 不存在的分类 ID
        )
