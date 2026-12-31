"""Hermetic unit tests for the schema validation layer (no network)."""

import pytest

from api_client.schemas import (
    FieldSchema,
    ResponseValidator,
    Schema,
    ValidationError,
    validate_field,
    validate_length,
    validate_object,
    validate_pattern,
    validate_type,
)


class TestValidateType:
    def test_valid_type_passes(self):
        validate_type(42, int, "id")

    def test_none_passes(self):
        validate_type(None, int, "id")

    def test_wrong_type_raises(self):
        with pytest.raises(ValidationError):
            validate_type("not-an-int", int, "id")


class TestValidatePattern:
    def test_matching_pattern_passes(self):
        validate_pattern("user@example.com", r"^[\w\.-]+@[\w\.-]+\.\w+$", "email")

    def test_bad_pattern_raises(self):
        with pytest.raises(ValidationError):
            validate_pattern("not-an-email", r"^[\w\.-]+@[\w\.-]+\.\w+$", "email")

    def test_empty_value_is_checked_against_pattern(self):
        with pytest.raises(ValidationError):
            validate_pattern("", r"^.+$", "name")
        validate_pattern("", r"^$", "name")


class TestValidateLength:
    def test_within_bounds_passes(self):
        validate_length("abc", 1, 5, "name")

    def test_below_min_raises(self):
        with pytest.raises(ValidationError):
            validate_length("", 1, None, "name")

    def test_above_max_raises(self):
        with pytest.raises(ValidationError):
            validate_length("abcdef", None, 3, "name")


class TestValidateField:
    def test_required_nonnullable_none_raises(self):
        with pytest.raises(ValidationError):
            validate_field(None, FieldSchema("id", required=True), "id")

    def test_nullable_none_passes(self):
        validate_field(None, FieldSchema("note", required=False, nullable=True), "note")
        with pytest.raises(ValidationError, match="not nullable"):
            validate_field(None, FieldSchema("note", required=False), "note")

    def test_items_schema_applies_to_lists(self):
        schema = FieldSchema("items", items_schema=FieldSchema("n", type=int))
        validate_field([1, 2, 3], schema, "items")
        with pytest.raises(ValidationError):
            validate_field([1, "two"], schema, "items")


class TestValidateObject:
    def test_non_dict_returns_error(self):
        assert validate_object([], Schema([])) == ["Expected object, got list"]

    def test_collects_all_errors(self):
        errors = validate_object(
            {"id": "wrong", "name": ""},
            Schema([FieldSchema("id", type=int), FieldSchema("name", type=str, min_length=1)]),
        )
        assert len(errors) == 2


class TestResponseValidator:
    def test_valid_user_passes(self):
        user = {
            "id": 1,
            "name": "Alice",
            "username": "alice",
            "email": "alice@example.com",
            "phone": "123",
            "website": "alice.dev",
        }
        assert ResponseValidator.validate_user(user) == []

    def test_invalid_user_collects_errors(self):
        user = {"id": "x", "name": "", "email": "bad"}
        errors = ResponseValidator.validate_user(user)
        assert any("id" in e for e in errors)
        assert any("name" in e for e in errors)
        assert any("email" in e for e in errors)

    def test_valid_post_passes(self):
        post = {"id": 1, "userId": 1, "title": "t", "body": "b"}
        assert ResponseValidator.validate_post(post) == []

    def test_valid_todo_passes(self):
        todo = {"id": 1, "userId": 1, "title": "t", "completed": True}
        assert ResponseValidator.validate_todo(todo) == []

    def test_user_list_validates_each_item(self):
        users = [
            {"id": 1, "name": "a", "username": "a", "email": "a@b.c", "phone": "", "website": ""},
            {"id": 2, "name": "", "username": "", "email": "", "phone": "", "website": ""},
        ]
        errors = ResponseValidator.validate_user_list(users)
        assert len(errors) == 3
        assert all(
            any(field in error for error in errors)
            for field in ("'name'", "'username'", "'email'")
        )

def test_schema_distinguishes_missing_and_explicit_null():
    schema = Schema([
        FieldSchema("required_nullable", required=True, nullable=True, type=str),
        FieldSchema("optional_nonnull", required=False, nullable=False, type=str),
    ])
    assert validate_object({"required_nullable": None}, schema) == []
    assert any("required_nullable" in error for error in validate_object({}, schema))
    assert any("optional_nonnull" in error for error in validate_object(
        {"required_nullable": None, "optional_nonnull": None}, schema
    ))


def test_closed_object_rejects_undeclared_keys():
    schema = Schema([FieldSchema("id", type=int)], allow_extra_fields=False)
    assert validate_object({"id": 1}, schema) == []
    assert any("unexpected" in error for error in validate_object(
        {"id": 1, "unexpected": "fixture"}, schema
    ))


def test_required_pattern_is_not_skipped_for_empty_string():
    schema = Schema([FieldSchema("name", type=str, pattern=r"^.+$")])
    assert validate_object({"name": ""}, schema)


def test_boolean_is_not_a_valid_integer_field():
    schema = Schema([FieldSchema("id", type=int)])
    assert validate_object({"id": True}, schema)



@pytest.mark.parametrize("validator", [
    ResponseValidator.validate_user_list,
    ResponseValidator.validate_post_list,
    ResponseValidator.validate_todo_list,
])
def test_list_validator_rejects_non_array(validator):
    assert validator([]) == []
    for invalid in ({}, "", None, 12):
        assert validator(invalid) == [f"Expected list, got {type(invalid).__name__}"]


def test_items_schema_requires_an_array():
    schema = Schema([FieldSchema("items", items_schema=FieldSchema("item", type=int))])
    assert validate_object({"items": [1, 2]}, schema) == []
    assert validate_object({"items": {}}, schema)
    assert validate_object({"items": "fixture"}, schema)


def test_length_constraint_reports_error_for_unsized_value():
    schema = Schema([FieldSchema("name", min_length=1)])
    assert validate_object({"name": 17}, schema)
