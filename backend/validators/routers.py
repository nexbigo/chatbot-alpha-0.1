"""
Validator router for multiple languages.
Receives a dict: {"language": "python", "code": "..."}
Routes to the appropriate language validator and returns a unified result.
"""
from typing import Dict, Any

from .python import validate_python
from .javascript import  validate_javascript_advanced
from .typescript import validate_typescript
from .java import validate_java
from .cpp import validate_cpp
from .c import validate_c
from .csharp import validate_csharp

def validate_code(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Route code validation based on language.

    Args:
        payload: {"language": str, "code": str}

    Returns:
        A dictionary with fields:
        - language: str
        - validator: str or None
        - result: dict (validator-specific result)
    """
    print("-------------------------Validating code---------------------------")

    language = payload.get("language", "").lower() if payload else ""
    codelines = payload.get("code", "") if payload else ""

    print("-------------------------Code Validation---------------------------")
    print(f"Language: {language}")
    print(f"Code: {codelines}")

    # Default empty response
    if not language or not codelines:
        return {
            "language": language,
            "code": codelines,
            "valid": False,
            "error": "Missing language or code in payload"
        }

    # code: list -> string (accept string or list)
    if isinstance(codelines, (list, tuple)):
        # code = codelines
        code = '\n'.join(codelines)
    else:
        code = str(codelines or "")

    if language in ("python", "py", "python3"):
        # Use the advanced Python validator (AST-based)
        res = validate_python(code)

        # Build simplified error string
        if res.get("valid"):
            error_msg = None
        else:
            # Prefer syntax errors
            syntax = res.get("syntax_errors") or []
            undefined = res.get("undefined_names") or []
            if syntax:
                # Use first syntax error message
                first = syntax[0]
                msg = first.get("message") if isinstance(first, dict) else str(first)
                error_msg = f"SyntaxError: {msg}"
            elif undefined:
                # Combine undefined names into a single NameError message
                names = sorted({u.get("name") for u in undefined if u.get("name")})
                if len(names) == 1:
                    error_msg = f"NameError: name '{names[0]}' is not defined"
                else:
                    error_msg = "NameError: names not defined: " + ", ".join(f"'{n}'" for n in names)
            else:
                error_msg = res.get("error_summary") or "Validation failed"

        print("error message",error_msg)
        return {
            "language": "python",
            "code": res.get("code"),
            "valid": bool(res.get("valid")),
            "error": error_msg
        }

    if language in ("javascript", "js", "node"):
        # Use advanced validator (TypeScript compiler) for better error detection
        res = validate_javascript_advanced(code)
        return {
            "language": "javascript",
            "code": res.get("code"),
            "valid": bool(res.get("valid")),
            "error": res.get("error")
        }

    if language in ("typescript", "ts"):
        res = validate_typescript(code)
        return {
            "language": "typescript",
            "code": res.get("code"),
            "valid": bool(res.get("valid")),
            "error": res.get("error")
        }

    if language in ("java",):
        res = validate_java(code)
        return {
            "language": "java",
            "code": res.get("code"),
            "valid": bool(res.get("valid")),
            "error": res.get("error")
        }

    if language in ("c++","cpp"):
        res = validate_cpp(code)
        return {
            "language": "cpp",
            "code": res.get("code"),
            "valid": bool(res.get("valid")),
            "error": res.get("error")
        }
    
    if language in ("c"):
        res = validate_c(code)
        return {
            "language": "c",
            "code": res.get("code"),
            "valid": bool(res.get("valid")),
            "error": res.get("error")
        }
    
    if language in ("c#", "csharp", "cs"):
        res = validate_csharp(code)
        return {
            "language": "c#",
            "code": res.get("code"),
            "valid": bool(res.get("valid")),
            "error": res.get("error")
        }

    if language in (".net"):
        res = validate_csharp(code)
        return {
            "language": ".net",
            "code": res.get("code"),
            "valid": bool(res.get("valid")),
            "error": res.get("error")
        }

    # Future language validators can be added here, e.g. JavaScript, Java, Go, etc.

    return {
        "language": language,
        "code": code,
        "valid": False,
        "error": f"No validator implemented for language '{language}'"
    }
