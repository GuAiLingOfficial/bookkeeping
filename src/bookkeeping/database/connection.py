"""数据库连接和表结构管理。"""

import sqlite3
import sys
from pathlib import Path


def get_db_path() -> Path:
    """返回数据库文件路径（在应用目录下）。"""
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).parent
    else:
        base = Path(__file__).resolve().parent.parent.parent.parent
    return base / "bookkeeping.db"


_connection: sqlite3.Connection | None = None


def get_connection() -> sqlite3.Connection:
    """获取数据库连接（单例）。"""
    global _connection
    if _connection is None:
        db_path = get_db_path()
        _connection = sqlite3.connect(str(db_path))
        _connection.row_factory = sqlite3.Row
        _connection.execute("PRAGMA journal_mode=WAL")
        _connection.execute("PRAGMA foreign_keys=ON")
    return _connection


def init_database() -> None:
    """初始化数据库：创建表、迁移、插入默认分类。"""
    conn = get_connection()
    _create_tables(conn)
    _migrate(conn)
    _seed_categories(conn)
    conn.commit()


def _create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            parent_id   INTEGER REFERENCES categories(id),
            icon        TEXT    DEFAULT '',
            record_type TEXT    DEFAULT '',
            is_preset   INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS expenses (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            amount      REAL    NOT NULL,
            category_id INTEGER NOT NULL REFERENCES categories(id),
            note        TEXT    DEFAULT '',
            spent_at    TEXT    NOT NULL DEFAULT (date('now', 'localtime')),
            created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE INDEX IF NOT EXISTS idx_expenses_spent_at ON expenses(spent_at);
        CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category_id);
        """
    )


def _migrate(conn: sqlite3.Connection) -> None:
    """数据库迁移：追加新字段和收入分类。"""
    # === expenses 表迁移 ===
    cols = [row["name"] for row in conn.execute("PRAGMA table_info(expenses)")]
    if "record_type" not in cols:
        conn.execute(
            "ALTER TABLE expenses ADD COLUMN record_type TEXT NOT NULL DEFAULT 'expense'"
        )

    # === categories 表迁移 ===
    cat_cols = [row["name"] for row in conn.execute("PRAGMA table_info(categories)")]

    if "record_type" not in cat_cols:
        conn.execute("ALTER TABLE categories ADD COLUMN record_type TEXT DEFAULT ''")
        # 为已有的一级分类回填 record_type
        _backfill_category_record_type(conn)

    if "is_preset" not in cat_cols:
        conn.execute("ALTER TABLE categories ADD COLUMN is_preset INTEGER DEFAULT 1")

    # 迁移：添加收入分类（只在已有分类数据的数据库执行）
    total_cats = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    if total_cats > 0:
        income_exists = conn.execute(
            "SELECT COUNT(*) FROM categories WHERE name = '工资收入' AND parent_id IS NULL"
        ).fetchone()[0]
        if income_exists == 0:
            _seed_income_categories(conn)


def _backfill_category_record_type(conn: sqlite3.Connection) -> None:
    """为迁移前的已有分类回填 record_type。"""
    expense_names = ("餐饮美食", "交通出行", "购物消费", "住房物业",
                     "休闲娱乐", "医疗保健", "学习教育", "人情社交",
                     "通讯网络", "其他支出")
    placeholders = ",".join("?" for _ in expense_names)
    conn.execute(
        f"UPDATE categories SET record_type='expense' WHERE parent_id IS NULL AND name IN ({placeholders})",
        expense_names,
    )
    income_names = ("工资收入", "投资收益", "兼职外快", "红包收入", "其他收入")
    placeholders = ",".join("?" for _ in income_names)
    conn.execute(
        f"UPDATE categories SET record_type='income' WHERE parent_id IS NULL AND name IN ({placeholders})",
        income_names,
    )


def _seed_categories(conn: sqlite3.Connection) -> None:
    """插入默认分类（含支出和收入）。"""
    count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    if count > 0:
        return

    # ---- 支出分类 ----
    expense_parents: list[tuple[str, str | None, str, str]] = [
        ("餐饮美食", None, "🍜", "expense"),
        ("交通出行", None, "🚗", "expense"),
        ("购物消费", None, "🛒", "expense"),
        ("住房物业", None, "🏠", "expense"),
        ("休闲娱乐", None, "🎮", "expense"),
        ("医疗保健", None, "🏥", "expense"),
        ("学习教育", None, "📚", "expense"),
        ("人情社交", None, "🎁", "expense"),
        ("通讯网络", None, "☎️", "expense"),
        ("其他支出", None, "📦", "expense"),
    ]
    conn.executemany(
        "INSERT INTO categories (name, parent_id, icon, record_type, is_preset) VALUES (?, ?, ?, ?, ?)",
        [(n, p, i, 'expense', 1) for n, p, i, _ in expense_parents],
    )

    # ---- 收入分类 ----
    income_parents: list[tuple[str, str | None, str, str]] = [
        ("工资收入", None, "💰", "income"),
        ("投资收益", None, "📈", "income"),
        ("兼职外快", None, "💼", "income"),
        ("红包收入", None, "🧧", "income"),
        ("其他收入", None, "💵", "income"),
    ]
    conn.executemany(
        "INSERT INTO categories (name, parent_id, icon, record_type, is_preset) VALUES (?, ?, ?, ?, ?)",
        [(n, p, i, 'income', 1) for n, p, i, _ in income_parents],
    )

    # 获取所有一级分类 ID
    rows = conn.execute("SELECT id, name FROM categories WHERE parent_id IS NULL").fetchall()
    id_map = {row["name"]: row["id"] for row in rows}

    # ---- 二级子分类 ----
    sub_categories: list[tuple[str, int]] = [
        # 餐饮美食
        ("早餐", id_map["餐饮美食"]),
        ("午餐", id_map["餐饮美食"]),
        ("晚餐", id_map["餐饮美食"]),
        ("外卖", id_map["餐饮美食"]),
        ("零食饮料", id_map["餐饮美食"]),
        ("水果", id_map["餐饮美食"]),
        # 交通出行
        ("公交地铁", id_map["交通出行"]),
        ("打车", id_map["交通出行"]),
        ("加油", id_map["交通出行"]),
        ("停车费", id_map["交通出行"]),
        ("过路费", id_map["交通出行"]),
        # 购物消费
        ("服装鞋帽", id_map["购物消费"]),
        ("日用品", id_map["购物消费"]),
        ("电子产品", id_map["购物消费"]),
        ("家居杂物", id_map["购物消费"]),
        # 住房物业
        ("房租/房贷", id_map["住房物业"]),
        ("水费", id_map["住房物业"]),
        ("电费", id_map["住房物业"]),
        ("燃气费", id_map["住房物业"]),
        ("物业费", id_map["住房物业"]),
        ("维修", id_map["住房物业"]),
        # 休闲娱乐
        ("电影", id_map["休闲娱乐"]),
        ("游戏", id_map["休闲娱乐"]),
        ("旅游", id_map["休闲娱乐"]),
        ("运动健身", id_map["休闲娱乐"]),
        ("聚会", id_map["休闲娱乐"]),
        # 医疗保健
        ("门诊", id_map["医疗保健"]),
        ("药品", id_map["医疗保健"]),
        ("体检", id_map["医疗保健"]),
        ("住院", id_map["医疗保健"]),
        # 学习教育
        ("书籍", id_map["学习教育"]),
        ("课程", id_map["学习教育"]),
        ("培训", id_map["学习教育"]),
        ("考试", id_map["学习教育"]),
        # 人情社交
        ("红包", id_map["人情社交"]),
        ("礼金", id_map["人情社交"]),
        ("聚餐", id_map["人情社交"]),
        ("礼物", id_map["人情社交"]),
        # 通讯网络
        ("话费", id_map["通讯网络"]),
        ("网费", id_map["通讯网络"]),
        # 其他支出
        ("其他", id_map["其他支出"]),
        # 工资收入
        ("工资", id_map["工资收入"]),
        ("奖金", id_map["工资收入"]),
        ("补贴", id_map["工资收入"]),
        # 投资收益
        ("基金", id_map["投资收益"]),
        ("股票", id_map["投资收益"]),
        ("利息", id_map["投资收益"]),
        # 兼职外快
        ("兼职", id_map["兼职外快"]),
        ("稿费", id_map["兼职外快"]),
        ("咨询", id_map["兼职外快"]),
        # 红包收入
        ("微信红包", id_map["红包收入"]),
        ("礼金", id_map["红包收入"]),
        # 其他收入
        ("退款", id_map["其他收入"]),
        ("中奖", id_map["其他收入"]),
        ("其他", id_map["其他收入"]),
    ]

    conn.executemany(
        "INSERT INTO categories (name, parent_id, icon, record_type, is_preset) VALUES (?, ?, ?, ?, ?)",
        [(n, pid, "", '', 1) for n, pid in sub_categories],
    )


def _seed_income_categories(conn: sqlite3.Connection) -> None:
    """向已有数据库追加收入分类（迁移用）。"""
    income_parents: list[tuple[str, str | None, str]] = [
        ("工资收入", None, "💰"),
        ("投资收益", None, "📈"),
        ("兼职外快", None, "💼"),
        ("红包收入", None, "🧧"),
        ("其他收入", None, "💵"),
    ]
    conn.executemany(
        "INSERT INTO categories (name, parent_id, icon, record_type, is_preset) VALUES (?, ?, ?, ?, ?)",
        [(n, p, i, 'income', 1) for n, p, i in income_parents],
    )

    rows = conn.execute(
        "SELECT id, name FROM categories WHERE parent_id IS NULL AND name IN "
        "('工资收入','投资收益','兼职外快','红包收入','其他收入')"
    ).fetchall()
    id_map = {row["name"]: row["id"] for row in rows}

    income_subs: list[tuple[str, int]] = [
        ("工资", id_map["工资收入"]),
        ("奖金", id_map["工资收入"]),
        ("补贴", id_map["工资收入"]),
        ("基金", id_map["投资收益"]),
        ("股票", id_map["投资收益"]),
        ("利息", id_map["投资收益"]),
        ("兼职", id_map["兼职外快"]),
        ("稿费", id_map["兼职外快"]),
        ("咨询", id_map["兼职外快"]),
        ("微信红包", id_map["红包收入"]),
        ("礼金", id_map["红包收入"]),
        ("退款", id_map["其他收入"]),
        ("中奖", id_map["其他收入"]),
        ("其他", id_map["其他收入"]),
    ]
    conn.executemany(
        "INSERT INTO categories (name, parent_id, icon, record_type, is_preset) VALUES (?, ?, ?, ?, ?)",
        [(n, pid, "", '', 1) for n, pid in income_subs],
    )
