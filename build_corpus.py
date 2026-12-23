# --source chinese-poetry 
# --output data/input.txt
import argparse
import json
import sys
from pathlib import Path

TEXT_FIELDS = ("paragraphs", "content")

from pathlib import Path
import os

STEAMPP_CA = Path.home() / ".config" / "steampp" / "ca-bundle.pem"


def enable_steampp_ca() -> None:
    """让当前 Python 进程信任 Steam++ 的本地 CA,仅影响本进程。"""
    if not STEAMPP_CA.is_file():
        return
    os.environ.setdefault("REQUESTS_CA_BUNDLE", str(STEAMPP_CA))
    os.environ.setdefault("SSL_CERT_FILE", str(STEAMPP_CA))


enable_steampp_ca





def iter_blocks(node):
    """递归产出每首诗词的正文行列表，只读取 paragraphs 与 content 字段。"""
    if isinstance(node, list):
        for item in node:
            yield from iter_blocks(item)
        return

    if not isinstance(node, dict):
        return

    for field in TEXT_FIELDS:
        value = node.get(field)
        if isinstance(value, str):
            if value.strip():
                yield [value]
                return
        elif (
            isinstance(value, list)
            and value
            and all(isinstance(line, str) for line in value)
            and any(line.strip() for line in value)
        ):
            yield value
            return

    for value in node.values():
        if isinstance(value, (list, dict)):
            yield from iter_blocks(value)


def clean_block(lines):
    """规范化换行、去掉首尾空白与空行，返回一首诗词的正文。"""
    cleaned = []
    for line in lines:
        text = line.replace("\r\n", "\n").replace("\r", "\n").strip()
        if text:
            cleaned.append(text)
    return "\n".join(cleaned)


def collect(source):
    files = sorted(
        path for path in source.rglob("*.json") if ".git" not in path.parts
    )
    texts = []
    for path in files:
        try:
            with path.open("r", encoding="utf-8-sig") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"跳过无法读取的文件：{path}：{exc}", file=sys.stderr)
            continue

        for block in iter_blocks(data):
            text = clean_block(block)
            if text:
                texts.append(text)
    return files, texts


def main():
    parser = argparse.ArgumentParser(
        description="把 chinese-poetry 仓库中的 JSON 正文拼接为语言模型语料。"
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("chinese-poetry"),
        help="chinese-poetry 仓库或其中文本目录的路径。",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/input.txt"),
        help="输出 UTF-8 纯文本的路径。",
    )
    args = parser.parse_args()

    if not args.source.is_dir():
        parser.error(f"源目录不存在：{args.source}")

    files, texts = collect(args.source)
    if not texts:
        parser.error("没有找到可用的诗词正文。")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n\n".join(texts) + "\n", encoding="utf-8")
    print(f"扫描 JSON 文件数：{len(files)}")
    print(f"写入诗词数：{len(texts)}")
    print(f"输出路径：{args.output}")


if __name__ == "__main__":
    main()
