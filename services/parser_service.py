"""parser_service: wraps Azure OpenAI (GPT-4o / GPT-4o-mini) for structured field extraction.

Uses the native Azure OpenAI SDK only (no LangChain), and forces strict JSON
output via response_format={"type": "json_object"} so parsing never has to
guess at surrounding prose or markdown fences.
"""

import json
import logging
from typing import Any, Dict

from openai import AzureOpenAI, APIError

from config.settings import load_settings
from models.form_schema import get_empty_form_template

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a precise data-extraction assistant for Israeli National \
Insurance Institute (Bituach Leumi) "Request for Medical Treatment for a Work Injury" \
forms. Forms may be filled in Hebrew, English, or a mix of both, and may contain \
handwritten text transcribed by OCR.

Extract the fields below from the OCR text and return ONLY a single JSON object \
matching this exact structure (same keys, same nesting). If a field is not present \
in the text or cannot be confidently read, set its value to an empty string "" — \
never guess, never invent a value, never use null.

Target JSON structure:
{schema}

Rules:
- Preserve Hebrew text as-is (do not translate values).
- Dates must be split into separate day/month/year strings, each as they appear \
(do not reformat or pad).
- Return valid JSON only. No commentary, no markdown code fences.
"""


def _build_client(settings: load_settings) -> AzureOpenAI:
    """Create an authenticated Azure OpenAI client.

    Args:
        settings: Azure OpenAI credentials (endpoint, key, and API version).

    Returns:
        A ready-to-use AzureOpenAI client.
    """
    return AzureOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_key,
        api_version=settings.azure_openai_api_version,
    )


class ParserServiceError(Exception):
    """Raised when the LLM call fails or returns unparsable JSON."""


def _build_prompt_messages(ocr_text: str) -> list[dict[str, str]]:
    """Construct the chat messages sent to the LLM.

    Args:
        ocr_text: Raw OCR text extracted from the form.

    Returns:
        A list of chat messages in Azure OpenAI's expected format.
    """
    schema_json = json.dumps(get_empty_form_template(), ensure_ascii=False, indent=2)
    system_prompt = _SYSTEM_PROMPT.format(schema=schema_json)
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"OCR text extracted from the form:\n\n{ocr_text}"},
    ]


def extract_fields_from_text(ocr_text: str, settings: load_settings) -> Dict[str, Any]:
    """Send OCR text to Azure OpenAI and parse the returned JSON into a dict.

    Args:
        ocr_text: Raw OCR text extracted from the form.
        settings: Azure OpenAI credentials (endpoint, key, API version, deployment).

    Returns:
        A dictionary matching the target form schema. Falls back to an empty
        template (all fields "") merged with whatever could be parsed if the
        model's response is only partially valid.

    Raises:
        ParserServiceError: If the Azure OpenAI call itself fails.
    """
    if not ocr_text.strip():
        raise ParserServiceError("Cannot extract fields from empty OCR text.")

    client = _build_client(settings)
    messages = _build_prompt_messages(ocr_text)

    try:
        response = client.chat.completions.create(
            model=settings.azure_openai_deployment,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0,
        )
    except APIError as error:
        logger.exception("Azure OpenAI request failed.")
        raise ParserServiceError(f"Azure OpenAI request failed: {error}") from error

    raw_content = response.choices[0].message.content or "{}"
    return _parse_and_merge_with_template(raw_content)


def _parse_and_merge_with_template(raw_json_text: str) -> Dict[str, Any]:
    """Parse the model's JSON response and merge it onto the empty template.

    Merging onto the template guarantees every expected key is present in the
    output even if the model omitted some, satisfying requirement #5
    (empty string for any field not present or not extractable).

    Args:
        raw_json_text: The raw JSON string returned by the model.

    Returns:
        A complete dictionary matching the target schema.
    """
    template = get_empty_form_template()
    try:
        parsed = json.loads(raw_json_text)
    except json.JSONDecodeError:
        logger.warning("LLM response was not valid JSON; returning empty template.")
        return template

    return _deep_merge_dicts(template, parsed)


def _deep_merge_dicts(template: Dict[str, Any], parsed: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively overlay parsed values onto a template, keeping template shape.

    Args:
        template: The schema template with default empty-string values.
        parsed: The (possibly incomplete or malformed) parsed model output.

    Returns:
        A new dictionary with the template's structure and parsed's values
        wherever they are present and of a compatible type.
    """
    merged: Dict[str, Any] = {}
    for key, template_value in template.items():
        parsed_value = parsed.get(key) if isinstance(parsed, dict) else None
        if isinstance(template_value, dict):
            merged[key] = _deep_merge_dicts(
                template_value, parsed_value if isinstance(parsed_value, dict) else {}
            )
        else:
            merged[key] = parsed_value if isinstance(parsed_value, str) else template_value
    return merged