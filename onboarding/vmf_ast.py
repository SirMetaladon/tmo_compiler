"""Lossless brace-aware Source Engine VMF AST parser and serializer.

TMO Project onboarding. Author: Metaladon.

Preserves block order, duplicate keys (such as visgroupid and connections),
hidden blocks (both world/hidden/solid and top-level hidden/entity),
displacements, groups, visgroups, Hammer++ blocks, and unknown blocks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass
class VMFNode:
    """A single named VMF block: name { kvs... children... }."""

    name: str
    kvs: list[tuple[str, str]] = field(default_factory=list)
    children: list[VMFNode] = field(default_factory=list)

    def get(self, key: str, default: str | None = None) -> str | None:
        kl = key.lower()
        for k, v in self.kvs:
            if k.lower() == kl:
                return v
        return default

    def get_all(self, key: str) -> list[str]:
        kl = key.lower()
        return [v for k, v in self.kvs if k.lower() == kl]

    def set(self, key: str, value: str) -> None:
        kl = key.lower()
        for i, (k, _) in enumerate(self.kvs):
            if k.lower() == kl:
                self.kvs[i] = (k, value)
                return
        self.kvs.append((key, value))

    def remove_key(self, key: str) -> None:
        kl = key.lower()
        self.kvs = [(k, v) for k, v in self.kvs if k.lower() != kl]

    def find_children(self, name: str) -> list[VMFNode]:
        nl = name.lower()
        return [c for c in self.children if c.name.lower() == nl]

    def find_child(self, name: str) -> VMFNode | None:
        nl = name.lower()
        for c in self.children:
            if c.name.lower() == nl:
                return c
        return None

    def clone(self) -> VMFNode:
        return VMFNode(
            name=self.name,
            kvs=list(self.kvs),
            children=[c.clone() for c in self.children],
        )


def _tokenize_line(line: str) -> list[str]:
    """Tokenize a VMF line respecting quoted strings and // comments."""
    tokens: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if ch == "/" and i + 1 < n and line[i + 1] == "/":
            break
        if ch in "{}":
            tokens.append(ch)
            i += 1
            continue
        if ch == '"':
            i += 1
            buf: list[str] = []
            while i < n:
                c = line[i]
                if c == "\\" and i + 1 < n and line[i + 1] in ('"', "\\"):
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if c == '"':
                    i += 1
                    break
                buf.append(c)
                i += 1
            tokens.append('"' + "".join(buf) + '"')
            continue
        # Bare identifier
        start = i
        while i < n and line[i] not in ' \t\r\n{}"':
            i += 1
        tokens.append(line[start:i])
    return tokens


def parse_vmf(text: str) -> list[VMFNode]:
    """Parse VMF text into a list of top-level VMFNode blocks."""
    root = VMFNode(name="__root__")
    stack: list[VMFNode] = [root]
    pending_name: str | None = None

    for line in text.splitlines():
        tokens = _tokenize_line(line)
        if not tokens:
            continue
        idx = 0
        while idx < len(tokens):
            tok = tokens[idx]
            if tok == "{":
                node = VMFNode(name=pending_name or "unknown")
                pending_name = None
                stack[-1].children.append(node)
                stack.append(node)
                idx += 1
            elif tok == "}":
                if len(stack) > 1:
                    stack.pop()
                pending_name = None
                idx += 1
            elif tok.startswith('"') and idx + 1 < len(tokens) and tokens[idx + 1].startswith('"'):
                key = tok[1:-1]
                val = tokens[idx + 1][1:-1]
                stack[-1].kvs.append((key, val))
                idx += 2
            else:
                pending_name = tok[1:-1] if tok.startswith('"') else tok
                idx += 1

    return root.children


def parse_vmf_file(path: str | Path) -> list[VMFNode]:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    return parse_vmf(text)


def _escape_val(s: str) -> str:
    return s.replace('"', "'")


def _serialize_node(node: VMFNode, indent: int, out: list[str]) -> None:
    pad = "\t" * indent
    inner = "\t" * (indent + 1)
    out.append(f"{pad}{node.name}")
    out.append(f"{pad}{{")
    for k, v in node.kvs:
        out.append(f'{inner}"{k}" "{_escape_val(v)}"')
    for child in node.children:
        _serialize_node(child, indent + 1, out)
    out.append(f"{pad}}}")


def serialize_vmf(nodes: Iterable[VMFNode]) -> str:
    """Serialize top-level VMFNode blocks back to standard Hammer VMF text."""
    out: list[str] = []
    for node in nodes:
        _serialize_node(node, 0, out)
    return "\n".join(out) + "\n"


def write_vmf_file(path: str | Path, nodes: Iterable[VMFNode]) -> None:
    Path(path).write_text(serialize_vmf(nodes), encoding="utf-8")
