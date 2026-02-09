import json
import re

# ============================================================
# 0. Normalize single-escaped newliness
# ============================================================

def normalize_single_escaped_newlines(text: str) -> str:
    """
    Convert single-escaped control sequences like \n into \\n
    ONLY inside JSON string literals.
    """
    result = []
    in_string = False
    escaped = False
    i = 0

    while i < len(text):
        ch = text[i]

        if escaped:
            if in_string and ch in ("n", "t", "r"):
                # Corrected: only add one extra backslash
                result.append("\\" + ch)
            else:
                result.append(ch)
            escaped = False
            i += 1
            continue

        if ch == "\\":
            result.append(ch)
            escaped = True
            i += 1
            continue

        if ch == '"':
            in_string = not in_string
            result.append(ch)
            i += 1
            continue

        result.append(ch)
        i += 1

    return "".join(result)



# ============================================================
# 1. Remove comments safely (JSONC style)
# ============================================================
def strip_comments(text: str) -> str:
    result = []
    in_string = False
    escaped = False
    i = 0

    while i < len(text):
        ch = text[i]

        if escaped:
            result.append(ch)
            escaped = False
            i += 1
            continue

        # Only treat backslash as escape INSIDE a string
        if ch == "\\" and in_string:
            result.append(ch)
            escaped = True
            i += 1
            continue

        if ch == '"':
            in_string = not in_string
            result.append(ch)
            i += 1
            continue

        if not in_string:

            if ch == "#":
                while i < len(text) and text[i] != "\n":
                    i += 1
                continue

            if ch == "/" and i + 1 < len(text) and text[i + 1] == "/":
                while i < len(text) and text[i] != "\n":
                    i += 1
                continue

            if ch == "/" and i + 1 < len(text) and text[i + 1] == "*":
                i += 2
                while i + 1 < len(text) and not (
                    text[i] == "*" and text[i + 1] == "/"
                ):
                    i += 1
                i += 2
                continue

        result.append(ch)
        i += 1

    return "".join(result)


# ============================================================
# 2. Repair malformed "code" array (simple)
# ============================================================
def repair_code_array(json_text: str) -> str:
    lines = json_text.splitlines()
    fixed_lines = []

    inside_code_array = False

    for line in lines:
        stripped = line.strip()

        if '"code"' in stripped and "[" in stripped:
            inside_code_array = True
            fixed_lines.append(line)
            continue

        if inside_code_array and "]" in stripped:
            inside_code_array = False
            fixed_lines.append(line)
            continue

        if inside_code_array:
            if stripped == "":
                continue

            # If line already looks like a valid JSON string element, keep it
            if re.match(r'^\s*".*"\s*,?\s*$', line):
                # Ensure it ends with comma (we will remove trailing comma later)
                if not line.rstrip().endswith(","):
                    fixed_lines.append(line.rstrip() + ",")
                else:
                    fixed_lines.append(line)
                continue

            # Otherwise ignore unknown broken stuff
            continue

        fixed_lines.append(line)

    repaired = "\n".join(fixed_lines)

    # Remove trailing comma before closing ]
    repaired = re.sub(r",\s*\n(\s*\])", r"\n\1", repaired)

    return repaired


# ============================================================
# 3. Fallback extractor if JSON is still broken
# ============================================================
def extract_code_array(text: str):
    key = '"code"'
    start = text.find(key)

    if start == -1:
        return []

    array_start = text.find("[", start)
    if array_start == -1:
        return []

    i = array_start + 1
    length = len(text)

    in_string = False
    escaped = False
    bracket_depth = 1

    current = []
    items = []

    while i < length:
        ch = text[i]

        if escaped:
            current.append(ch)
            escaped = False
            i += 1
            continue

        if ch == "\\" and in_string:
            current.append(ch)
            escaped = True
            i += 1
            continue

        if ch == '"':
            in_string = not in_string

            if not in_string:
                items.append("".join(current))
                current = []

            i += 1
            continue

        if not in_string:
            if ch == "[":
                bracket_depth += 1
            elif ch == "]":
                bracket_depth -= 1
                if bracket_depth == 0:
                    break

        if in_string:
            current.append(ch)

        i += 1

    return items


def extract_language(text: str):
    match = re.search(r'"language"\s*:\s*"(.*?)"', text)
    return match.group(1) if match else "Unknown"


# ============================================================
# 4. IMPORTANT FIX: Unescape JSON strings safely
# ============================================================
def unescape_json_string(s: str) -> str:
    """
    Decode JSON escapes, but re-escape control characters
    so Python source code remains valid.
    """
    try:
        decoded = json.loads(f'"{s}"')
    except Exception:
        return s

    # Re-escape characters that would break source code lines
    decoded = (
        decoded
        .replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
        .replace("\r", "\\r")
    )

    return decoded


# ============================================================
# 5. Full Safe Parser (Combined)
# ============================================================
def safe_llm_json_parse(text: str):
    # step0 = normalize_single_escaped_newlines(text)
    # step1 = strip_comments(text)
    # step2 = repair_code_array(step1)

    step0 = normalize_single_escaped_newlines(text)
    step1 = strip_comments(step0)
    step2 = repair_code_array(step1)

    # Try normal JSON parse first
    try:
        data = json.loads(step2)

        # If code is list, make sure it is unescaped correctly
        if isinstance(data, dict) and "code" in data and isinstance(data["code"], list):
            data["code"] = [unescape_json_string(x) if isinstance(x, str) else x for x in data["code"]]

        return {
            "ok": True,
            "repaired": True,
            "data": data,
            "cleaned": step2,
        }

    # Fallback recovery
    except json.JSONDecodeError:
        language = extract_language(step1)
        raw_code_lines = extract_code_array(step1)

        # FIX: Convert \"INVALID\" -> "INVALID"
        code_lines = [unescape_json_string(x) for x in raw_code_lines]

        return {
            "ok": True,
            "repaired": False,
            "recovered": True,
            "data": {
                "language": language,
                "code": code_lines,
            },
            "cleaned": step2,
        }
