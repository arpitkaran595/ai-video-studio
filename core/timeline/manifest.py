"""
core.timeline.manifest — Versioned JSON Manifest Serializer & Deserializer

Handles reading, writing, and schema version validation for EditPlan JSON manifests.
Enforces deterministic element ordering on export and comprehensive data validation
on load, with explicit error taxonomy for malformed structures or unsupported schema versions.
"""

import json
from pathlib import Path
from typing import Any, Dict, Optional, Set, Union
from pydantic import ValidationError

from core.timeline.models import EditPlan

CURRENT_SCHEMA_VERSION: str = "1.0.0"
SUPPORTED_MAJOR_VERSIONS: Set[int] = {1}


class ManifestError(Exception):
    """Base exception for all timeline manifest errors."""
    pass


class UnsupportedSchemaVersionError(ManifestError):
    """Raised when a manifest specifies an unsupported schema version."""
    pass


class ManifestValidationError(ManifestError):
    """Raised when manifest JSON syntax is invalid or fails Pydantic schema validation."""
    pass


def edit_plan_to_json(plan: EditPlan, indent: Optional[int] = 2) -> str:
    """
    Serialize an EditPlan to a formatted JSON string with deterministic ordering.

    Args:
        plan: The EditPlan to serialize.
        indent: Optional indentation level (defaults to 2 spaces).

    Returns:
        JSON string representation of the edit plan.
    """
    ordered_plan = plan.with_deterministic_order()
    return ordered_plan.model_dump_json(indent=indent)


def edit_plan_from_json(json_str: str) -> EditPlan:
    """
    Deserialize and validate an EditPlan from a JSON string.

    Args:
        json_str: JSON string containing manifest data.

    Returns:
        Validated EditPlan instance.

    Raises:
        ManifestValidationError: If JSON is malformed or violates schema constraints.
        UnsupportedSchemaVersionError: If the manifest version is incompatible.
    """
    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as exc:
        raise ManifestValidationError(f"Invalid JSON syntax in manifest: {exc}") from exc

    if not isinstance(data, dict):
        raise ManifestValidationError(f"Manifest root must be a JSON object, got {type(data).__name__}")

    version_str = data.get("schema_version")
    if not version_str or not isinstance(version_str, str):
        raise ManifestValidationError("Manifest is missing required string property 'schema_version'")

    try:
        major_version = int(version_str.split(".")[0])
    except (ValueError, IndexError):
        raise UnsupportedSchemaVersionError(
            f"Invalid schema version format: '{version_str}'. Expected semantic version (e.g. '1.0.0')"
        )

    if major_version not in SUPPORTED_MAJOR_VERSIONS:
        raise UnsupportedSchemaVersionError(
            f"Unsupported manifest schema version '{version_str}'. "
            f"Supported major versions: {sorted(list(SUPPORTED_MAJOR_VERSIONS))}"
        )

    try:
        plan = EditPlan.model_validate(data)
    except ValidationError as exc:
        raise ManifestValidationError(f"Manifest failed schema validation: {exc}") from exc

    return plan


def save_edit_plan_manifest(
    plan: EditPlan,
    file_path: Union[str, Path],
    indent: int = 2,
) -> Path:
    """
    Save an EditPlan to a JSON manifest file on disk.

    Args:
        plan: EditPlan to save.
        file_path: Destination file path.
        indent: Formatting indentation.

    Returns:
        Absolute resolved Path of the written manifest file.
    """
    target = Path(file_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    json_content = edit_plan_to_json(plan, indent=indent)
    target.write_text(json_content, encoding="utf-8")

    return target


def load_edit_plan_manifest(file_path: Union[str, Path]) -> EditPlan:
    """
    Load and validate an EditPlan from a JSON manifest file on disk.

    Args:
        file_path: Path to the JSON manifest file.

    Returns:
        Validated EditPlan instance.

    Raises:
        FileNotFoundError: If the target file does not exist.
        ManifestValidationError: If the file content violates schema constraints.
        UnsupportedSchemaVersionError: If the schema version is incompatible.
    """
    target = Path(file_path).resolve()
    if not target.exists() or not target.is_file():
        raise FileNotFoundError(f"Manifest file not found: {target}")

    content = target.read_text(encoding="utf-8")
    return edit_plan_from_json(content)
