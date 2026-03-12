import subprocess
import tempfile
import os
import shutil
import re
from typing import Dict, Any


def validate_java(code: str) -> Dict[str, Any]:
    """
    Offline Java validator using javac.

    Detects:
      - Syntax errors
      - Type errors
      - Missing symbols
      - Public class filename mismatch

    Returns:
      {
        "valid": bool,
        "error": str or None
      }
    """
    from validators.comment_check import remove_comments
    # ---------------------------------------------
    # 1. Prevent huge AI-generated payloads
    # ---------------------------------------------
    if len(code) > 300_000:
        return {
            "valid": False,
            "error": "Java code too large (max 300KB)",
            "code" : code,
            "language": "java"
        }

    # ---------------------------------------------
    # 2. Ensure javac exists (offline compiler)
    # ---------------------------------------------
    javac_path = shutil.which("javac")

    if not javac_path:
        return {
            "valid": False,
            "error": (
                "javac not found.\n"
                "You must install a JDK (not JRE)."
            ),
            "code" : code,
            "language": "java"
        }

    try:
        # ---------------------------------------------
        # 3. Create a temporary directory for compilation
        # ---------------------------------------------
        with tempfile.TemporaryDirectory() as tmpdir:

            # ---------------------------------------------
            # 4. Detect public class name automatically
            # ---------------------------------------------
            match = re.search(
                r"public\s+class\s+([A-Za-z0-9_]+)",
                code
            )

            classname = match.group(1) if match else "Main"

            # ---------------------------------------------
            # 5. Create correct filename: ClassName.java
            # ---------------------------------------------
            java_file = os.path.join(tmpdir, f"{classname}.java")

            # Write AI code into file
            with open(java_file, "w", encoding="utf-8") as f:
                f.write(code)

            # ---------------------------------------------
            # 6. Compile using javac (offline validation)
            # ---------------------------------------------
            result = subprocess.run(
                [javac_path, java_file],
                capture_output=True,
                timeout=5,
                text=True,
                encoding="utf-8",
                errors="replace"
            )

            # ---------------------------------------------
            # 7. If compilation succeeded → VALID
            # ---------------------------------------------
            if result.returncode == 0:
                # Remove comments if valid
                cleaned_code = remove_comments(code, "java")
                return {
                    "valid": True,
                    "error": None,
                    "code" : cleaned_code,
                    "language": "java"
                }

            # ---------------------------------------------
            # 8. If compilation failed → return compiler error
            # ---------------------------------------------
            error_output = (result.stderr or "").strip()

            # Return first useful line
            first_line = error_output.split("\n")[0]

            return {
                "valid": False,
                "error": first_line or error_output,
                "code" : code,
                "language": "java"
            }

    # ---------------------------------------------
    # 9. Timeout protection
    # ---------------------------------------------
    except subprocess.TimeoutExpired:
        return {
            "valid": False,
            "error": "Validation timeout (>5s)",
            "code" : code,
            "language": "java"
        }

    # ---------------------------------------------
    # 10. Any unexpected failure
    # ---------------------------------------------
    except Exception as e:
        return {
            "valid": False,
            "error": str(e),
            "code" : code,
            "language": "java"
        }
