"""
Python code validator
Performs syntax checking and advanced analysis on generated Python code without executing it
"""
import subprocess
import tempfile
import os
import ast
from typing import Dict, Any, Set

def validate_python(code: str) -> Dict[str, Any]:
    from validators.comment_check import remove_comments
    try:
        with tempfile.NamedTemporaryFile(
            suffix=".py",
            delete=False,
            mode="w",
            encoding="utf-8"
        ) as f:
            f.write(code)
            filename = f.name

        try:
            result = subprocess.run(
                ["python", "-m", "py_compile", filename],
                capture_output=True,
                timeout=2,
                text=True
            )
            if result.returncode == 0:
                # Remove comments if valid
                cleaned_code = remove_comments(code, "python")
                return {
                    "valid": True,
                    "error": None,
                    "error_type": None,
                    "code": cleaned_code,
                    "language": "python"
                }

            error_message = result.stderr
            error_type = "SyntaxError"

            if "IndentationError" in error_message:
                error_type = "IndentationError"

            return {
                "valid": False,
                "error": error_message,
                "error_type": error_type,
                "code": code,
                "language": "python"
            }

        finally:
            if os.path.exists(filename):
                os.remove(filename)

    except subprocess.TimeoutExpired:
        return {
            "valid": False,
            "error": "Validation timeout (>2s)",
            "error_type": "TimeoutError",
            "code": code,
            "language": "python"
        }

    except Exception as e:
        return {
            "valid": False,
            "error": str(e),
            "error_type": type(e).__name__,
            "code": code,
            "language": "python"
        }