# jv read 命令使用指南

## 安装

```bash
cd jv-cli
uv pip install -e .
```

## 用法

```bash
# 读取文件，输出到控制台
jv read document.pdf
jv read report.docx
jv read data.xlsx
jv read slides.pptx

# 输出到文件
jv read book.pdf --output book.md
jv read note.docx -o note.md

# 路径兼容：正反斜杠、单双引号都行
jv read "C:\Users\name\file.pdf"
jv read 'C:/Users/name/file.pdf'
jv read C:\Users\name\file.pdf

# 不支持的格式会提示
jv read old.doc
# [ERR] .doc 旧格式暂不支持，请先转换为 .docx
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

- 路径兼容：支持 `"` / `'` / 无引号、正斜杠 `/` / 反斜杠 `\`
- 部分特殊编码文档可能提取失败
- 扫描版 PDF（图片型）无法提取文字
- 输出文件用 UTF-8 编码
