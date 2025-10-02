from services.llm.translation import TranslationService
from api.schemas import TranslatedFinding


def _make_finding(key_points):
    return TranslatedFinding(
        original_description="",
        patient_friendly_description="",
        key_points=key_points,
    )


def test_entity_translation_review_adds_parenthetical_translation():
    service = TranslationService()
    finding = _make_finding([
        "The report notes a Hepatic cyst and kidney mass requiring attention."
    ])

    translated_findings = {"abdomen": [finding]}
    entity_translations = {
        "Hepatic cyst": "fluid-filled liver sac",
        "kidney mass": "kidney growth",
    }

    service._apply_entity_translation_review(translated_findings, entity_translations)

    updated_point = translated_findings["abdomen"][0].key_points[0]
    assert "Hepatic cyst (fluid-filled liver sac)" in updated_point
    assert "kidney mass (kidney growth)" in updated_point


def test_entity_translation_review_preserves_existing_parenthetical_translation():
    service = TranslationService()
    finding = _make_finding([
        "Hepatic cyst (fluid-filled liver sac) is stable without changes."
    ])

    translated_findings = {"abdomen": [finding]}
    entity_translations = {"Hepatic cyst": "fluid-filled liver sac"}

    service._apply_entity_translation_review(translated_findings, entity_translations)

    assert translated_findings["abdomen"][0].key_points[0] == "Hepatic cyst (fluid-filled liver sac) is stable without changes."


def test_entity_translation_review_handles_absent_translations():
    service = TranslationService()
    finding = _make_finding([
        "No abnormalities detected."
    ])

    translated_findings = {"general": [finding]}
    entity_translations = {"Hepatic cyst": "fluid-filled liver sac"}

    service._apply_entity_translation_review(translated_findings, entity_translations)

    assert translated_findings["general"][0].key_points[0] == "No abnormalities detected."
