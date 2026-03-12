"""
TypeScript code validator
Uses the TypeScript compiler (tsc) to check `.ts` files without emitting output.
"""
import subprocess
import tempfile
import os
import re
from typing import Dict, Any


def validate_typescript(code: str) -> Dict[str, Any]:
    """
    Validate TypeScript code using `tsc --noEmit`.

    Args:
        code: TypeScript code as string

    Returns:
        {"valid": bool, "error": str or None}
    """
    from validators.comment_check import remove_comments
    try:
        with tempfile.NamedTemporaryFile(suffix=".ts", delete=False, mode='w') as f:
            f.write(code)
            filename = f.name

        try:
            result = subprocess.run(
                ["tsc", "--noEmit", filename],
                capture_output=True,
                timeout=5,
                text=True
            )

            if result.returncode == 0:
                cleaned_code = remove_comments(code, "typescript")
                return {"valid": True, "error": None, "code": cleaned_code, "language": "typescript"}
            else:
                error_output = result.stdout + result.stderr
                # Try to find first error line containing 'error'
                error_lines = [line.strip() for line in error_output.split('\n') if line.strip() and 'error' in line.lower()]
                if error_lines:
                    first_error = error_lines[0]
                    # If colon-separated, take the message part
                    if ":" in first_error:
                        parts = first_error.split(":", 3)
                        if len(parts) >= 4:
                            error_msg = parts[3].strip()
                        else:
                            error_msg = first_error
                    else:
                        error_msg = first_error
                    return {"valid": False, "error": error_msg, "code": code, "language": "typescript"}
                return {"valid": False, "error": error_output, "code": code, "language": "typescript"}

        finally:
            if os.path.exists(filename):
                os.remove(filename)

    except FileNotFoundError:
        # tsc not found; try a best-effort fallback by stripping TypeScript
        # type annotations and running `node --check` on the resulting JS.
        try:
            # naive stripping of type annotations (heuristic)
            def _strip_ts_annotations(src: str) -> str:
                # remove inline type annotations like `: string` or `: Foo[]`
                no_types = re.sub(r":\s*[A-Za-z0-9_\[\]\{\}\|<>,\.\s]+", "", src)
                # remove `as Type` assertions
                no_types = re.sub(r"\s+as\s+[A-Za-z0-9_\[\]\|<>\.\s,]+", "", no_types)
                # remove simple interface/type declarations (entire line)
                no_types = re.sub(r"^\s*(interface|type)\b.*$", "", no_types, flags=re.MULTILINE)
                return no_types

            stripped = _strip_ts_annotations(code)

            # write stripped JS to a temp .js file and run node --check
            with tempfile.NamedTemporaryFile(suffix=".js", delete=False, mode='w') as fjs:
                fjs.write(stripped)
                jsfile = fjs.name

            try:
                node_result = subprocess.run(
                    ["node", "--check", jsfile],
                    capture_output=True,
                    timeout=3,
                    text=True
                )
                if node_result.returncode == 0:
                    return {"valid": True, "error": None, "code": code, "language": "typescript"}
                else:
                    return {"valid": False, "error": node_result.stderr, "code": code, "language": "typescript"}
            finally:
                if os.path.exists(jsfile):
                    os.remove(jsfile)
        except FileNotFoundError:
            return {"valid": False, "error": "TypeScript compiler not found (tsc) and Node.js not found (node)", "code": code, "language": "typescript"}
        except subprocess.TimeoutExpired:
            return {"valid": False, "error": "Fallback validation timeout (>3s)", "code": code, "language": "typescript"}
    except subprocess.TimeoutExpired:
        return {"valid": False, "error": "Validation timeout (>5s)", "code": code, "language": "typescript"}
    except Exception as e:
        return {"valid": False, "error": str(e), "code": code, "language": "typescript"}