"""Safe expression sandbox for workflow transformations."""

import ast
import operator
from typing import Any, Callable


# Safe operators mapping
SAFE_OPERATORS: dict[str, Callable] = {
    # Comparison
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
    # Boolean
    "and": lambda a, b: bool(a) and bool(b),
    "or": lambda a, b: bool(a) or bool(b),
    "not": operator.not_,
    # Arithmetic
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
    "//": operator.floordiv,
    "%": operator.mod,
    "**": operator.pow,
    # Membership
    "in": lambda a, b: a in b,
    "not in": lambda a, b: a not in b,
}


class TransformSandbox:
    """Safe evaluation sandbox for workflow transform and condition expressions."""

    def __init__(self, allowed_names: dict[str, Any] | None = None):
        """Initialize the sandbox.

        Args:
            allowed_names: Dict of allowed variable names and their values
        """
        self._allowed_names = allowed_names or {}

    def eval_safe(self, expression: str, context: dict[str, Any] | None = None) -> Any:
        """Safely evaluate an expression.

        Args:
            expression: The expression to evaluate
            context: Additional context variables

        Returns:
            The result of the evaluation

        Raises:
            ValueError: If expression is invalid or unsafe
        """
        # Merge context with allowed names
        eval_context = {**self._allowed_names}
        if context:
            eval_context.update(context)

        # Simple literal expressions
        expression = expression.strip()

        # String literals
        if expression.startswith(("'", '"')) and expression.endswith((
            "'", '"')):
            return expression[1:-1]

        # Number literals
        try:
            return ast.literal_eval(expression)
        except (ValueError, SyntaxError):
            pass

        # Boolean literals
        if expression == "True":
            return True
        if expression == "False":
            return False
        if expression == "None":
            return None

        # List/dict literals
        if expression.startswith(("[", "{")):
            try:
                return ast.literal_eval(expression)
            except (ValueError, SyntaxError):
                pass

        # For complex expressions, use safe evaluation
        return self._safe_eval(expression, eval_context)

    def _safe_eval(self, expression: str, context: dict[str, Any]) -> Any:
        """Safely evaluate a complex expression using ast.

        Args:
            expression: The expression to evaluate
            context: Variable context

        Returns:
            The result of evaluation

        Raises:
            ValueError: If expression uses unsafe patterns
        """
        # Parse the expression into AST
        try:
            tree = ast.parse(expression, mode="eval")
        except SyntaxError as e:
            raise ValueError(f"Invalid expression syntax: {e}")

        # Validate and evaluate
        return self._eval_node(tree.body, context)

    def _eval_node(self, node: ast.AST, context: dict[str, Any]) -> Any:
        """Evaluate an AST node safely.

        Args:
            node: AST node to evaluate
            context: Variable context

        Returns:
            Evaluated result
        """
        # Name (variable lookup)
        if isinstance(node, ast.Name):
            if node.id in context:
                return context[node.id]
            raise ValueError(f"Unknown variable: {node.id}")

        # Constants (numbers, strings, booleans, None)
        if isinstance(node, ast.Constant):
            return node.value

        # For older Python compatibility
        if isinstance(node, (ast.Num, ast.Str, ast.NameConstant)):
            return getattr(node, "value", None)

        # List expressions
        if isinstance(node, ast.List):
            return [
                self._eval_node(el, context) for el in node.elts
            ]

        # Dict expressions
        if isinstance(node, ast.Dict):
            result = {}
            for key, value in zip(node.keys, node.values):
                key_val = (
                    self._eval_node(key, context)
                    if key else None
                )
                result[key_val] = self._eval_node(value, context)
            return result

        # Tuple expressions
        if isinstance(node, ast.Tuple):
            return tuple(
                self._eval_node(el, context) for el in node.elts
            )

        # Binary operations (a + b, a - b, etc.)
        if isinstance(node, ast.BinOp):
            left = self._eval_node(node.left, context)
            right = self._eval_node(node.right, context)
            op_char = self._get_op_char(node.op)

            if op_char in SAFE_OPERATORS:
                return SAFE_OPERATORS[op_char](left, right)
            raise ValueError(f"Unsupported operator: {op_char}")

        # Unary operations (not, -)
        if isinstance(node, ast.UnaryOp):
            operand = self._eval_node(node.operand, context)
            if isinstance(node.op, ast.Not):
                return not operand
            if isinstance(node.op, ast.USub):
                return -operand
            if isinstance(node.op, ast.UAdd):
                return +operand
            raise ValueError(f"Unsupported unary operator: {type(node.op)}")

        # Compare operations (a == b, a < b, etc.)
        if isinstance(node, ast.Compare):
            left = self._eval_node(node.left, context)
            result = left

            for op, comparator in zip(node.ops, node.comparators):
                right = self._eval_node(comparator, context)
                op_char = self._get_op_char(op)

                if op_char == "==":
                    result = result == right
                elif op_char == "!=":
                    result = result != right
                elif op_char == "<":
                    result = result < right
                elif op_char == "<=":
                    result = result <= right
                elif op_char == ">":
                    result = result > right
                elif op_char == ">=":
                    result = result >= right
                elif op_char == "in":
                    result = result in right
                elif op_char == "not in":
                    result = result not in right
                else:
                    raise ValueError(f"Unsupported compare: {op_char}")

            return result

        # Boolean operations (and, or)
        if isinstance(node, ast.BoolOp):
            values = [self._eval_node(v, context) for v in node.values]

            if isinstance(node.op, ast.And):
                result = True
                for v in values:
                    result = result and v
                    if not result:
                        return False
                return result
            elif isinstance(node.op, ast.Or):
                for v in values:
                    if v:
                        return v
                return False

            raise ValueError(f"Unsupported bool op: {type(node.op)}")

        # Subscript (dict/list access)
        if isinstance(node, ast.Subscript):
            slice_node = node.slice
            obj = None

            # Handle slice objects (e.g., items[:2], items[1:3], items[::2])
            if isinstance(slice_node, ast.Slice):
                start = self._eval_node(slice_node.lower, context) if slice_node.lower else None
                stop = self._eval_node(slice_node.upper, context) if slice_node.upper else None
                step = self._eval_node(slice_node.step, context) if slice_node.step else None
                obj = slice(start, stop, step)
            elif isinstance(slice_node, ast.Constant):
                obj = slice_node.value
            else:
                obj = self._eval_node(slice_node, context)

            # Evaluate the value being subscripted
            value = self._eval_node(node.value, context)

            return value[obj]

        # Attribute access (obj.attr)
        if isinstance(node, ast.Attribute):
            obj = self._eval_node(node.value, context)
            # Support dict key access via attribute notation
            if isinstance(obj, dict):
                if node.attr in obj:
                    return obj[node.attr]
                raise ValueError(f"Dict has no key '{node.attr}'")
            if hasattr(obj, node.attr):
                return getattr(obj, node.attr)
            raise ValueError(f"Object has no attribute '{node.attr}'")

        # Call expressions (for safe built-in functions)
        if isinstance(node, ast.Call):
            func_name = ""
            if isinstance(node.func, ast.Name):
                func_name = node.func.id

            # Allow certain built-in functions
            if func_name in ("len", "str", "int", "float", "bool", "list", "dict", "type", "range", "enumerate", "sorted", "min", "max", "sum", "abs", "round", "any", "all"):
                args = [self._eval_node(arg, context) for arg in node.args]

                if func_name == "len":
                    return len(args[0])
                elif func_name == "str":
                    return str(args[0]) if args else ""
                elif func_name == "int":
                    return int(args[0]) if args else 0
                elif func_name == "float":
                    return float(args[0]) if args else 0.0
                elif func_name == "bool":
                    return bool(args[0]) if args else False
                elif func_name == "list":
                    return list(args[0]) if args else []
                elif func_name == "dict":
                    return dict(args[0]) if args else {}
                elif func_name == "type":
                    return type(args[0]) if args else type(None)
                elif func_name == "range":
                    return list(range(*args)) if args else []
                elif func_name == "enumerate":
                    return list(enumerate(args[0])) if args else []
                elif func_name == "sorted":
                    return sorted(args[0]) if args else []
                elif func_name == "min":
                    return min(*args) if args else None
                elif func_name == "max":
                    return max(*args) if args else None
                elif func_name == "sum":
                    return sum(args[0]) if args else 0
                elif func_name == "abs":
                    return abs(args[0]) if args else 0
                elif func_name == "round":
                    return round(args[0], *args[1:]) if args else 0
                elif func_name == "any":
                    return any(args[0]) if args else False
                elif func_name == "all":
                    return all(args[0]) if args else False
                raise ValueError(f"Unsupported function: {func_name}")

            raise ValueError(f"Function calls not allowed: {func_name}")

        raise ValueError(f"Unsupported expression type: {type(node).__name__}")

    def _get_op_char(self, op: ast.AST) -> str:
        """Get the operator character from an AST operator."""
        op_map = {
            ast.Add: "+",
            ast.Sub: "-",
            ast.Mult: "*",
            ast.Div: "/",
            ast.FloorDiv: "//",
            ast.Mod: "%",
            ast.Pow: "**",
            ast.Eq: "==",
            ast.NotEq: "!=",
            ast.Lt: "<",
            ast.LtE: "<=",
            ast.Gt: ">",
            ast.GtE: ">=",
            ast.Is: "is",
            ast.IsNot: "is not",
            ast.In: "in",
            ast.NotIn: "not in",
            ast.Not: "not",
            ast.UAdd: "+",
            ast.USub: "-",
        }
        return op_map.get(type(op), str(op))


def evaluate_condition(
    condition: str,
    context: dict[str, Any],
) -> bool:
    """Evaluate a condition expression.

    Args:
        condition: The condition expression (e.g., "count > 5" or "status == 'active'")
        context: Variable context for evaluation

    Returns:
        Boolean result of the condition

    Raises:
        ValueError: If condition cannot be evaluated
    """
    sandbox = TransformSandbox()

    # Add string conversion helpers
    def _str(val: Any) -> str:
        return str(val) if val is not None else ""

    def _eq(a: Any, b: Any) -> bool:
        return str(a) == str(b)

    extended_context = {
        **context,
        "str": _str,
        "eq": _eq,
    }

    result = sandbox.eval_safe(condition, extended_context)
    return bool(result)


def transform_value(
    expression: str,
    context: dict[str, Any],
) -> Any:
    """Transform a value using an expression.

    Args:
        expression: The transform expression
        context: Variable context

    Returns:
        Transformed value
    """
    sandbox = TransformSandbox()
    return sandbox.eval_safe(expression, context)