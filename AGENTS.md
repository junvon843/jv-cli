# jv-cli 项目规范

## 项目定位
jv 个人 CLI 工具库，统一命令入口，多工具子命令扩展。

## 目录结构
```
jv-cli/
├── pyproject.toml              # 项目配置 + CLI 入口
├── README.md                   # 项目说明
├── AGENTS.md                   # 本文件：规范与约定
├── knowledge/                  # AI 经验笔记
│   └── pitfalls.md
├── tutorial/                   # 教学文档
├── tests/                      # 测试文件统一放这里，禁止散落在根目录
│   ├── rename/                 # rename 命令测试数据
│   ├── sortimg/                # sortimg 命令测试数据
│   ├── read/                   # read 命令测试数据
│   │   ├── samples/            # 原始文档样本
│   │   ├── outputs/            # 测试输出
│   │   └── checks/             # 检查文件
│   ├── scripts/                # 测试脚本
│   └── misc/                   # 杂项
├── src/
│   └── jv_cli/                 # 主包
│       ├── __init__.py         # 版本号
│       ├── cli.py              # 统一入口，注册所有子命令
│       ├── utils.py            # 公共工具函数
│       └── commands/           # 子命令逻辑
│           ├── __init__.py
│           ├── usage.py        # 存储分析
│           ├── read.py         # 文档阅读
│           ├── rename.py       # 图片原地重命名
│           └── sortimg.py      # 图片按扩展名归子文件夹
```

## 开发约定
- `commands/*.py` 只写纯逻辑函数，不碰 typer（方便测试）
- `cli.py` 负责参数定义和命令注册（typer 层）
- 单命令时必须加 `@app.callback()`，防止 typer 自动降级
- 新增子命令：先在 `commands/` 写逻辑，再在 `cli.py` 注册
- 变量命名 snake_case，文件命名 snake_case
- **所有需要路径处理的地方，统一用 `utils.clean_path()`**
- **测试文件必须统一放 tests/ 目录，禁止在根目录散落 test_xxx**
- **每个文件夹内文件不超过 10 个，超过必须按功能拆分子文件夹**
- 禁止在根目录输出任何临时/测试/产出文件，保持根目录干净

## CLI 入口
```toml
[project.scripts]
jv = "jv_cli.cli:app"
```

## 安装
```bash
uv pip install -e .
```

## 路径处理原则

### 代码层面能做的
- `utils.clean_path()`：去首尾空白、去单双引号、兼容正反斜杠
- 适用于：用户从剪贴板粘贴带引号的路径、手滑多打了空格

### 代码层面做不了的
- **路径包含空格**：`jv rename /path/to/my folder` 会报错，因为 shell 在传入 Python 之前就已经按空格拆成两个参数了
- **必须用户在 shell 层面加引号**：`jv rename "/path/to/my folder"`
- **这是 shell 的行为，不是 bug**，任何 CLI 工具都一样

## 已验证指令

### usage（存储分析）
```bash
jv usage              # 分析当前目录，深度 1
jv usage src --depth 2
jv usage ~/Downloads --by-type
jv usage . --asc
```

### read（文档阅读）
```bash
jv read document.pdf                  # 阅读 PDF
jv read report.docx                   # 阅读 Word
jv read data.xlsx                     # 阅读 Excel
jv read slides.pptx                   # 阅读 PPT
jv read file.pdf -o output.md         # 输出到文件
jv read "C:\Users\name\file.pdf"      # 路径兼容反斜杠+引号
```

### rename（原地重命名）
```bash
jv rename                           # 重命名当前目录图片，深度 1
jv rename ./pics --depth 2          # 递归子目录，每个文件夹独立编号
jv rename ./pics -n                 # 预览模式
jv rename ./pics --start 10         # 从 10 开始编号
jv rename ./pics -p 3               # 固定 3 位序号（001, 002...）
jv rename ./pics -f "img_{n}{ext}"  # 自定义格式
```

### sortimg（按扩展名归子文件夹）
```bash
jv sortimg ./pics                   # 按扩展名归类，深度 1
jv sortimg ./pics --depth 2         # 递归处理子目录
jv sortimg ./pics -n                # 预览模式
```
- 多种扩展名时创建 `jpg/`, `png/` 等子文件夹并编号
- 只有一种扩展名时原地编号，不建子文件夹
- 已归类的子文件夹不会重复处理
