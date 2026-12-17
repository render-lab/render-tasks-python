"""Deterministic Markdown conversion matching the TypeScript pack's supported subset."""

from __future__ import annotations

import re
from typing import Any

MAX_RICH_TEXT_LENGTH = 2000
MAX_BLOCKS_PER_REQUEST = 100


def chunk_blocks(items: list[Any], size: int = MAX_BLOCKS_PER_REQUEST) -> list[list[Any]]:
    if size < 1:
        raise ValueError("chunk size must be positive")
    return [items[i : i + size] for i in range(0, len(items), size)]


def rich_text_to_plain(rich: list[Any]) -> str:
    return "".join(
        r.get("plain_text")
        if r.get("plain_text") is not None
        else (r.get("text") or {}).get("content", "")
        for r in rich or []
    )


def styled_items(content: str, style: dict[str, bool], link: str | None = None) -> list[Any]:
    # Python slices Unicode code points, avoiding split surrogate pairs in JSON.
    result = []
    for i in range(0, len(content), MAX_RICH_TEXT_LENGTH):
        item: dict[str, Any] = {
            "type": "text",
            "text": {"content": content[i : i + MAX_RICH_TEXT_LENGTH]},
        }
        if link:
            item["text"]["link"] = {"url": link}
        annotations = {k: True for k in ("bold", "italic", "strikethrough", "code") if style.get(k)}
        if annotations:
            item["annotations"] = annotations
        result.append(item)
    return result


def find_delimiter(src: str, delim: str, start: int, run: bool = False) -> int:
    i = start
    while i <= len(src) - len(delim):
        if src[i] == "\\":
            i += 2
            continue
        if src.startswith(delim, i):
            if run:
                while i + len(delim) < len(src) and src[i + len(delim)] == delim[0]:
                    i += 1
            return i
        i += 1
    return -1


def find_underscore_closer(src: str, delim: str, start: int) -> int:
    # Single and double underscores inside identifiers are literal. A later
    # delimiter can still close emphasis, as in _under_score_.
    if start > len(delim) and src[start - len(delim) - 1].isalnum():
        return -1
    while (end := find_delimiter(src, delim, start)) >= 0:
        after = end + len(delim)
        while after < len(src) and src[after] == "_":
            after += 1
        if not src[end - 1].isspace() and not src[after : after + 1].isalnum():
            return after - 2 if delim == "__" else end
        start = after
    return -1


def parse_link(src: str, at: int) -> tuple[str, str, int] | None:
    depth, i = 1, at + 1
    while i < len(src) and depth:
        if src[i] == "\\":
            i += 1
        elif src[i] == "[":
            depth += 1
        elif src[i] == "]":
            depth -= 1
        i += 1
    if depth or i >= len(src) or src[i] != "(":
        return None
    close = src.find(")", i + 1)
    return None if close < 0 else (src[at + 1 : i - 1], src[i + 1 : close].strip(), close + 1)


def inline_to_rich_text(
    src: str, style: dict[str, bool] | None = None, link: str | None = None
) -> list[Any]:
    style = style or {}
    out: list[Any] = []
    plain = ""

    def flush() -> None:
        nonlocal plain
        out.extend(styled_items(plain, style, link))
        plain = ""

    i = 0
    while i < len(src):
        ch = src[i]
        if ch == "\\" and i + 1 < len(src):
            plain += src[i + 1]
            i += 2
            continue
        if ch == "`":
            end = src.find("`", i + 1)
            if end > i:
                flush()
                out.extend(styled_items(src[i + 1 : end], {**style, "code": True}, link))
                i = end + 1
                continue
        matched = False
        for delim, key in (
            ("~~", "strikethrough"),
            ("**", "bold"),
            ("__", "bold"),
            ("*", "italic"),
            ("_", "italic"),
        ):
            if not src.startswith(delim, i):
                continue
            if delim in ("_", "__"):
                end = find_underscore_closer(src, delim, i + len(delim))
            else:
                end = find_delimiter(src, delim, i + len(delim), len(delim) == 2)
            if end > i + len(delim):
                flush()
                out.extend(
                    inline_to_rich_text(src[i + len(delim) : end], {**style, key: True}, link)
                )
                i = end + len(delim)
                matched = True
                break
        if matched:
            continue
        if ch == "[":
            parsed = parse_link(src, i)
            if parsed and parsed[1]:
                flush()
                out.extend(inline_to_rich_text(parsed[0], style, parsed[1]))
                i = parsed[2]
                continue
        plain += ch
        i += 1
    flush()
    return out


def rich_text_to_markdown(rich: list[Any]) -> str:
    segments: list[dict[str, Any]] = []
    for r in rich or []:
        content = rich_text_to_plain([r])
        if not content:
            continue
        ann = {
            k: bool((r.get("annotations") or {}).get(k))
            for k in ("bold", "italic", "strikethrough", "code")
        }
        url = ((r.get("text") or {}).get("link") or {}).get("url")
        if url is None:
            url = r.get("href") or ""
        if segments and segments[-1]["ann"] == ann and segments[-1]["url"] == url:
            segments[-1]["content"] += content
        else:
            segments.append({"content": content, "ann": ann, "url": url})

    def wrap(seg: dict[str, Any]) -> str:
        s = str(seg["content"])
        for key, delim in (("code", "`"), ("strikethrough", "~~"), ("italic", "*"), ("bold", "**")):
            if seg["ann"][key]:
                s = delim + s + delim
        return s

    parts, i = [], 0
    while i < len(segments):
        url = segments[i]["url"]
        if url:
            inner = ""
            while i < len(segments) and segments[i]["url"] == url:
                inner += wrap(segments[i])
                i += 1
            parts.append(f"[{inner}]({url})")
        else:
            parts.append(wrap(segments[i]))
            i += 1
    return "".join(parts)


LANGUAGES: set[str] = set(
    [
        "abap",
        "arduino",
        "bash",
        "basic",
        "c",
        "clojure",
        "coffeescript",
        "c++",
        "c#",
        "css",
        "dart",
        "diff",
        "docker",
        "elixir",
        "elm",
        "erlang",
        "flow",
        "fortran",
        "f#",
        "gherkin",
        "glsl",
        "go",
        "graphql",
        "groovy",
        "haskell",
        "html",
        "java",
        "javascript",
        "json",
        "julia",
        "kotlin",
        "latex",
        "less",
        "lisp",
        "livescript",
        "lua",
        "makefile",
        "markdown",
        "markup",
        "matlab",
        "mermaid",
        "nix",
        "objective-c",
        "ocaml",
        "pascal",
        "perl",
        "php",
        "plain text",
        "powershell",
        "prolog",
        "protobuf",
        "python",
        "r",
        "reason",
        "ruby",
        "rust",
        "sass",
        "scala",
        "scheme",
        "scss",
        "shell",
        "sql",
        "swift",
        "typescript",
        "vb.net",
        "verilog",
        "vhdl",
        "visual basic",
        "webassembly",
        "xml",
        "yaml",
    ]
)
ALIASES: dict[str, str] = {
    "ts": "typescript",
    "tsx": "typescript",
    "js": "javascript",
    "jsx": "javascript",
    "mjs": "javascript",
    "cjs": "javascript",
    "py": "python",
    "rb": "ruby",
    "golang": "go",
    "rs": "rust",
    "yml": "yaml",
    "sh": "shell",
    "zsh": "shell",
    "cpp": "c++",
    "cs": "c#",
    "csharp": "c#",
    "kt": "kotlin",
    "objc": "objective-c",
    "dockerfile": "docker",
    "md": "markdown",
    "tex": "latex",
    "ps1": "powershell",
    "text": "plain text",
    "txt": "plain text",
    "plaintext": "plain text",
}


def map_code_language(tag: str | None) -> str:
    word = (tag or "").strip().split()
    key = word[0].lower() if word else ""
    key = ALIASES.get(key, key)
    return key if key in LANGUAGES else "plain text"


def text_block(kind: str, rich: list[Any]) -> dict[str, Any]:
    return {"object": "block", "type": kind, kind: {"rich_text": rich}}


def split_table_row(line: str) -> list[str]:
    s = line.strip().removeprefix("|").removesuffix("|")
    cells, cur, i = [], "", 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            cur += s[i : i + 2]
            i += 2
            continue
        if s[i] == "|":
            cells.append(cur.strip())
            cur = ""
        else:
            cur += s[i]
        i += 1
    return [*cells, cur.strip()]


def markdown_to_blocks(markdown: str) -> list[Any]:
    lines = markdown.split("\n")
    blocks: list[Any] = []
    stack: list[tuple[int, dict[str, Any]]] = []

    def top(block: dict[str, Any]) -> None:
        stack.clear()
        blocks.append(block)

    def attach(indent: str, block: dict[str, Any]) -> None:
        width = sum(4 if c == "\t" else 1 for c in indent)
        while stack and width <= stack[-1][0]:
            stack.pop()
        if stack:
            parent = stack[-1][1]
            parent[parent["type"]].setdefault("children", []).append(block)
        else:
            blocks.append(block)
        stack.append((width, block))

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        i += 1
        if fence := re.match(r"^\s*```(.*)$", line):
            body = []
            while i < len(lines) and not re.match(r"^\s*```\s*$", lines[i]):
                body.append(lines[i])
                i += 1
            i += 1
            top(
                {
                    "object": "block",
                    "type": "code",
                    "code": {
                        "rich_text": styled_items("\n".join(body), {}),
                        "language": map_code_language(fence[1]),
                    },
                }
            )
            continue
        if not line.strip():
            continue
        if re.match(r"^\s*>", line):
            parts = [re.sub(r"^\s*>\s?", "", line)]
            while i < len(lines) and re.match(r"^\s*>", lines[i]):
                parts.append(re.sub(r"^\s*>\s?", "", lines[i].rstrip()))
                i += 1
            top(text_block("quote", inline_to_rich_text("\n".join(parts))))
            continue
        if (
            "|" in line
            and i < len(lines)
            and "-" in lines[i]
            and "|" in lines[i]
            and re.fullmatch(r"\s*\|?[\s:|\-]+\|?\s*", lines[i])
        ):
            rows = [split_table_row(line)]
            i += 1
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(split_table_row(lines[i]))
                i += 1
            width = max(map(len, rows))
            top(
                {
                    "object": "block",
                    "type": "table",
                    "table": {
                        "table_width": width,
                        "has_column_header": True,
                        "has_row_header": False,
                        "children": [
                            {
                                "object": "block",
                                "type": "table_row",
                                "table_row": {
                                    "cells": [
                                        inline_to_rich_text(row[c] if c < len(row) else "")
                                        for c in range(width)
                                    ]
                                },
                            }
                            for row in rows
                        ],
                    },
                }
            )
            continue
        if re.fullmatch(r"\s*(-{3,}|\*{3,}|_{3,})\s*", line):
            top({"object": "block", "type": "divider", "divider": {}})
            continue
        if match := re.match(r"^(#{1,6})\s+(.*)$", line):
            top(text_block(f"heading_{min(len(match[1]), 3)}", inline_to_rich_text(match[2])))
            continue
        if match := re.match(r"^(\s*)[-*+]\s+\[([ xX])\]\s+(.*)$", line):
            item = text_block("to_do", inline_to_rich_text(match[3]))
            item["to_do"]["checked"] = match[2].lower() == "x"
            attach(match[1], item)
            continue
        if match := re.match(r"^(\s*)[-*+]\s+(.*)$", line):
            attach(match[1], text_block("bulleted_list_item", inline_to_rich_text(match[2])))
            continue
        if match := re.match(r"^(\s*)\d+[.)]\s+(.*)$", line):
            attach(match[1], text_block("numbered_list_item", inline_to_rich_text(match[2])))
            continue
        top(text_block("paragraph", inline_to_rich_text(line.strip())))
    return blocks


_LIST_ITEMS = {"bulleted_list_item", "numbered_list_item", "to_do"}
# These are the only blocks whose children the renderer consumes.
RENDER_CHILDREN = _LIST_ITEMS | {"table"}


def blocks_to_markdown(blocks: list[Any]) -> str:
    lines: list[str] = []

    def render(items: list[Any], depth: int) -> None:
        pad, numbered = "  " * depth, 0
        previous = None
        for block in items:
            before = len(lines)
            kind = block.get("type", "")
            data = block.get(kind) or {}
            rich = data.get("rich_text") or []
            text = rich_text_to_markdown(rich)
            children = data.get("children") or []
            if kind != "numbered_list_item":
                numbered = 0
            if kind in ("heading_1", "heading_2", "heading_3"):
                lines.append("#" * int(kind[-1]) + " " + text)
            elif kind in _LIST_ITEMS:
                if kind == "numbered_list_item":
                    numbered += 1
                prefix = (
                    "- "
                    if kind == "bulleted_list_item"
                    else f"{numbered}. "
                    if kind == "numbered_list_item"
                    else ("- [x] " if data.get("checked") else "- [ ] ")
                )
                lines.append(pad + prefix + text)
                render(children, depth + 1)
            elif kind == "code":
                lines.append(
                    "```"
                    + (data.get("language", "") if data.get("language") != "plain text" else "")
                    + "\n"
                    + rich_text_to_plain(rich)
                    + "\n```"
                )
            elif kind == "quote":
                lines.extend("> " + part for part in text.split("\n"))
            elif kind == "divider":
                lines.append("---")
            elif kind == "table":
                rows = [
                    [rich_text_to_markdown(c) for c in (r.get("table_row") or {}).get("cells", [])]
                    for r in children
                    if r.get("type") == "table_row"
                ]
                if rows:
                    width = max(map(len, rows))

                    def fmt(row: list[str], width: int = width) -> str:
                        return "| " + " | ".join(row + [""] * (width - len(row))) + " |"

                    lines.extend(
                        [fmt(rows[0]), fmt(["---"] * width), *[fmt(row) for row in rows[1:]]]
                    )
            elif kind != "table_row" and text:
                lines.append(pad + text)

            # Only emitted top-level blocks establish a paragraph boundary.
            if depth == 0 and len(lines) > before:
                if previous is not None and not (kind in _LIST_ITEMS and previous in _LIST_ITEMS):
                    lines.insert(before, "")
                previous = kind

    render(blocks, 0)
    return "\n".join(lines)
