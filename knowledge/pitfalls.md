# jv-cli 开发踩坑记录

## 坑1：typer 单命令自动降级

**现象**：只有一个 `@app.command()` 时，`jv usage` 会变成 `jv`（单命令），子命令名失效。

**根因**：typer 在只有一个命令时自动降级为单命令模式。

**解决**：加 `@app.callback()` 强制保持多命令模式：

```python
@app.callback()
def main():
    pass
```

## 坑2：typer 函数名自动转 kebab-case

**现象**：函数名 `usage_cmd` 变成命令名 `usage-cmd`。

**解决**：显式指定 `name`：

```python
@app.command(name="usage")
def usage_cmd(...):
    ...
```

## 坑3：editable install 装错环境

**现象**：`uv pip install -e .` 把包装到了其他项目的 `.venv` 里。

**根因**：`VIRTUAL_ENV` 环境变量指向了之前激活的环境。

**解决**：显式指定 Python 路径：

```bash
unset VIRTUAL_ENV
uv pip install --python $(pwd)/.venv/Scripts/python.exe -e .
```

## 坑4：PYTHONHOME 被 Python 3.14 污染

**现象**：构建 editable install 时 hatchling 报错，引用了损坏的 Python 3.14 typing 模块。

**根因**：环境变量 `PYTHONHOME` 和 `UV_INTERNAL__PYTHONHOME` 被设成了 Python 3.14 的路径。

**解决**：每次运行前 `unset PYTHONHOME && unset UV_INTERNAL__PYTHONHOME`。

## 坑5：markitdown 中文乱码

**现象**：markitdown 提取 PDF/DOCX/XLSX 中文全部乱码。

**根因**：markitdown 底层 mammoth（docx）和 pdfminer（pdf）有编码 bug。

**解决**：换方案——PDF 用 pymupdf4llm，DOCX 用 python-docx，XLSX 用 openpyxl。

## 坑6：stdout GBK 编码导致中文显示乱码

**现象**：Python `print()` 中文显示为 `����`。

**根因**：Windows bash 终端编码是 GBK，Python stdout 输出 UTF-8 时被误解析。

**解决**：文件内容本身是正确的 UTF-8，用 `cat` 或编辑器查看即可。不是代码 bug。

## 坑7：特殊编码 docx 文件

**现象**：某些 docx 的 XML 中 `<w:t>` 内容存的是 Unicode 替换字符 `�`。

**根因**：文件使用了非标准字体编码（如华文行楷的 Glyph ID）。

**解决**：标准文档正常，特殊文件无法修复。提示用户这是源文件问题。
