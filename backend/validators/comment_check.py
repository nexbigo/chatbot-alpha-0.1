"""
Comment removal utility using Tree-sitter.

Provides `remove_comments(code: str, language: str) -> str` which parses
the source code with tree-sitter and removes comment nodes exactly.

This module is defensive: if `tree_sitter_language_pack` is not available or
parsing fails, the original code is returned unchanged.
"""

from typing import Tuple, List


def _safe_get_parser(language: str):
    try:
        from tree_sitter_language_pack import get_parser
    except Exception:
        return None

    try:
        return get_parser(language)
    except Exception:
        return None


def _merge_ranges(ranges: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
    """Merge overlapping or adjacent byte ranges."""
    if not ranges:
        return []

    ranges.sort()
    merged = [ranges[0]]

    for start, end in ranges[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))

    return merged


def remove_comments(code: str, language: str) -> str:
    print("-------------- removing comments ---------------")
    if not code:
        return code

    parser = _safe_get_parser(language or "")
    if not parser:
        return code

    try:
        code_bytes = code.encode("utf-8")
        tree = parser.parse(code_bytes)
    except Exception:
        return code

    root = tree.root_node
    comment_ranges: List[Tuple[int, int]] = []

    def is_full_line_comment(start: int, end: int) -> Tuple[int, int]:
        """
        If the comment is the only non-whitespace content on its line,
        expand deletion range to remove the entire line including newline.
        Otherwise return original start/end (inline comment case).
        All operations are byte-safe.
        """
        # Find byte-based line boundaries
        line_start = code_bytes.rfind(b"\n", 0, start) + 1
        line_end = code_bytes.find(b"\n", end)
        if line_end == -1:
            line_end = len(code_bytes)

        line_bytes = code_bytes[line_start:line_end]

        # Remove exact comment slice by position
        before = line_bytes[: start - line_start]
        after = line_bytes[end - line_start :]
        stripped = before + after

        # If remaining content is only whitespace → full-line comment
        if stripped.strip() == b"":
            if line_end < len(code_bytes):
                return line_start, line_end + 1
            return line_start, line_end

        return start, end

    def walk(node):
        # Detect comment nodes more robustly
        node_type = node.type.lower()

        if (
            node.is_named
            and (
                "comment" in node_type
                or "shebang" in node_type
                or node_type == "hash_bang_line"
            )
        ):
            start, end = node.start_byte, node.end_byte
            start, end = is_full_line_comment(start, end)
            comment_ranges.append((start, end))

        for child in node.children:
            walk(child)

    walk(root)

    if not comment_ranges:
        return code

    # Merge overlapping ranges
    comment_ranges = _merge_ranges(comment_ranges)

    # Remove from end → start to preserve offsets
    result = bytearray(code_bytes)
    for start, end in sorted(comment_ranges, reverse=True):
        start = max(0, min(len(result), start))
        end = max(0, min(len(result), end))
        if end > start:
            del result[start:end]

    try:
        return result.decode("utf-8")
    except Exception:
        return code
