"""
Python code validator
Performs syntax checking and advanced analysis on generated Python code without executing it
"""
import subprocess
import tempfile
import os
import ast
from typing import Dict, Any, Set


def build_python_source(code_lines):
    if not isinstance(code_lines, list):
        raise TypeError("code_lines must be a list of strings")

    return "\n".join(code_lines) + "\n"

def validate_python(code: str) -> Dict[str, Any]:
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
                return {
                    "valid": True,
                    "error": None,
                    "error_type": None
                }

            error_message = result.stderr
            error_type = "SyntaxError"

            if "IndentationError" in error_message:
                error_type = "IndentationError"

            return {
                "valid": False,
                "error": error_message,
                "error_type": error_type
            }

        finally:
            if os.path.exists(filename):
                os.remove(filename)

    except subprocess.TimeoutExpired:
        return {
            "valid": False,
            "error": "Validation timeout (>2s)",
            "error_type": "TimeoutError"
        }

    except Exception as e:
        return {
            "valid": False,
            "error": str(e),
            "error_type": type(e).__name__
        }

ai_result = {
    "language": "Python",
    "code": [
        "def pretty_print_json(json_string):",
        "    indent_level = 0",
        "    result = []",
        "    buffer = ''",
        "    for char in json_string:",
        "        if char == '{' or char == '[':",
        "            result.append(buffer.strip())",
        "            buffer = char + '\n' + '    ' * (indent_level + 1)",
        "            indent_level += 1",
        "        elif char == '}' or char == ']':",
        "            buffer += char",
        "            result.append(buffer.strip())",
        "            buffer = ''",
        "            indent_level -= 1",
        "        else:",
        "            buffer += char",
        "    return '\\n'.join(result)",
        "",
        "minified_json = '{\"name\":\"John\", \"age\":30, \"city\":\"New York\"}'",
        "formatted_json = pretty_print_json(minified_json)",
        "print(formatted_json)"
    ]
}

source = build_python_source(ai_result["code"])
print(validate_python(source))
