# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown-it-py==4.0.0"]
# ///
"""检查当前工作树中的文档；不访问外链、运行示例或写入 Git。"""

import re
import subprocess
import unicodedata
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt


MARKDOWN = MarkdownIt("commonmark", {"html": True}).enable("table")
MARKER = re.compile(r"\b(TODO|DONE)\(([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*)\)")
REGISTRATION = re.compile(r"^[ \t]*\|\s*`(TODO|DONE)\(([A-Z][A-Z0-9-]*)\)`\s*\|")


def git(*args: str, cwd: Path | None = None) -> str:
    return subprocess.check_output(["git", *args], cwd=cwd).decode()


class HtmlReferences(HTMLParser):
    def __init__(self, source: str):
        super().__init__()
        self.anchors: list[str] = []
        self.destinations: list[tuple[int, str]] = []
        self.feed(source)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if not value:
                continue
            if name == "id" or (tag == "a" and name == "name"):
                self.anchors.append(value)
            if (tag, name) in {("a", "href"), ("img", "src"), ("source", "src")}:
                self.destinations.append((self.getpos()[0] - 1, value))


@dataclass
class Document:
    anchors: set[str] = field(default_factory=set)
    links: list[tuple[int, str]] = field(default_factory=list)
    markers: list[tuple[int, str, str]] = field(default_factory=list)


def heading_slug(text: str) -> str:
    # GitHub: lowercase, replace spaces with hyphens, remove punctuation/formatting.
    return "".join(
        "-" if char == " " else char
        for char in text.strip().lower()
        if char in " -_" or unicodedata.category(char).startswith(("L", "M", "N"))
    )


def parse(text: str) -> Document:
    doc = Document()
    used_headings: set[str] = set()
    line = 1
    in_heading = False

    def read_html(start: int, source: str) -> None:
        refs = HtmlReferences(source)
        doc.anchors.update(refs.anchors)
        doc.links.extend((start + offset, target) for offset, target in refs.destinations)

    for token in MARKDOWN.parse(text):
        if token.map:
            line = token.map[0] + 1
        if token.type == "heading_open":
            in_heading = True
        elif token.type == "heading_close":
            in_heading = False
        elif token.type == "html_block":
            read_html(line, token.content)
        elif token.type == "inline":
            children = token.children or []
            if in_heading:
                title = "".join(t.content for t in children if t.type in {"text", "code_inline", "image"})
                original = slug = heading_slug(title)
                count = 1
                while slug in used_headings:
                    slug = f"{original}-{count}"
                    count += 1
                used_headings.add(slug)
                doc.anchors.add(slug)
            for child in children:
                if child.type in {"link_open", "image"}:
                    attr = child.attrGet("href" if child.type == "link_open" else "src")
                    if attr:
                        doc.links.append((line, attr))
                elif child.type == "html_inline":
                    read_html(line, child.content)
                elif child.type in {"text", "code_inline"}:
                    doc.markers.extend((line, state, key) for state, key in MARKER.findall(child.content))
    return doc


def check(root: Path) -> tuple[list[str], int, int]:
    files = {
        root / name
        for name in git("ls-files", "-z", "--cached", "--others", "--exclude-standard", cwd=root).split("\0")
        if name and (root / name).is_file()
    }
    targets = files | {root} | {parent for path in files for parent in path.parents if parent.is_relative_to(root)}
    documents = {
        path: parse(path.read_text(encoding="utf-8"))
        for path in sorted(files)
        if path.suffix.lower() == ".md"
    }
    registry: dict[str, str] = {}
    errors: list[str] = []
    local_links = 0

    for number, text in enumerate((root / "TODO.md").read_text(encoding="utf-8").splitlines(), 1):
        if entry := REGISTRATION.match(text):
            state, key = entry.groups()
            if key in registry:
                errors.append(f"TODO.md:{number}: {key} 重复登记")
            registry[key] = state
            # A task may refer to another task further down its registration row.
            documents[root / "TODO.md"].markers.extend(
                (number, state, key) for state, key in MARKER.findall(text[entry.end():])
            )
    documents[root / "TODO.md"].markers = list(dict.fromkeys(documents[root / "TODO.md"].markers))

    for path, doc in documents.items():
        source = path.relative_to(root)
        for line, link in doc.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            local_links += 1
            name = unquote(url.path)
            target = path if not name else (
                root / name.lstrip("/") if name.startswith("/") else path.parent / name
            ).resolve()
            if target not in targets:
                errors.append(f"{source}:{line}: 路径不存在或未纳入仓库：{unquote(link)}")
            elif target in documents and url.fragment and unquote(url.fragment) not in documents[target].anchors:
                errors.append(f"{source}:{line}: Markdown 锚点不存在：{unquote(link)}")
        # ADR 的历史标记按当时口径保留；其本地链接仍参与检查。
        if source.parts[:2] == ("docs", "adr") and path.name != "README.md":
            continue
        for line, state, key in doc.markers:
            if key != "ID" and registry.get(key) != state:
                errors.append(f"{source}:{line}: {state}({key}) 未登记或状态不符")
    return errors, len(documents), local_links


def main() -> int:
    root = Path(git("rev-parse", "--show-toplevel").strip())
    errors, documents, links = check(root)
    for error in errors:
        print(error)
    print(f"检查 {documents} 份 Markdown、{links} 项本地引用，发现 {len(errors)} 处问题。")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
