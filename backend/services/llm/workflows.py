"""Reusable workflow functions for LLM-related operations."""

import logging
from datetime import datetime
from typing import Any, Dict, Optional

from app.config import settings
from api.schemas import TranslationRequest, TranslationResponse
from core.exceptions import FileNotFoundError, LLMServiceError
from core.logging_utils import ContextLogger
from services.llm.translation import TranslationService

logger = ContextLogger(logging.getLogger(__name__))


def _resolve_difficulty_threshold(request: TranslationRequest) -> int:
    return request.difficulty_threshold or settings.entity_difficulty_threshold


async def translate_report_workflow(
    *,
    report_id: str,
    request: TranslationRequest,
    report: Optional[Dict[str, Any]],
    translation_service: TranslationService,
) -> Dict[str, Any]:
    """Run the translation workflow without performing any persistence."""

    difficulty_threshold = _resolve_difficulty_threshold(request)

    logger.info(
        "Translation workflow started",
        report_id=report_id,
        difficulty_threshold=difficulty_threshold,
        custom_threshold=request.difficulty_threshold is not None,
    )

    if not report:
        logger.warning(
            "Translation workflow aborted - report not found",
            report_id=report_id,
        )
        raise FileNotFoundError(f"Report not found: {report_id}")

    if "translated_findings" in report:
        logger.info(
            "Returning cached translation",
            report_id=report_id,
            provider_used=report.get("_metadata", {}).get("llm_provider", "unknown"),
        )

        response = TranslationResponse(
            success=True,
            translated_findings=report["translated_findings"],
            provider_used=report.get("_metadata", {}).get("llm_provider", "unknown"),
            from_cache=True,
            translation_metadata={
                "cached": True,
                "timestamp": report.get("_metadata", {}).get("translation_timestamp"),
            },
            entity_translations=report.get("entity_translations", {}),
            difficulty_threshold_used=report.get("_metadata", {}).get(
                "difficulty_threshold", difficulty_threshold
            ),
        )

        return {
            "response": response.model_dump(mode="json"),
            "extracted_entities": report.get("extracted_entities"),
        }

    findings = report.get("findings") or {}
    if not findings:
        logger.error(
            "Translation workflow failed - report has no findings",
            report_id=report_id,
        )
        raise LLMServiceError("Report does not contain findings to translate")

    try:
        logger.info(
            "Invoking translation service",
            report_id=report_id,
            provider_hint=settings.default_llm_provider,
        )

        result = await translation_service.translate_findings(findings)

        if not result.success:
            message = result.error_message or "Unknown translation failure"
            logger.error(
                "Translation service reported failure",
                report_id=report_id,
                error=message,
            )
            raise LLMServiceError(message)

        translated_findings_dict = {
            region: [
                finding.model_dump() if hasattr(finding, "model_dump")
                else finding.dict() if hasattr(finding, "dict")
                else finding
                for finding in translations
            ]
            for region, translations in result.translated_findings.items()
        }

        entity_translations = getattr(result, "entity_translations", {}) or {}
        extracted_entities = getattr(result, "extracted_entities", None)

        response = TranslationResponse(
            success=True,
            translated_findings=result.translated_findings,
            provider_used=result.provider_used,
            from_cache=False,
            translation_metadata={
                "cached": False,
                "timestamp": datetime.now().isoformat(),
            },
            entity_translations=entity_translations,
            difficulty_threshold_used=difficulty_threshold,
        )

        logger.info(
            "Translation workflow completed",
            report_id=report_id,
            response_entity_count=len(response.entity_translations),
            response_success=response.success,
        )

        return {
            "response": response.model_dump(mode="json"),
            "translated_findings_dict": translated_findings_dict,
            "entity_translations": entity_translations,
            "extracted_entities": extracted_entities,
            "difficulty_threshold": difficulty_threshold,
            "provider_used": result.provider_used,
        }

    except Exception as exc:
        logger.error(
            "Translation workflow failed",
            exc_info=True,
            report_id=report_id,
            error_type=type(exc).__name__,
            error_message=str(exc),
        )
        raise LLMServiceError(f"Translation failed: {str(exc)}") from exc



