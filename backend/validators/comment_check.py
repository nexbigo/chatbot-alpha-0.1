"""
Comment removal utility using Tree-sitter.

Provides `remove_comments(code: str, language: str) -> str` which parses
the source code with tree-sitter and removes comment nodes exactly.

This module is defensive: if `tree_sitter_languages` is not available or
parsing fails, the original code is returned unchanged.
"""
from typing import Tuple, List

def _safe_get_parser(language: str):
    try:
        from tree_sitter_languages import get_parser
    except Exception as e:
        print("import tree_sitter_languages failed:", repr(e))
        return None

    try:
        return get_parser(language)
    except Exception as e:
        print(f"get_parser({language}) failed:", repr(e))
        return None


def remove_comments(code: str, language: str) -> str:
    """Return `code` with all comment nodes removed.

    - `language` should be a short language name supported by
      `tree_sitter_languages` (e.g. "python", "javascript", "typescript").
    - If parsing is unavailable or fails, the original `code` is returned.
    """
    print("Removing comments...")
    if not code:
        print("No code provided to remove comments.")
        return code

    parser = _safe_get_parser(language or "")
    if not parser:
        print("No parser available for language:", language)
        print("Ensure 'tree_sitter_languages' is installed and that a parser for this language is available.")
        return code

    try:
        tree = parser.parse(code.encode("utf-8"))
    except Exception as e:
        print(f"Parsing failed, returning original code. parse error: {repr(e)}")
        return code

    root = tree.root_node
    comment_ranges: List[Tuple[int, int]] = []

    def walk(node):
        # Tree-sitter typically exposes comment nodes under names like
        # "comment", "line_comment", "block_comment" depending on the
        # language grammar. Accept common variants.
        if node.type in ("comment", "line_comment", "block_comment"):
            comment_ranges.append((node.start_byte, node.end_byte))
        for child in node.children:
            walk(child)

    walk(root)

    if not comment_ranges:
        return code

    # Remove ranges from end->start to keep byte offsets stable
    result = bytearray(code.encode("utf-8"))
    for start, end in sorted(comment_ranges, reverse=True):
        # Guard indices
        start = max(0, min(len(result), start))
        end = max(0, min(len(result), end))
        if end > start:
            del result[start:end]

    try:
        return result.decode("utf-8")
    except Exception:
        return code
