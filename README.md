# jv-cli

jv 个人 CLI 工具库，统一命令入口，支持存储分析和文档阅读。

## 安装

```bash
cd jv-cli
uv pip install -e .
```

激活虚拟环境后即可使用：

```bash
source .venv/Scripts/activate   # Windows Git Bash
# 或
.venv\Scripts\activate.bat      # Windows CMD
```

## 命令

### jv usage — 存储分析

```bash
# 分析当前目录
jv usage

# 分析指定目录，深度 2
jv usage ~/Downloads --depth 2

# 按文件类型分组
jv usage ~/Downloads --by-type

# 升序排列（小的在上面）
jv usage . --asc
```

### jv read — 文档阅读

```bash
# 阅读 PDF
jv read document.pdf

# 阅读 Word
jv read report.docx

# 阅读 Excel
jv read data.xlsx

# 阅读 PPT
jv read slides.pptx

# 输出到文件
jv read book.pdf --output book.md
jv read note.docx -o note.md

# 路径兼容：正反斜杠、单双引号都行
jv read "C:\Users\name\file.pdf"
jv read 'C:/Users/name/file.pdf'
```

## 支持格式

| 格式 | 说明 |
|------|------|
| .pdf | 提取文本，保留标题结构，图片标记为省略 |
| .docx | 提取段落和表格，标题转 markdown 标题 |
| .xlsx / .xls | 每个工作表转为一个 markdown 表格 |
| .pptx | 每页转为二级标题 + 文本内容 |

## 输出示例

**PDF**：
```markdown
## 标题

正文内容...

**==> picture [10 x 11] intentionally omitted <==**
```

**DOCX**：
```markdown
# 一级标题

正文段落

| 姓名 | 年龄 |
| --- | --- |
| 张三 | 25 |
```

**XLSX**：
```markdown
## Sheet1

| 姓名 | 年龄 |
| --- | --- |
| 李四 | 30 |

## Sheet2

| 项目 | 进度 |
| --- | --- |
| 开发 | 80% |
```

**PPTX**：
```markdown
## 第 1 页

标题
正文内容。

## 第 2 页

...
```

## 注意

- 输出文件用 UTF-8 编码，请用支持 UTF-8 的编辑器打开
- 部分特殊编码文档（使用了非常规字体的旧文件）可能提取失败
- 扫描版 PDF（图片型）无法提取文字
- .doc 旧格式暂不支持，请先转换为 .docx
