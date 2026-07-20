"""form_schema: single source of truth for the National Insurance Institute (Bituach Leumi) form schema.

This module defines the expected output structure. It is used to:
1. Build the empty/default JSON template returned when extraction fails.
2. Instruct the LLM about the exact shape of JSON it must return.
3. Drive the field validator, which walks this same structure.
"""

from typing import Any, Dict


def get_empty_form_template() -> Dict[str, Any]:
    """Return a fresh copy of the target JSON schema with all values set to empty strings.

    Returns:
        A nested dictionary matching the assignment's desired output format,
        with every leaf value initialized to an empty string.
    """
    return {
        "lastName": "",
        "firstName": "",
        "idNumber": "",
        "gender": "",
        "dateOfBirth": {"day": "", "month": "", "year": ""},
        "address": {
            "street": "",
            "houseNumber": "",
            "entrance": "",
            "apartment": "",
            "city": "",
            "postalCode": "",
            "poBox": "",
        },
        "landlinePhone": "",
        "mobilePhone": "",
        "jobType": "",
        "dateOfInjury": {"day": "", "month": "", "year": ""},
        "timeOfInjury": "",
        "accidentLocation": "",
        "accidentAddress": "",
        "accidentDescription": "",
        "injuredBodyPart": "",
        "signature": "",
        "formFillingDate": {"day": "", "month": "", "year": ""},
        "formReceiptDateAtClinic": {"day": "", "month": "", "year": ""},
        "medicalInstitutionFields": {
            "healthFundMember": "",
            "natureOfAccident": "",
            "medicalDiagnoses": "",
        },
    }