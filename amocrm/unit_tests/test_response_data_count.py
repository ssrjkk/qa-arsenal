"""Offline count-validator tests using synthetic response payloads only."""

import json

import pytest
from requests import Response

from validators.response_validator import ResponseValidator


def _response(value):
    response = Response()
    response.encoding = "utf-8"
    response._content = json.dumps(value).encode(response.encoding)
    response.status_code = 200
    return ResponseValidator(response)


@pytest.mark.parametrize(
    "payload,minimum", [
        ({"data": [], "users": [1]}, 1),
        ({"users": [], "contacts": [1]}, 1),
        ({"data": None, "contacts": [1]}, 1),
        ({"data": {}, "contacts": [1]}, 1),
        ({"data": "abc"}, 1),
        ({"companies": {"name": "fixture"}}, 1),
        ({"data": 42}, 1),
        ({"data": False}, 0),
        ({"data": None}, 0),
        ({"unexpected": []}, 0),
        ([1], 0),
        (None, 0),
    ],
)
def test_data_count_cannot_certify_missing_wrong_type_or_smaller_array(payload, minimum):
    validator = _response(payload)
    assert validator.status(200).data_count(minimum) is validator
    with pytest.raises(AssertionError, match="Data (count|array|field)"):
        validator.raise_if_errors()


@pytest.mark.parametrize(
    "payload,minimum", [
        ({"data": []}, 0),
        ({"data": [], "users": [1]}, 0),
        ({"data": [None], "users": []}, 1),
        ({"users": [1, 2]}, 2),
        ({"contacts": [1]}, 1),
        ({"companies": [1]}, 1),
        ({"deals": []}, 0),
    ],
)
def test_data_count_keeps_real_arrays_and_fluent_chaining(payload, minimum):
    validator = _response(payload)
    assert validator.status(200).data_count(minimum) is validator
    validator.raise_if_errors()


def test_data_count_does_not_clear_other_errors():
    validator = _response({"data": [1]})
    with pytest.raises(AssertionError, match="Expected status 201"):
        validator.status(201).data_count(1).raise_if_errors()
