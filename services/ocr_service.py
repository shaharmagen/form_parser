"""ocr_service: wraps Azure Document Intelligence (layout model) for OCR.

Document Intelligence's prebuilt-layout model reads mixed Hebrew/English
documents without any language flag, and returns text with reading order
mostly preserved, which is what the LLM extraction step relies on.
"""

import logging
from pathlib import Path

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError

from config.settings import Settings

logger = logging.getLogger(__name__)


class OcrExtractionError(Exception):
    """Raised when OCR fails or returns no usable text."""


def _build_client(settings: Settings) -> DocumentIntelligenceClient:
    """Create an authenticated Document Intelligence client.

    Args:
        settings: Application settings holding endpoint and key.

    Returns:
        A ready-to-use DocumentIntelligenceClient.
    """
    return DocumentIntelligenceClient(
        endpoint=settings.doc_intelligence_endpoint,
        credential=AzureKeyCredential(settings.doc_intelligence_key),
    )


def extract_text_from_document(file_bytes: bytes, settings: Settings) -> str:
    """Run OCR on a PDF/JPG file and return its plain-text content.

    Args:
        file_bytes: Raw bytes of the uploaded PDF or image file.
        settings: Application settings holding Azure credentials.

    Returns:
        The concatenated OCR text extracted from the document.

    Raises:
        OcrExtractionError: If the Azure call fails or returns empty content.
    """
    if not file_bytes:
        raise OcrExtractionError("No file content was provided for OCR.")

    client = _build_client(settings)
    try:
        poller = client.begin_analyze_document(
            model_id="prebuilt-layout",
            body=AnalyzeDocumentRequest(bytes_source=file_bytes),
        )
        result = poller.result()
    except HttpResponseError as error:
        logger.exception("Azure Document Intelligence request failed.")
        raise OcrExtractionError(f"Document Intelligence request failed: {error.message}") from error

    extracted_text = (result.content or "").strip()
    if not extracted_text:
        raise OcrExtractionError("OCR completed but returned no text content.")

    logger.info("OCR extracted %d characters of text.", len(extracted_text))
    return extracted_text


def read_uploaded_file_bytes(file_path: Path) -> bytes:
    """Read a local file's bytes from disk.

    Args:
        file_path: Path to the uploaded file on disk.

    Returns:
        Raw file bytes.

    Raises:
        OcrExtractionError: If the file cannot be read.
    """
    try:
        return file_path.read_bytes()
    except OSError as error:
        raise OcrExtractionError(f"Could not read file '{file_path}': {error}") from error