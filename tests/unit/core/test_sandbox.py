"""Tests for core/sandbox.py - Safe expression sandbox."""

import pytest
from ai_middleware.core.sandbox import TransformSandbox, evaluate_condition, transform_value


class TestTransformSandboxInit:
    """Tests for TransformSandbox initialization."""

    def test_default_init(self):
        """Test initialization with no arguments."""
        sandbox = TransformSandbox()
        assert sandbox._allowed_names == {}

    def test_init_with_allowed_names(self):
        """Test initialization with allowed names."""
        sandbox = TransformSandbox({"x": 1, "y": 2})
        assert sandbox._allowed_names == {"x": 1, "y": 2}


class TestTransformSandboxEvalSafe:
    """Tests for eval_safe method."""

    def test_string_literal_single_quotes(self):
        """Test single-quoted string literal."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe("'hello'")
        assert result == "hello"

    def test_string_literal_double_quotes(self):
        """Test double-quoted string literal."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe('"hello"')
        assert result == "hello"

    def test_integer_literal(self):
        """Test integer literal."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe("42")
        assert result == 42

    def test_float_literal(self):
        """Test float literal."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe("3.14")
        assert result == 3.14

    def test_boolean_true(self):
        """Test boolean True literal."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe("True")
        assert result is True

    def test_boolean_false(self):
        """Test boolean False literal."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe("False")
        assert result is False

    def test_none_literal(self):
        """Test None literal."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe("None")
        assert result is None

    def test_list_literal(self):
        """Test list literal."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe("[1, 2, 3]")
        assert result == [1, 2, 3]

    def test_dict_literal(self):
        """Test dictionary literal."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe('{"a": 1, "b": 2}')
        assert result == {"a": 1, "b": 2}

    def test_variable_lookup(self):
        """Test variable lookup from context."""
        sandbox = TransformSandbox({"name": "world"})
        result = sandbox.eval_safe("name")
        assert result == "world"

    def test_context_overrides_allowed_names(self):
        """Test that context overrides allowed names."""
        sandbox = TransformSandbox({"x": 1})
        result = sandbox.eval_safe("x", {"x": 5})
        assert result == 5

    def test_unknown_variable_raises(self):
        """Test that unknown variable raises ValueError."""
        sandbox = TransformSandbox()
        with pytest.raises(ValueError, match="Unknown variable"):
            sandbox.eval_safe("unknown_var")

    def test_addition(self):
        """Test arithmetic addition."""
        sandbox = TransformSandbox({"a": 3, "b": 4})
        result = sandbox.eval_safe("a + b")
        assert result == 7

    def test_multiplication(self):
        """Test arithmetic multiplication."""
        sandbox = TransformSandbox({"a": 3, "b": 4})
        result = sandbox.eval_safe("a * b")
        assert result == 12

    def test_modulo(self):
        """Test arithmetic modulo."""
        sandbox = TransformSandbox({"a": 10, "b": 3})
        result = sandbox.eval_safe("a % b")
        assert result == 1

    def test_power(self):
        """Test exponentiation."""
        sandbox = TransformSandbox({"a": 2, "b": 3})
        result = sandbox.eval_safe("a ** b")
        assert result == 8

    def test_comparison_equals(self):
        """Test equality comparison."""
        sandbox = TransformSandbox({"a": 5, "b": 5})
        result = sandbox.eval_safe("a == b")
        assert result is True

    def test_comparison_not_equals(self):
        """Test not-equals comparison."""
        sandbox = TransformSandbox({"a": 5, "b": 3})
        result = sandbox.eval_safe("a != b")
        assert result is True

    def test_comparison_less_than(self):
        """Test less-than comparison."""
        sandbox = TransformSandbox({"a": 3, "b": 5})
        result = sandbox.eval_safe("a < b")
        assert result is True

    def test_comparison_greater_than_or_equal(self):
        """Test greater-than-or-equal comparison."""
        sandbox = TransformSandbox({"a": 5, "b": 3})
        result = sandbox.eval_safe("a >= b")
        assert result is True

    def test_boolean_and(self):
        """Test boolean AND."""
        sandbox = TransformSandbox({"a": True, "b": True})
        result = sandbox.eval_safe("a and b")
        assert result is True

    def test_boolean_or(self):
        """Test boolean OR."""
        sandbox = TransformSandbox({"a": False, "b": True})
        result = sandbox.eval_safe("a or b")
        assert result is True

    def test_boolean_not(self):
        """Test boolean NOT."""
        sandbox = TransformSandbox({"a": False})
        result = sandbox.eval_safe("not a")
        assert result is True

    def test_membership_in(self):
        """Test 'in' operator."""
        sandbox = TransformSandbox({"a": 1, "lst": [1, 2, 3]})
        result = sandbox.eval_safe("a in lst")
        assert result is True

    def test_membership_not_in(self):
        """Test 'not in' operator."""
        sandbox = TransformSandbox({"a": 5, "lst": [1, 2, 3]})
        result = sandbox.eval_safe("a not in lst")
        assert result is True

    def test_len_function(self):
        """Test len() built-in function."""
        sandbox = TransformSandbox({"lst": [1, 2, 3]})
        result = sandbox.eval_safe("len(lst)")
        assert result == 3

    def test_sorted_function(self):
        """Test sorted() built-in function."""
        sandbox = TransformSandbox({"lst": [3, 1, 2]})
        result = sandbox.eval_safe("sorted(lst)")
        assert result == [1, 2, 3]

    def test_range_function(self):
        """Test range() built-in function."""
        sandbox = TransformSandbox()
        result = sandbox.eval_safe("range(5)")
        assert result == [0, 1, 2, 3, 4]

    def test_subscript_access(self):
        """Test subscript access for list."""
        sandbox = TransformSandbox({"lst": [10, 20, 30]})
        result = sandbox.eval_safe("lst[1]")
        assert result == 20

    def test_dict_access(self):
        """Test dictionary key access."""
        sandbox = TransformSandbox({"d": {"key": "value"}})
        result = sandbox.eval_safe('d["key"]')
        assert result == "value"

    def test_nested_property_access(self):
        """Test nested attribute access."""
        nested = {"y": {"z": 42}}
        sandbox = TransformSandbox({"x": nested})
        result = sandbox.eval_safe("x.y.z")
        assert result == 42

    def test_function_call_not_allowed(self):
        """Test that arbitrary function calls are not allowed."""
        sandbox = TransformSandbox({"os": __import__("os")})
        with pytest.raises(ValueError, match="Function calls not allowed"):
            sandbox.eval_safe("os.system('echo test')")

    def test_invalid_syntax(self):
        """Test that invalid syntax raises ValueError."""
        sandbox = TransformSandbox()
        with pytest.raises(ValueError, match="Invalid expression syntax"):
            sandbox.eval_safe("{{invalid")


class TestEvaluateCondition:
    """Tests for evaluate_condition function."""

    def test_simple_comparison(self):
        """Test simple comparison condition."""
        result = evaluate_condition("count > 5", {"count": 10})
        assert result is True

    def test_string_comparison(self):
        """Test string comparison condition."""
        result = evaluate_condition("status == 'active'", {"status": "active"})
        assert result is True

    def test_boolean_result(self):
        """Test condition that returns boolean."""
        result = evaluate_condition("enabled", {"enabled": True})
        assert result is True

    def test_str_helper(self):
        """Test str() helper in condition."""
        result = evaluate_condition("str(count) == '10'", {"count": 10})
        assert result is True


class TestTransformValue:
    """Tests for transform_value function."""

    def test_arithmetic_transform(self):
        """Test arithmetic transformation."""
        result = transform_value("price * 1.1", {"price": 100})
        assert result == pytest.approx(110)

    def test_string_concat(self):
        """Test string concatenation."""
        result = transform_value("first + ' ' + last", {"first": "Hello", "last": "World"})
        assert result == "Hello World"

    def test_list_slice(self):
        """Test list slicing."""
        result = transform_value("items[:2]", {"items": [1, 2, 3, 4]})
        assert result == [1, 2]

    def test_dict_creation(self):
        """Test creating dictionary."""
        result = transform_value(
            '{"name": user_name, "age": user_age}',
            {"user_name": "John", "user_age": 30}
        )
        assert result == {"name": "John", "age": 30}