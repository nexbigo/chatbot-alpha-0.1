import json
import re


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
# 2. Repair malformed "code" array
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

            if '"' in stripped:
                match = re.search(r'"(.*?)"', stripped)

                if match:
                    content = match.group(1)
                    content = content.replace('"', r"\"")

                    fixed_lines.append(f'    "{content}",')
                    continue

            continue

        fixed_lines.append(line)

    repaired = "\n".join(fixed_lines)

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
# 4. Full Safe Parser (Combined)
# ============================================================
def safe_llm_json_parse(text: str):
    step1 = strip_comments(text)
    step2 = repair_code_array(step1)

    try:
        return {
            "ok": True,
            "repaired": True,
            "data": json.loads(step2),
            "cleaned": step2,
        }

    except json.JSONDecodeError:
        language = extract_language(step1)
        code_lines = extract_code_array(step1)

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


# ============================================================
# 5. TEST (FIXED INDENTATION)
# ============================================================

# if __name__ == "__main__":

#     test_input = r'''
#     {
#         "language": "python",
#         "code": [
#             "def evaluate_expression(expression):",
#             "    import re",
#             "    tokens = re.findall(r'\\d+|[()+-*/]', expression)",
#             "    stack = []",
#             "    operators = {'+': lambda x, y: x + y, '-': lambda x, y: x - y, '*': lambda x, y: x * y, '/': lambda x, y: x / y}",
#             "    current_number = ''",
#             "    for token in tokens:",
#             "        if token.isdigit():",
#             "            current_number += token",
#             "        else:",
#             "            if current_number:",
#             "                stack.append(int(current_number))",
#             "                current_number = ''",
#             "            if token == '(':",
#             "                stack.append(token)",
#             "            elif token == ')':",
#             "                top_token = stack.pop()",
#             "                while top_token != '(':",
#             "                    b = stack.pop()"
#             "                    a = stack.pop()"
#             "                    result = operators[top_token](a, b)"
#             "                    stack.append(result)",
#             "                    top_token = stack.pop()",
#             "            else:",
#             "                while (stack and stack[-1] != '(' and",
#             "                       (token == '*' or token == '/' or",
#             "                        stack[-1] in '+-')):",
#             "                    b = stack.pop()"
#             "                    a = stack.pop()"
#             "                    result = operators[stack.pop()](a, b)"
#             "                    stack.append(result)",
#             "                stack.append(token)",
#             "    if current_number:",
#             "        stack.append(int(current_number))",
#             "    while stack and stack[-1] != '(':",
#             "        b = stack.pop()"
#             "        a = stack.pop()"
#             "        result = operators[stack.pop()](a, b)"
#             "        stack.append(result)",
#             "    return stack.pop()",
#             "",
#             "expression = '3 + 5 * (2 - 1)'",
#             "result = evaluate_expression(expression)",
#             "print(result)"
#         ]
#     }
#     '''

#     result = safe_llm_json_parse(test_input)

#     print("\n====== CLEANED JSON ======\n")
#     print(result["cleaned"])

#     print("\n====== FINAL RESULT ======\n")
#     print(result["data"])
