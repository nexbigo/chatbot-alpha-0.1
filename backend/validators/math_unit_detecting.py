import re
from typing import List, Optional, Tuple, Union

# Comprehensive list of units (math, physics, chemistry) for unit detection after expressions.
KNOWN_UNITS = frozenset({
    'm', 'kg', 's', 'A', 'K', 'mol', 'cd', 'Hz', 'N', 'Pa', 'J', 'W', 'C', 'V', 'F', 'Ω', 'S', 'Wb', 'T', 'H', 'lm', 'lx', 'Bq', 'Gy', 'Sv', 'kat',
    'ohm', 'siemens', 'farad', 'tesla', 'henry', 'weber', 'pascal', 'newton', 'joule', 'watt', 'hertz',
    'km', 'cm', 'mm', 'μm', 'µm', 'nm', 'pm', 'fm', 'dam', 'hm', 'Mm', 'Gm',
    'in', 'ft', 'yd', 'mi', 'Å', 'angstrom', 'au', 'ly', 'pc', 'nmi', 'mile', 'foot', 'inch', 'yard',
    'g', 'mg', 'μg', 'µg', 'ng', 'pg', 'Mg', 'Gg', 't', 'lb', 'oz', 'ton', 'tonne', 'u', 'Da', 'amu', 'dalton',
    'min', 'h', 'hr', 'd', 'ms', 'μs', 'µs', 'ns', 'ps', 'fs', 'ks', 'Ms', 'Gs',
    'rad', 'deg', '°', 'grad', 'gon', 'arcmin', 'arcsec', '"', "'", 'sr', 'steradian',
    '°C', '°F', '°K', 'celsius', 'fahrenheit', 'kelvin',
    'L', 'l', 'mL', 'ml', 'μL', 'µL', 'cL', 'dL', 'kL', 'gal', 'qt', 'pt', 'fl', 'floz', 'cup', 'tbsp', 'tsp', 'liter', 'litre', 'gallon', 'quart', 'pint',
    'm²', 'm2', 'cm²', 'cm2', 'km²', 'km2', 'mm²', 'mm2', 'ha', 'acre', 'in²', 'in2', 'ft²', 'ft2',
    'm³', 'm3', 'cm³', 'cm3', 'dm³', 'dm3', 'mm³', 'mm3', 'in³', 'in3', 'ft³', 'ft3',
    'm/s', 'm/s²', 'm/s2', 'm/s^2', 'km/h', 'kmh', 'mph', 'mi/h', 'knot', 'kn', 'c', 'c0',
    'dyn', 'lbf', 'kip', 'pound-force', 'bar', 'atm', 'mmHg', 'torr', 'psi', 'mbar', 'hPa', 'kPa', 'MPa',
    'eV', 'erg', 'cal', 'kcal', 'Wh', 'kWh', 'MWh', 'Btu', 'electronvolt', 'kW', 'MW', 'GW', 'hp', 'horsepower',
    'kHz', 'MHz', 'GHz', 'THz', 'rpm', 'rps', 'M', 'mM', 'μM', 'µM', 'nM', 'pM', 'mol/L', 'mol/l', 'molal', 'ppm', 'ppb', 'ppt', 'g/mol', 'kg/mol', 'AMU',
    'Ci', 'rem', 'lux', 'lumen', 'candela', 'Pa·s', 'Pa.s', 'P', 'cP', 'St', 'cSt', 'poise', 'stokes',
    'mol/s', 'bit', 'byte', 'B', 'kB', 'MB', 'GB', 'TB',
    'kg/m³', 'kg/m3', 'g/cm³', 'g/cm3', 'g/mL', 'g/ml', 'N·m', 'N.m', 'V/m', 'A/m', 'm·s⁻¹', 'm*s^-1', 's⁻¹', 's-1', 's^-1', 'm⁻¹', 'm-1', 'kg·m/s²', 'kg*m/s2',
})

OP_CHAR_REGEX = re.compile(r'[+\-*/%()\[\]{}=<>!&|?]')
OP_CHAR_AT_END_REGEX = re.compile(r'[+\-*/%()\[\]{}=<>!&|?]$')
OPERATOR_TOKENS = frozenset({
    '+', '-', '*', '/', '%', '**',
    '(', ')', '[', ']', '{', '}',
    '=', '==', '===', '!=', '!==',
    '<', '>', '<=', '>=',
    '!', '&&', '||', '??'
})
MULTI_OP_REGEX = re.compile(r'^(===?|!==?|<=?|>=?|\*\*|&&|\|\||\?\?)$')
TEXT_BLOCK_REGEX = re.compile(r'^\\text\{')
LATEX_BINARY_OPERATOR_REGEX = re.compile(
    r'^\\(?:cdot|times|div|pm|mp|ast|star|circ|bullet|wedge|vee|cap|cup)$'
)


# Regex for number chunks (int, decimal, scientific; optional trailing . or ,)
NUMBER_CHUNK_REGEX = re.compile(r'^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?[.,]?$')


def get_expressions(s: str, type_: str = "step") -> List[dict]:
    """
    type_: "step" = only expressions with operator/LaTeX; "final" = also extract standalone numbers. 
    """
    if not isinstance(s, str):
        result: List[dict] = []
        print(result)
        return result

    cleaned = s.replace('$', '')
    chunks = [c for c in re.split(r'\s+', cleaned) if c]

    if not chunks:
        result = []
        print(result)
        return result

    def is_number_chunk(chunk: str) -> bool:
        if not chunk or not isinstance(chunk, str):
            return False
        stripped = chunk.rstrip('.,')
        return bool(NUMBER_CHUNK_REGEX.match(stripped))

    def is_math_operator(chunk: str) -> bool:
        if not chunk:
            return False
        if chunk in OPERATOR_TOKENS:
            return True
        if len(chunk) == 1 and OP_CHAR_REGEX.search(chunk):
            return True
        if MULTI_OP_REGEX.match(chunk):
            return True
        return False

    def starts_with_backslash(chunk: str) -> bool:
        return isinstance(chunk, str) and len(chunk) > 0 and chunk[0] == '\\'

    def is_symbol_chunk(chunk: str) -> bool:
        # Variable-ish token like V_HCl, d_B, x1, alpha2. Keep this conservative: no braces/spaces.
        return isinstance(chunk, str) and bool(re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', chunk))

    def is_latex_binary_operator(chunk: str) -> bool:
        return isinstance(chunk, str) and bool(LATEX_BINARY_OPERATOR_REGEX.match(chunk))

    def ends_with_comma(chunk: str) -> bool:
        return isinstance(chunk, str) and len(chunk) > 0 and chunk[-1] == ','

    def ends_with_operator(chunk: str) -> bool:
        return isinstance(chunk, str) and len(chunk) > 0 and OP_CHAR_AT_END_REGEX.search(chunk) is not None

    def starts_text_block(chunk: str) -> bool:
        return isinstance(chunk, str) and bool(TEXT_BLOCK_REGEX.match(chunk))

    def closes_text_block(chunk: str) -> bool:
        return isinstance(chunk, str) and '}' in chunk

    def qualifies_as_expression(chunk_array: list) -> bool:
        return len(chunk_array) > 0 and any(is_math_operator(c) or starts_with_backslash(c) for c in chunk_array)

    def would_start_expression(chunk: Optional[str], next_chunk: Optional[str]) -> bool:
        if not chunk:
            return False
        n_op = next_chunk is not None and is_math_operator(next_chunk)
        n_end_op = next_chunk is not None and ends_with_operator(next_chunk)
        n_backslash = next_chunk is not None and starts_with_backslash(next_chunk)
        return (
            starts_with_backslash(chunk) or is_math_operator(chunk) or ends_with_operator(chunk)
            or ends_with_comma(chunk) or n_op or n_end_op or n_backslash
        )

    def chunk_is_unit_with_punctuation(chunk: str) -> Optional[str]:
        if not chunk or not isinstance(chunk, str) or len(chunk) < 2:
            return None
        without_punct = chunk[:-1] if (chunk.endswith(',') or chunk.endswith('.')) else None
        return normalize_unit(without_punct) if without_punct and is_known_unit(without_punct) else None

    def is_known_unit(chunk_or_chunks: Union[str, list]) -> bool:
        s = ' '.join(chunk_or_chunks) if isinstance(chunk_or_chunks, list) else chunk_or_chunks
        if not s or not isinstance(s, str):
            return False
        normalized = ' '.join(s.split())
        stripped = normalized
        while stripped.endswith('.') or stripped.endswith(','):
            stripped = stripped[:-1]
        return normalized in KNOWN_UNITS or stripped in KNOWN_UNITS

    def normalize_unit(chunk_or_chunks: Union[str, list]) -> Optional[str]:
        s = ' '.join(chunk_or_chunks) if isinstance(chunk_or_chunks, list) else chunk_or_chunks
        if not s or not isinstance(s, str):
            return None
        normalized = ' '.join(s.split())
        stripped = normalized
        while stripped.endswith('.') or stripped.endswith(','):
            stripped = stripped[:-1]
        if normalized in KNOWN_UNITS:
            return normalized
        return stripped if stripped in KNOWN_UNITS else None

    def collect_unit(start_idx: int) -> Tuple[Optional[str], int]:
        collected: List[str] = []
        j = start_idx
        skip_text = False
        while j < len(chunks):
            c = chunks[j]
            if c == ',':
                break
            if starts_text_block(c):
                skip_text = True
                j += 1
                continue
            if skip_text:
                if closes_text_block(c):
                    skip_text = False
                j += 1
                continue
            next_c = chunks[j + 1] if j + 1 < len(chunks) else None
            if would_start_expression(c, next_c):
                break
            collected.append(c)
            j += 1

        unit: Optional[str] = None
        used_count = 0
        for k in range(1, len(collected) + 1):
            candidate = ' '.join(collected[:k])
            if is_known_unit(candidate):
                unit = normalize_unit(candidate) or candidate
                used_count = k

        return (unit, start_idx + used_count)

    result: List[dict] = []
    current: List[str] = []
    inside_text_block = False
    i = 0

    while i < len(chunks):
        chunk = chunks[i]
        next_chunk = chunks[i + 1] if i + 1 < len(chunks) else None

        # Skip \text{...} entirely — do not include in any expression
        if inside_text_block:
            if closes_text_block(chunk):
                inside_text_block = False
            i += 1
            continue
        if starts_text_block(chunk):
            inside_text_block = True
            i += 1
            continue

        # (1) Current chunk qualifies on its own
        current_starts_with_backslash = starts_with_backslash(chunk)
        current_is_operator = is_math_operator(chunk)
        current_ends_with_operator = ends_with_operator(chunk)
        current_ends_with_comma = ends_with_comma(chunk)

        # (2) Next chunk indicates we're still in an expression
        next_is_operator = next_chunk is not None and is_math_operator(next_chunk)
        next_ends_with_operator = next_chunk is not None and ends_with_operator(next_chunk)
        next_starts_with_backslash = next_chunk is not None and starts_with_backslash(next_chunk)

        # Treat the last chunk in the current expression as a "standalone operator" in two cases:
        #   - it's a normal math operator token, OR
        #   - it's a *binary* LaTeX operator (e.g. "\cdot") and the *current* chunk is a number or symbol.
        #
        # This way:
        #   "2 \cdot 10"  → "\cdot" acts like an operator so "10" is included.
        #   "M_HCl \cdot V_HCl" → "\cdot" pulls in "V_HCl".
        #   "2 \frac{12}{12} a1s" → "\frac{...}{...}" is NOT a binary operator, so it won't pull in "a1s".
        last_is_standalone_operator = len(current) > 0 and (
            is_math_operator(current[-1])
            or (is_latex_binary_operator(current[-1]) and (is_number_chunk(chunk) or is_symbol_chunk(chunk)))
        )
        continue_after_operator = len(current) > 0 and last_is_standalone_operator

        at_end_with_pending = next_chunk is None and len(current) > 0
        include_end_chunk = at_end_with_pending and (
            last_is_standalone_operator or current_starts_with_backslash or current_is_operator
            or current_ends_with_operator or current_ends_with_comma
        )

        include_current = (
            current_starts_with_backslash or current_is_operator or current_ends_with_operator
            or next_is_operator or next_ends_with_operator or next_starts_with_backslash
            or current_ends_with_comma or continue_after_operator or include_end_chunk
        )

        # Do not include a chunk if it's a known unit at the end
        if include_current and is_known_unit(chunk) and (next_chunk is None or next_chunk == ',') and len(current) > 0:
            include_current = False

        unit_from_chunk = chunk_is_unit_with_punctuation(chunk)
        if include_current and unit_from_chunk is not None and len(current) > 0:
            include_current = False

        if include_current:
            current.append(chunk)
            if current_ends_with_comma:
                if qualifies_as_expression(current):
                    unit, next_idx = collect_unit(i + 1)
                    result.append({"expr": ' '.join(current), "unit": unit})
                    i = next_idx - 1
                current = []
        else:
            if len(current) > 0:
                if qualifies_as_expression(current):
                    if unit_from_chunk is not None:
                        unit = unit_from_chunk
                        next_idx = i + 1
                    else:
                        unit, next_idx = collect_unit(i)
                    result.append({"expr": ' '.join(current), "unit": unit})
                    i = next_idx - 1
                current = []
            elif type_ == "final" and is_number_chunk(chunk):
                unit, next_idx = collect_unit(i + 1)  # unit comes after the number
                result.append({"expr": chunk, "unit": unit})
                i = next_idx - 1  # skip number and unit chunks

        i += 1

    if len(current) > 0 and qualifies_as_expression(current):
        result.append({"expr": ' '.join(current), "unit": ""})

    print(result)
    return result