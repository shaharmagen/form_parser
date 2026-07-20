"""validation_service: rule-based validation and completeness scoring for extracted form JSON.

This module has zero external dependencies (no Azure calls), so it can be
unit-tested in isolation and reused as-is for Part 2 if needed.
"""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List

_ID_NUMBER_PATTERN = re.compile(r"^\d{9}$")
_DAY_PATTERN = re.compile(r"^(0?[1-9]|[12]\d|3[01])$")
_MONTH_PATTERN = re.compile(r"^(0?[1-9]|1[0-2])$")
_YEAR_PATTERN = re.compile(r"^(19|20)\d{2}$")
_PHONE_PATTERN = re.compile(r"^0\d{8,9}$")
_VALID_GENDERS = {"זכר", "נקבה", "male", "female", "m", "f"}

_DATE_FIELDS = (
    "dateOfBirth",
    "dateOfInjury",
    "formFillingDate",
    "formReceiptDateAtClinic",
)


@dataclass
class ValidationIssue:
    """A single validation problem found in one field."""

    field_path: str
    message: str


@dataclass
class ValidationReport:
    """Aggregate validation result for an extracted form."""

    issues: List[ValidationIssue] = field(default_factory=list)
    completeness_percent: float = 0.0
    total_fields: int = 0
    filled_fields: int = 0

    @property
    def is_valid(self) -> bool:
        """Whether the extraction passed all rule-based checks."""
        return len(self.issues) == 0


def _flatten_leaf_values(data: Dict[str, Any], prefix: str = "") -> Dict[str, str]:
    """Flatten a nested form dict into {dotted.path: value} pairs for leaves only.

    Args:
        data: The (possibly nested) form dictionary.
        prefix: Internal accumulator for the dotted path prefix.

    Returns:
        A flat dictionary mapping dotted field paths to their string values.
    """
    flattened: Dict[str, str] = {}
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flattened.update(_flatten_leaf_values(value, path))
        else:
            flattened[path] = value if isinstance(value, str) else ""
    return flattened


def _compute_completeness(flat_fields: Dict[str, str]) -> tuple[int, int, float]:
    """Compute how many leaf fields are non-empty.

    Args:
        flat_fields: Dotted-path -> value mapping produced by _flatten_leaf_values.

    Returns:
        A tuple of (filled_count, total_count, percentage).
    """
    total = len(flat_fields)
    filled = sum(1 for value in flat_fields.values() if value.strip())
    percentage = round((filled / total) * 100, 1) if total else 0.0
    return filled, total, percentage


def _validate_id_number(value: str) -> ValidationIssue | None:
    """Validate that idNumber, if present, is exactly 9 digits."""
    if value and not _ID_NUMBER_PATTERN.match(value.strip()):
        return ValidationIssue("idNumber", "ID number must be exactly 9 digits.")
    return None


def _validate_gender(value: str) -> ValidationIssue | None:
    """Validate that gender, if present, is a recognized value."""
    if value and value.strip().lower() not in _VALID_GENDERS:
        return ValidationIssue("gender", f"Unrecognized gender value: '{value}'.")
    return None


def _validate_phone(field_path: str, value: str) -> ValidationIssue | None:
    """Validate that a phone number, if present, looks like a valid IL number."""
    digits_only = re.sub(r"\D", "", value)
    if value and not _PHONE_PATTERN.match(digits_only):
        return ValidationIssue(field_path, f"Phone number looks invalid: '{value}'.")
    return None


def _validate_date_block(date_field_name: str, form_data: Dict[str, Any]) -> List[ValidationIssue]:
    """Validate the day/month/year sub-fields of a single date block.

    Args:
        date_field_name: One of the keys in _DATE_FIELDS.
        form_data: The full extracted form dictionary.

    Returns:
        A list of validation issues found in this date block (may be empty).
    """
    issues: List[ValidationIssue] = []
    date_block = form_data.get(date_field_name, {})
    if not isinstance(date_block, dict):
        return issues

    day, month, year = date_block.get("day", ""), date_block.get("month", ""), date_block.get("year", "")

    if day and not _DAY_PATTERN.match(day.strip()):
        issues.append(ValidationIssue(f"{date_field_name}.day", f"Invalid day value: '{day}'."))
    if month and not _MONTH_PATTERN.match(month.strip()):
        issues.append(ValidationIssue(f"{date_field_name}.month", f"Invalid month value: '{month}'."))
    if year and not _YEAR_PATTERN.match(year.strip()):
        issues.append(ValidationIssue(f"{date_field_name}.year", f"Invalid year value: '{year}'."))

    return issues


def validate_extracted_form(form_data: Dict[str, Any]) -> ValidationReport:
    """Run all rule-based validations and compute a completeness score.

    Args:
        form_data: The extracted form dictionary, matching schema.get_empty_form_template().

    Returns:
        A ValidationReport containing any issues plus a completeness percentage.
    """
    issues: List[ValidationIssue] = []

    id_issue = _validate_id_number(form_data.get("idNumber", ""))
    if id_issue:
        issues.append(id_issue)

    gender_issue = _validate_gender(form_data.get("gender", ""))
    if gender_issue:
        issues.append(gender_issue)

    for phone_field in ("landlinePhone", "mobilePhone"):
        phone_issue = _validate_phone(phone_field, form_data.get(phone_field, ""))
        if phone_issue:
            issues.append(phone_issue)

    for date_field_name in _DATE_FIELDS:
        issues.extend(_validate_date_block(date_field_name, form_data))

    flat_fields = _flatten_leaf_values(form_data)
    filled, total, percentage = _compute_completeness(flat_fields)

    return ValidationReport(
        issues=issues,
        completeness_percent=percentage,
        total_fields=total,
        filled_fields=filled,
    )