---
name: rebuild-app
description: 重新打包黑马记账为 .exe
---

# 重新打包黑马记账

```bash
cd d:/code/vibecoding/bookkeeping
source .venv/Scripts/activate
pip install pyinstaller
pyinstaller --onefile --windowed --name "黑马记账" \
  --add-data "src/bookkeeping:bookkeeping" \
  --hidden-import PySide6.QtXml \
  --distpath dist \
  --workpath build \
  --clean \
  --noconfirm \
  src/bookkeeping/__main__.py
```
