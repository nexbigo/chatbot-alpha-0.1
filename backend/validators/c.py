"""
Offline C validator using Tree-sitter

This validates:
  - Syntax structure
  - Parse errors

Works without gcc/clang.

Returns:
    {"valid": bool, "error": str or None}
"""

from typing import Dict, Any


def validate_c(code: str) -> Dict[str, Any]:
    """
    Validate C code using Tree-sitter parser only.
    """
    from validators.comment_check import remove_comments

    if len(code) > 200_000:
        return {"valid": False, "error": "C code too large (max 200KB)", "code": code, "language": "c"}

    try:
        from tree_sitter_languages import get_parser
    except Exception:
        return {
            "valid": False,
            "error": "tree_sitter_languages not installed",
            "code": code, 
            "language": "c"
        }

    try:
        parser = get_parser("c")
    except Exception as e:
        return {
            "valid": False,
            "error": f"C parser not available: {repr(e)}",
            "code": code, 
            "language": "c"
        }

    # Parse code
    tree = parser.parse(code.encode("utf-8"))
    root = tree.root_node

    # Tree-sitter reports syntax errors as ERROR nodes
    error_nodes = []

    def walk(node):
        if node.type == "ERROR":
            error_nodes.append(node)
        for child in node.children:
            walk(child)

    walk(root)

    if error_nodes:
        first = error_nodes[0]
        return {
            "valid": False,
            "error": f"Syntax error near line {first.start_point[0] + 1}",
            "code": code, 
            "language": "c"
        }
    cleaned_code = remove_comments(code, "c")
    return {"valid": True, "error": None, "code": cleaned_code, "language": "c"}
