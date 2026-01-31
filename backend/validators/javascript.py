"""
JavaScript code validator
Performs syntax checking and advanced analysis on generated JavaScript code without executing it
"""
import subprocess
import tempfile
import os
from typing import Dict, Any


# def validate_javascript(code: str) -> Dict[str, Any]:
#     """
#     Validate JavaScript syntax using `node --check`

#     Args:
#         code: JavaScript code as string

#     Returns:
#         Dictionary with validation results:
#         {
#             "valid": bool,
#             "error": str or None
#         }
#     """
#     try:
#         with tempfile.NamedTemporaryFile(suffix=".js", delete=False, mode='w') as f:
#             f.write(code)
#             filename = f.name

#         try:
#             result = subprocess.run(
#                 ["node", "--check", filename],
#                 capture_output=True,
#                 timeout=2,
#                 text=True
#             )

#             if result.returncode == 0:
#                 return {"valid": True, "error": None}
#             else:
#                 return {"valid": False, "error": result.stderr}
#         finally:
#             if os.path.exists(filename):
#                 os.remove(filename)

#     except subprocess.TimeoutExpired:
#         return {"valid": False, "error": "Validation timeout (>2s)"}
#     except FileNotFoundError:
#         return {"valid": False, "error": "Node.js not found (node)"}
#     except Exception as e:
#         return {"valid": False, "error": str(e)}


def validate_javascript_advanced(code: str) -> Dict[str, Any]:
    """
    Advanced JavaScript validation using TypeScript compiler (tsc).
    Detects:
    - Syntax errors
    - Undefined names/functions
    - Type errors
    - Other semantic issues

    Args:
        code: JavaScript code as string

    Returns:
        Dictionary with validation results:
        {
            "valid": bool,
            "error": str or None
        }
    """
    try:
        with tempfile.NamedTemporaryFile(suffix=".js", delete=False, mode='w') as f:
            f.write(code)
            filename = f.name

        try:
            # Try TypeScript compiler first (most powerful)
            result = subprocess.run(
                ["tsc", "--allowJs", "--noEmit", filename],
                capture_output=True,
                timeout=5,
                text=True
            )

            if result.returncode == 0:
                return {"valid": True, "error": None}
            else:
                # Extract error message from tsc output
                error_output = result.stdout + result.stderr
                # Tsc output format: filename(line,col): error TSxxxx: message
                # Extract the first meaningful error line
                error_lines = [line.strip() for line in error_output.split('\n') if line.strip() and 'error' in line.lower()]
                if error_lines:
                    # Clean up the error message
                    first_error = error_lines[0]
                    # Extract just the error message part (after the error code)
                    if ":" in first_error:
                        parts = first_error.split(":", 3)
                        if len(parts) >= 4:
                            error_msg = parts[3].strip()
                        else:
                            error_msg = first_error
                    else:
                        error_msg = first_error
                    return {"valid": False, "error": error_msg}
                else:
                    return {"valid": False, "error": error_output}

        except FileNotFoundError:
            # Fallback to Node.js syntax check if TypeScript not available
            result = subprocess.run(
                ["node", "--check", filename],
                capture_output=True,
                timeout=2,
                text=True
            )

            if result.returncode == 0:
                return {"valid": True, "error": None}
            else:
                return {"valid": False, "error": result.stderr}

        finally:
            if os.path.exists(filename):
                os.remove(filename)

    except subprocess.TimeoutExpired:
        return {"valid": False, "error": "Validation timeout (>5s)"}
    except Exception as e:
        return {"valid": False, "error": str(e)}
