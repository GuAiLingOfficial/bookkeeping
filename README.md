# 黑马记账

> 一款运行在 Windows 上的个人记账应用，轻松记录和管理日常花销。

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python)
![PySide6](https://img.shields.io/badge/PySide6-6.11-41CD52?logo=qt)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 🚀 快速开始

### 下载安装

从 [Releases](https://github.com/GuAiLingOfficial/bookkeeping/releases) 页面下载最新版的 `黑马记账.exe`，双击运行即可。

> 首次运行时 Windows 可能弹出安全警告，点击「更多信息」→「仍要运行」即可。

### 从源码运行

```bash
# 克隆仓库
git clone git@github.com:GuAiLingOfficial/bookkeeping.git
cd bookkeeping

# 安装依赖
pip install -r requirements.txt

# 运行应用
python -m src.bookkeeping
```

---

## ✨ 功能特性

- **📝 记账** — 记录每笔支出/收入的金额、分类、日期和备注
- **📂 分类管理** — 支持预置分类和自建分类，用户可自由增删改自己的分类
- **📊 账单列表** — 按日期/分类筛选和查看历史记录
- **📈 数据统计** — 支出汇总、分类占比等可视化统计
- **🌙 深色模式** — 支持一键切换深色/浅色主题
- **📦 单文件打包** — 打包为独立 exe，无需安装 Python 环境

---

## 📁 分类体系

### 支出（10 大类 → 42 小类）

| 一级大类 | 二级小类 |
|---------|---------|
| 🍜 餐饮美食 | 早餐、午餐、晚餐、外卖、零食饮料、水果 |
| 🚗 交通出行 | 公交地铁、打车、加油、停车费、过路费 |
| 🛒 购物消费 | 服装鞋帽、日用品、电子产品、家居杂物 |
| 🏠 住房物业 | 房租/房贷、水费、电费、燃气费、物业费、维修 |
| 🎮 休闲娱乐 | 电影、游戏、旅游、运动健身、聚会 |
| 🏥 医疗保健 | 门诊、药品、体检、住院 |
| 📚 学习教育 | 书籍、课程、培训、考试 |
| 🎁 人情社交 | 红包、礼金、聚餐、礼物 |
| ☎️ 通讯网络 | 话费、网费 |
| 📦 其他支出 | 其他支出 |

### 收入（5 大类 → 13 小类）

| 一级大类 | 二级小类 |
|---------|---------|
| 💼 工资收入 | 工资、奖金、补贴 |
| 📈 投资收益 | 基金、股票、理财 |
| 💪 兼职外快 | 兼职、副业 |
| 🧧 红包收入 | 红包、礼金 |
| 📦 其他收入 | 其他收入 |

> 预置分类受保护不可修改，用户可以在 APP 中自由增删改 **自建分类**。

---

## 🛠 技术栈

| 项目 | 内容 |
|------|------|
| 语言 | Python 3.13 |
| 界面框架 | PySide6 (Qt6) |
| 数据库 | SQLite3 |
| 打包工具 | PyInstaller |
| 开发工具 | ruff（代码检查）、mypy（类型检查） |

---

## 📦 打包为 exe

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "黑马记账" \
  --add-data "src/bookkeeping:bookkeeping" \
  --hidden-import PySide6.QtXml \
  src/bookkeeping/__main__.py
```

输出在 `dist/黑马记账.exe`。

---

## 📋 版本历史

| 版本 | 说明 |
|------|------|
| v1.1 | ✨ 新增分类管理功能 — 用户可增删改自建分类 |
| v1.0 | 🎉 初始版本 — 记账、分类、统计、深色模式 |

---

## 📄 许可证

[MIT](LICENSE)
