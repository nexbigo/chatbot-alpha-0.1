"""
Python code validator
Performs syntax checking and advanced analysis on generated Python code without executing it
"""
import subprocess
import tempfile
import os
import ast
from typing import Dict, Any, Set


class UndefinedNameDetector(ast.NodeVisitor):
    """
    AST visitor to detect undefined names, functions, and variables
    """
    def __init__(self):
        self.undefined_names = []
        self.defined_names = set()
        self.builtin_names = set(dir(__builtins__)) if isinstance(__builtins__, dict) else set(dir(__builtins__))
        self.scopes = [self.builtin_names.copy()]
    
    def visit_FunctionDef(self, node):
        """Track function definitions"""
        self.defined_names.add(node.name)
        self.scopes.append(self.defined_names.copy())
        self.generic_visit(node)
        self.scopes.pop()
    
    def visit_AsyncFunctionDef(self, node):
        """Track async function definitions"""
        self.defined_names.add(node.name)
        self.scopes.append(self.defined_names.copy())
        self.generic_visit(node)
        self.scopes.pop()
    
    def visit_Assign(self, node):
        """Track variable assignments"""
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.defined_names.add(target.id)
        self.generic_visit(node)
    
    def visit_Name(self, node):
        """Detect undefined name usage"""
        if isinstance(node.ctx, ast.Load):
            if node.id not in self.defined_names and node.id not in self.builtin_names:
                # Check if it's a common builtin that might not be in __builtins__
                common_builtins = {
                    'print', 'len', 'range', 'str', 'int', 'float', 'list', 'dict',
                    'set', 'tuple', 'bool', 'open', 'input', 'enumerate', 'zip',
                    'map', 'filter', 'sorted', 'sum', 'min', 'max', 'abs', 'round',
                    'isinstance', 'issubclass', 'type', 'object', 'Exception',
                    'ValueError', 'TypeError', 'KeyError', 'IndexError', 'AttributeError',
                    'ImportError', 'RuntimeError', 'StopIteration', 'True', 'False',
                    'None', 'NotImplemented', 'Ellipsis', 'property', 'classmethod',
                    'staticmethod', 'super', 'iter', 'next'
                }
                if node.id not in common_builtins:
                    self.undefined_names.append({
                        'name': node.id,
                        'line': node.lineno,
                        'type': 'undefined_name'
                    })
        self.generic_visit(node)
    
    def visit_Call(self, node):
        """Detect undefined function calls"""
        if isinstance(node.func, ast.Name):
            name = node.func.id
            if name not in self.defined_names and name not in self.builtin_names:
                common_builtins = {
                    'print', 'len', 'range', 'str', 'int', 'float', 'list', 'dict',
                    'set', 'tuple', 'bool', 'open', 'input', 'enumerate', 'zip',
                    'map', 'filter', 'sorted', 'sum', 'min', 'max', 'abs', 'round',
                    'isinstance', 'issubclass', 'type', 'object', 'Exception'
                }
                if name not in common_builtins:
                    # Check if we already reported this
                    if not any(u['name'] == name and u['line'] == node.lineno for u in self.undefined_names):
                        self.undefined_names.append({
                            'name': name,
                            'line': node.lineno,
                            'type': 'undefined_function'
                        })
        self.generic_visit(node)


def validate_python(code: str) -> Dict[str, Any]:
    """
    Validate Python code syntax using py_compile
    
    Args:
        code: Python code as string
        
    Returns:
        Dictionary with validation results:
        {
            "valid": bool,
            "error": str or None,
            "error_type": str or None
        }
    """
    try:
        with tempfile.NamedTemporaryFile(
            suffix=".py", delete=False, mode='w'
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
            else:
                # Parse error type from stderr
                error_message = result.stderr
                error_type = "SyntaxError"
                print(f"Error Message: {error_message}")
                if "IndentationError" in error_message:
                    error_type = "IndentationError"
                elif "SyntaxError" in error_message:
                    error_type = "SyntaxError"
                
                return {
                    "valid": False,
                    "error": error_message,
                    "error_type": error_type
                }
        finally:
            # Clean up temporary file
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


def validate_python_advanced(code: str) -> Dict[str, Any]:
    """
    Advanced Python code validation using AST analysis
    Detects:
    - Syntax errors
    - Undefined names/functions
    - Indentation errors
    
    No external dependencies required!
    
    Args:
        code: Python code as string
        
    Returns:
        Dictionary with validation results:
        {
            "valid": bool,
            "syntax_errors": list,
            "undefined_names": list,
            "error_summary": str or None
        }
    """
    try:
        syntax_errors = []
        undefined_names = []
        
        # First, check syntax by parsing
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            syntax_errors.append({
                'message': str(e),
                'line': e.lineno,
                'offset': e.offset,
                'type': 'SyntaxError'
            })
            error_summary = f"Syntax Error at line {e.lineno}: {str(e)}"
            return {
                "valid": False,
                "syntax_errors": syntax_errors,
                "undefined_names": [],
                "error_summary": error_summary
            }
        except IndentationError as e:
            syntax_errors.append({
                'message': str(e),
                'line': e.lineno,
                'type': 'IndentationError'
            })
            error_summary = f"Indentation Error at line {e.lineno}: {str(e)}"
            return {
                "valid": False,
                "syntax_errors": syntax_errors,
                "undefined_names": [],
                "error_summary": error_summary
            }
        
        # Now analyze AST for undefined names
        detector = UndefinedNameDetector()
        detector.visit(tree)
        undefined_names = detector.undefined_names
        
        is_valid = len(syntax_errors) == 0 and len(undefined_names) == 0
        
        # Build error summary
        error_summary = None
        if syntax_errors or undefined_names:
            error_parts = []
            if syntax_errors:
                error_parts.append("Syntax Errors:")
                for err in syntax_errors:
                    error_parts.append(f"  Line {err['line']}: {err['message']}")
            
            if undefined_names:
                error_parts.append("Undefined Names/Functions:")
                for err in undefined_names:
                    error_type = "undefined function" if err['type'] == 'undefined_function' else "undefined name"
                    error_parts.append(f"  Line {err['line']}: '{err['name']}' is {error_type}")
            
            error_summary = "\n".join(error_parts)
        
        return {
            "valid": is_valid,
            "syntax_errors": syntax_errors,
            "undefined_names": undefined_names,
            "error_summary": error_summary
        }
            
    except Exception as e:
        return {
            "valid": False,
            "syntax_errors": [],
            "undefined_names": [],
            "error_summary": f"Validation error: {str(e)}"
        }


