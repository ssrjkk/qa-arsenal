"""Schema validator using JSON Schema."""

import json
import math
from decimal import Decimal
from typing import Any, NoReturn

import jsonschema

from validators.response_validator import ResponseValidator


def _reject_non_json_constant(constant: str) -> NoReturn:
    raise ValueError(f"invalid JSON numeric constant: {constant}")


def _require_finite_numbers(value: Any) -> None:
    # The grammar permits very large exponents, but the normal float decoder
    # can overflow to infinity. Do not validate that as a representable value.
    if (isinstance(value, float) and not math.isfinite(value)) or (
        isinstance(value, Decimal) and not value.is_finite()
    ):
        raise ValueError("JSON numbers must decode to finite values")
    if isinstance(value, dict):
        for child in value.values():
            _require_finite_numbers(child)
    elif isinstance(value, list):
        for child in value:
            _require_finite_numbers(child)


class SchemaValidator:
    """JSON Schema validator."""

    @staticmethod
    def validate(response: ResponseValidator, schema: dict) -> None:
        """Validate response against JSON schema."""
        try:
            # ResponseValidator.json intentionally returns {} when parsing fails.
            # An optional-fields object schema must not certify that fallback.
            data = response.response.json(parse_constant=_reject_non_json_constant)
            _require_finite_numbers(data)
        except ValueError as e:
            raise AssertionError(f"Schema validation failed: invalid JSON ({e})") from e
        try:
            jsonschema.validate(instance=data, schema=schema)
        except jsonschema.ValidationError as e:
            raise AssertionError(f"Schema validation failed: {e.message}")

    @staticmethod
    def is_valid_json(raw_response: Any, schema: dict) -> bool:
        """Check if raw response is valid JSON."""
        try:
            data = (
                json.loads(raw_response.text, parse_constant=_reject_non_json_constant)
                if hasattr(raw_response, "text") else raw_response
            )
            _require_finite_numbers(data)
            jsonschema.validate(instance=data, schema=schema)
            return True
        except Exception:
            return False
