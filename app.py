"""Streamlit UI: upload a Bituach Leumi form (PDF/JPG), run OCR + LLM extraction,
and display the resulting JSON plus a completeness/validation report.

Run with: streamlit run app.py
"""

import json
import logging

import streamlit as st

from config.settings import ConfigurationError, load_settings
from services.validation_service import ValidationReport, validate_extracted_form
from services.parser_service import ParserServiceError, extract_fields_from_text
from services.ocr_service import OcrExtractionError, extract_text_from_document

logging.basicConfig(level=logging.INFO)
logging.getLogger("azure").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

st.set_page_config(page_title="Bituach Leumi Form Extractor", 
                   page_icon="📄",
                   layout="wide")


def _render_validation_report(report: ValidationReport) -> None:
    """Render the completeness score and any validation issues in the sidebar.

    Args:
        report: The validation report produced by field_validator.
    """
    st.subheader("Validation report")
    st.metric(
        label="Completeness",
        value=f"{report.completeness_percent}%",
        help=f"{report.filled_fields} of {report.total_fields} fields extracted.",
    )

    if report.is_valid:
        st.success("All extracted fields passed format validation.")
    else:
        st.warning(f"{len(report.issues)} field(s) failed validation:")
        for issue in report.issues:
            st.write(f"- **{issue.field_path}**: {issue.message}")


def _run_extraction_pipeline(file_bytes: bytes) -> None:
    """Run OCR -> LLM extraction -> validation, updating the UI at each step.

    Args:
        file_bytes: Raw bytes of the uploaded file.
    """
    settings = load_settings()

    progress_bar = st.progress(0, text="Starting...")

    progress_bar.progress(10, text="Reading your document...")
    ocr_text = extract_text_from_document(file_bytes, settings)
    progress_bar.progress(50, text="Reading your document... done")

    progress_bar.progress(55, text="Extracting information...")
    extracted_form = extract_fields_from_text(ocr_text, settings)
    progress_bar.progress(85, text="Extracting information... done")

    progress_bar.progress(90, text="Verifying results...")
    validation_report = validate_extracted_form(extracted_form)
    progress_bar.progress(100, text="Done")
    progress_bar.empty()

    left_column, right_column = st.columns([2, 1])
    with left_column:
        st.subheader("Extracted JSON")
        st.json(extracted_form)
        st.download_button(
            label="Download JSON",
            data=json.dumps(extracted_form, ensure_ascii=False, indent=2),
            file_name="extracted_form.json",
            mime="application/json",
        )
    with right_column:
        _render_validation_report(validation_report)

    with st.expander("Show raw OCR text"):
        st.text(ocr_text)


def main() -> None:
    """Entry point for the Streamlit app."""
    st.title("National Insurance Institute (ביטוח לאומי) Form Extractor")
    st.caption("Upload a scanned work-injury form (PDF or JPG) in Hebrew or English.")

    uploaded_file = st.file_uploader("Upload form", type=["pdf", "jpg", "jpeg", "png"])
    if uploaded_file is None:
        st.info("Upload a file to begin.")
        return

    if st.button("Extract fields", type="primary"):
        try:
            _run_extraction_pipeline(uploaded_file.getvalue())
        except ConfigurationError as error:
            st.error(f"Configuration error: {error}")
        except OcrExtractionError as error:
            st.error(f"OCR failed: {error}")
        except ParserServiceError as error:
            st.error(f"Field extraction failed: {error}")
        except Exception:  # noqa: BLE001 - surface unexpected errors to the user safely
            logger.exception("Unexpected error during extraction pipeline.")
            st.error("An unexpected error occurred. Check the logs for details.")


if __name__ == "__main__":
    main()