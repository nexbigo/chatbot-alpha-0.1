from typing import Dict, Any
from tree_sitter_languages import get_parser


# ============================================================
# 1. Helper: Find first syntax ERROR node
# ============================================================
def find_error_node(node):
    """
    Recursively find the first Tree-sitter ERROR node.
    This gives precise syntax error location.
    """
    if node.type == "ERROR":
        return node

    for child in node.children:
        err = find_error_node(child)
        if err:
            return err

    return None


# ============================================================
# 2. Main Validator: Offline C++ Syntax Validation
# ============================================================
def validate_cpp(code: str) -> Dict[str, Any]:
    """
    Offline C++ validator using Tree-sitter (best possible offline solution).

    Works like:
      - tsc --noEmit
      - javac compile check
      - python -m py_compile

    Detects:
      ✅ syntax errors
      ✅ broken braces
      ✅ invalid tokens

    Cannot detect:
      ❌ missing headers
      ❌ type errors
      ❌ semantic compile errors

    Returns:
        {
          "valid": bool,
          "error": str or None
        }
    """
    from validators.comment_check import remove_comments

    # Prevent huge AI payloads
    if len(code) > 300_000:
        return {"valid": False, "error": "C++ code too large (max 300KB)", "code": code, "language": "cpp"}

    try:
        # Load offline parser
        parser = get_parser("cpp")

        # Parse source code
        tree = parser.parse(bytes(code, "utf-8"))
        root = tree.root_node

        # If syntax error exists
        if root.has_error:
            err_node = find_error_node(root)

            if err_node:
                line, col = err_node.start_point

                return {
                    "valid": False,
                    "error": f"Syntax error near line {line+1}, column {col+1}",
                    "code": code, 
                    "language": "cpp"
                }

            return {
                "valid": False,
                "error": "Unknown syntax error detected",
                "code": code, 
                "language": "cpp"
            }

        # Success
        cleaned_code = remove_comments(code, "python")
        return {"valid": True, "error": None, "code": cleaned_code, "language": "cpp"}

    except Exception as e:
        return {"valid": False, "error": str(e), "code": code, "language": "c"}
