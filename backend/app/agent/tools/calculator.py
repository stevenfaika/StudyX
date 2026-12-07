"""CalculatorTool — safe arithmetic without eval()."""
from __future__ import annotations

import ast
import math
import re

from pydantic import BaseModel, ConfigDict, Field

from app.agent.exceptions import AgentValidationError
from app.agent.tool_registry import BaseTool

_PERCENT_OF = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*of\s+", re.IGNORECASE)
_PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s*%")
_ALLOWED_NAMES = {"pi": math.pi, "e": math.e}
_ALLOWED_FUNCTIONS = {
    "sqrt": (math.sqrt, 1, 1),
    "abs": (abs, 1, 1),
    "round": (round, 1, 2),
    "min": (min, 1, 8),
    "max": (max, 1, 8),
    "log": (math.log, 1, 2),
    "log10": (math.log10, 1, 1),
    "exp": (math.exp, 1, 1),
    "sin": (math.sin, 1, 1),
    "cos": (math.cos, 1, 1),
    "tan": (math.tan, 1, 1),
    "floor": (math.floor, 1, 1),
    "ceil": (math.ceil, 1, 1),
}
_MAX_NODES = 100
_MAX_EXPONENT = 1000


class CalculatorInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    expression: str = Field(min_length=1, max_length=500)
    precision: int = Field(default=6, ge=0, le=12)


class CalculatorTool(BaseTool):
    name = "calculator"
    description = (
        "Evaluates arithmetic expressions, percentages, and powers with a safe "
        "AST evaluator. Never executes user-supplied code."
    )
    input_schema = CalculatorInput
    timeout_seconds = 2.0

    async def run(self, payload: CalculatorInput) -> dict:
        expression = payload.expression.strip()
        normalized = self._normalise(expression)
        tree = self._parse(normalized)

        try:
            value = self._evaluate(tree.body, depth=0)
        except ZeroDivisionError as exc:
            raise AgentValidationError("Division by zero is not defined.") from exc
        except (OverflowError, ValueError) as exc:
            raise AgentValidationError("The expression produced an invalid result.") from exc

        if isinstance(value, complex) or not isinstance(value, (int, float)):
            raise AgentValidationError("The expression did not produce a real number.")
        if isinstance(value, float) and not math.isfinite(value):
            raise AgentValidationError("The expression produced a non-finite result.")

        rounded = round(value, payload.precision)
        return {
            "expression": expression,
            "normalized_expression": normalized,
            "result": rounded,
            "raw_result": value,
            "value_type": "int" if isinstance(value, int) else "float",
            "precision": payload.precision,
        }

    # ------------------------------------------------------------------
    # Parsing / evaluation
    # ------------------------------------------------------------------
    @staticmethod
    def _normalise(expression: str) -> str:
        text = expression.replace("^", "**")
        text = _PERCENT_OF.sub(r"((\1)/100)*", text)
        text = _PERCENT.sub(r"((\1)/100)", text)
        return text.strip()

    def _parse(self, expression: str) -> ast.Expression:
        try:
            tree = ast.parse(expression, mode="eval")
        except SyntaxError as exc:
            raise AgentValidationError("The expression is not valid arithmetic.") from exc
        if sum(1 for _ in ast.walk(tree)) > _MAX_NODES:
            raise AgentValidationError("The expression is too complex.")
        return tree

    def _evaluate(self, node: ast.AST, *, depth: int):
        if depth > 20:
            raise AgentValidationError("The expression is too deeply nested.")

        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise AgentValidationError("Only numeric constants are allowed.")
            return node.value

        if isinstance(node, ast.Name):
            if node.id in _ALLOWED_NAMES:
                return _ALLOWED_NAMES[node.id]
            raise AgentValidationError(f"Unknown name '{node.id}' is not allowed.")

        if isinstance(node, ast.UnaryOp):
            operand = self._evaluate(node.operand, depth=depth + 1)
            if isinstance(node.op, ast.UAdd):
                return +operand
            if isinstance(node.op, ast.USub):
                return -operand
            raise AgentValidationError("That unary operator is not allowed.")

        if isinstance(node, ast.BinOp):
            left = self._evaluate(node.left, depth=depth + 1)
            right = self._evaluate(node.right, depth=depth + 1)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.FloorDiv):
                return left // right
            if isinstance(node.op, ast.Mod):
                return left % right
            if isinstance(node.op, ast.Pow):
                if abs(right) > _MAX_EXPONENT:
                    raise AgentValidationError("Exponent is too large.")
                return left ** right
            raise AgentValidationError("That operator is not allowed.")

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise AgentValidationError("Only named mathematical functions are allowed.")
            entry = _ALLOWED_FUNCTIONS.get(node.func.id)
            if entry is None:
                raise AgentValidationError(f"Function '{node.func.id}' is not allowed.")
            function, minimum, maximum = entry
            if node.keywords:
                raise AgentValidationError("Keyword arguments are not allowed.")
            if not (minimum <= len(node.args) <= maximum):
                raise AgentValidationError(
                    f"Function '{node.func.id}' received the wrong number of arguments."
                )
            arguments = [self._evaluate(arg, depth=depth + 1) for arg in node.args]
            return function(*arguments)

        raise AgentValidationError("That expression contains an unsupported construct.")
