"""Hermetic unit tests for the JSON-schema validator (no network)."""

import json

import pytest

from validators.schema_validator import SchemaValidator

USER_SCHEMA = {
    "type": "object",
    "required": ["id", "name"],
    "properties": {
        "id": {"type": "integer"},
        "name": {"type": "string", "minLength": 1},
    },
}


class FakeRaw:
    def __init__(self, text):
        self.text = text


class TestIsValidJson:
    def test_valid_payload(self):
        raw = FakeRaw(json.dumps({"id": 1, "name": "alice"}))
        assert SchemaValidator.is_valid_json(raw, USER_SCHEMA) is True

    def test_missing_required_field(self):
        raw = FakeRaw(json.dumps({"id": 1}))
        assert SchemaValidator.is_valid_json(raw, USER_SCHEMA) is False

    def test_wrong_type(self):
        raw = FakeRaw(json.dumps({"id": "x", "name": "alice"}))
        assert SchemaValidator.is_valid_json(raw, USER_SCHEMA) is False

    def test_invalid_json_text(self):
        raw = FakeRaw("not-json")
        assert SchemaValidator.is_valid_json(raw, USER_SCHEMA) is False

    def test_raw_dict_input(self):
        data = {"id": 1, "name": "alice"}
        assert SchemaValidator.is_valid_json(data, USER_SCHEMA) is True

    def test_min_length_enforced(self):
        raw = FakeRaw(json.dumps({"id": 1, "name": ""}))
        assert SchemaValidator.is_valid_json(raw, USER_SCHEMA) is False


@pytest.mark.parametrize("pagination,expected", [({"page": 1}, True), ("invalid", False), ([], False)])
def test_pipeline_validates_the_actual_pagination_field(pagination, expected):
    from pipelines.api.utils.schema_validator import validate

    assert validate({"_embedded": {}, "pagination": pagination}, "pagination") is expected


@pytest.mark.parametrize(
    "schema_name,payload,expected",
    [
        ("contact", {"id": 1, "name": "fixture"}, True),
        ("contact", {}, False),
        ("contatc", {}, False),
        ("", {"id": 1, "name": "fixture"}, False),
    ],
)
def test_pipeline_requires_a_known_schema(schema_name, payload, expected):
    from types import SimpleNamespace

    from pipelines.api.utils.schema_validator import validate, validate_response

    assert validate(payload, schema_name) is expected
    assert validate_response(SimpleNamespace(json=lambda: payload), schema_name) is expected


def _response(text):
    from requests import Response

    raw = Response()
    raw.encoding = "utf-8"
    raw._content = text.encode(raw.encoding)
    return raw


@pytest.mark.parametrize(
    "text", ["not-json", "", "{", '{"value": NaN}', '{"value": Infinity}', '{"value": -Infinity}']
)
def test_schema_validation_requires_valid_json_syntax(text):
    from validators.response_validator import ResponseValidator

    # An object schema without required properties must still reject malformed JSON.
    raw = _response(text)
    schema = {"type": "object"}
    assert SchemaValidator.is_valid_json(raw, schema) is False
    with pytest.raises(AssertionError, match="invalid JSON"):
        SchemaValidator.validate(ResponseValidator(raw), schema)


@pytest.mark.parametrize(
    "text", ["{}", '{"value": 0}', '{"value": "NaN"}', '{"value": null}', '{"value": true}']
)
def test_valid_json_object_passes_both_schema_entrypoints(text):
    from validators.response_validator import ResponseValidator

    raw = _response(text)
    schema = {"type": "object"}
    assert SchemaValidator.is_valid_json(raw, schema) is True
    SchemaValidator.validate(ResponseValidator(raw), schema)


def test_valid_json_can_still_fail_schema():
    from validators.response_validator import ResponseValidator

    raw = _response('{"value": "NaN"}')
    schema = {"type": "object", "properties": {"value": {"type": "number"}}}
    assert not SchemaValidator.is_valid_json(raw, schema)
    with pytest.raises(AssertionError, match="Schema validation failed"):
        SchemaValidator.validate(ResponseValidator(raw), schema)


@pytest.mark.parametrize("text", ['{"value": 1e9999}', '{"values": [{"value": -1e9999}]}'])
def test_json_values_must_remain_finite_after_decoding(text):
    from validators.response_validator import ResponseValidator

    raw = _response(text)
    schema = {"type": "object"}
    assert not SchemaValidator.is_valid_json(raw, schema)
    with pytest.raises(AssertionError, match="finite"):
        SchemaValidator.validate(ResponseValidator(raw), schema)


@pytest.mark.parametrize("number", [float("nan"), float("inf"), float("-inf")])
@pytest.mark.parametrize("nested", [False, True])
def test_predecoded_nonfinite_numbers_are_rejected(number, nested):
    payload = {"rows": [{"value": number}]} if nested else {"value": number}
    original_value = payload["rows"][0]["value"] if nested else payload["value"]
    assert not SchemaValidator.is_valid_json(payload, {"type": "object"})
    assert (payload["rows"][0]["value"] if nested else payload["value"]) is original_value


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_predecoded_decimal_nonfinite_number_is_rejected(value):
    from decimal import Decimal

    payload = {"numbers": [Decimal(value)]}
    assert not SchemaValidator.is_valid_json(payload, {"type": "object"})


def test_finite_nested_json_values_preserve_schema_semantics():
    from decimal import Decimal

    from validators.response_validator import ResponseValidator

    text = '[0, -2, 1.5, 1e308, true, null, "NaN", "Infinity", {"x": [3, 4]}]'
    schema = {"type": "array"}
    raw = _response(text)
    assert SchemaValidator.is_valid_json(raw, schema)
    SchemaValidator.validate(ResponseValidator(raw), schema)
    assert SchemaValidator.is_valid_json(json.loads(text), schema)
    assert SchemaValidator.is_valid_json({"x": Decimal("1.5")}, {"type": "object"})
    assert SchemaValidator.is_valid_json(_response("1.0"), {"type": "integer"})
    SchemaValidator.validate(ResponseValidator(_response("1.0")), {"type": "integer"})
