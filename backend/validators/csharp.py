"""
C# code validator
Uses Tree-sitter to perform offline syntax validation for C# code.
Similar architecture to other validators in the project.
"""

from typing import Dict, Any
from tree_sitter_language_pack import get_parser
from validators.comment_check import remove_comments


def validate_csharp(code: str) -> Dict[str, Any]:
    """
    Validate C# code using Tree-sitter.

    Returns:
        {
            "valid": bool,
            "error": str or None,
            "code": str,
            "language": "csharp"
        }
    """

    # Normalize list input (same pattern used elsewhere)
    if isinstance(code, list):
        code = "\n".join(code)

    if not isinstance(code, str):
        return {
            "valid": False,
            "error": "Invalid code format",
            "code": code,
            "language": "csharp"
        }

    # Prevent huge AI payloads
    if len(code) > 300_000:
        return {
            "valid": False,
            "error": "C# file too large (max 300KB)",
            "code": code,
            "language": "csharp"
        }

    try:
        # Load C# parser
        try:
            parser = get_parser("csharp")
        except Exception:
            return {
                "valid": False,
                "error": "C# grammar not available in tree_sitter_language_pack.",
                "code": code,
                "language": "csharp"
            }

        tree = parser.parse(code.encode("utf-8"))
        root = tree.root_node

        # Detect syntax errors
        if root.has_error:
            error_node = _find_first_error(root)

            if error_node:
                preview = _preview_error(code, error_node)

                return {
                    "valid": False,
                    "error": f"Syntax error near: '{preview}'",
                    "code": code,
                    "language": "csharp"
                }

            return {
                "valid": False,
                "error": "C# syntax error detected.",
                "code": code,
                "language": "csharp"
            }

        # Remove comments if valid
        cleaned_code = remove_comments(code, "csharp")

        return {
            "valid": True,
            "error": None,
            "code": cleaned_code,
            "language": "csharp"
        }

    except Exception as e:
        return {
            "valid": False,
            "error": str(e),
            "code": code,
            "language": "csharp"
        }


# -------------------------------------------------------
# Helper functions
# -------------------------------------------------------

def _find_first_error(node):
    """
    Recursively find first Tree-sitter error node.
    """
    if node.type == "ERROR":
        return node

    for child in node.children:
        err = _find_first_error(child)
        if err:
            return err

    return None


def _preview_error(code: str, node, context: int = 40) -> str:
    """
    Extract code snippet around syntax error.
    """
    start = max(0, node.start_byte - context)
    end = min(len(code.encode("utf-8")), node.end_byte + context)

    snippet = code.encode("utf-8")[start:end].decode("utf-8", errors="replace")
    return snippet.strip()