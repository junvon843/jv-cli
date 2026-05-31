from pathlib import Path


def clean_path(path_str: str) -> Path:
    """清理路径字符串：去首尾空白、去单双引号、转 Path。

    注意：此函数只能处理已进入 Python 的路径字符串。
    如果路径本身包含空格，必须在 shell 层面用引号包裹，
    否则 shell 会在传入 Python 之前就把参数拆散了。
    """
    path_str = path_str.strip().strip('"').strip("'")
    return Path(path_str)
