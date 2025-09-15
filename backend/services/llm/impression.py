import json
import logging
import time
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

from services.llm.service import llm_service
from services.llm.cost_calculator import calculate_cost, format_cost_summary, estimate_prompt_tokens
from services.llm.prompts import get_prompt
from api.schemas import EnhancedImpression


logger = logging.getLogger(__name__)


@dataclass
class ImpressionAnalysisResult:
    """Result of impression analysis process"""
    success: bool
    enhanced_impressions: List[EnhancedImpression]
    analysis_summary: Dict[str, Any]
    provider_used: str
    error_message: Optional[str] = None


class ImpressionService:
    """Service for analyzing impressions and determining follow-up requirements"""
    
    def __init__(self):
        pass
    
    def get_analysis_prompt(self) -> str:
        """Get the prompt for impression analysis"""
        return get_prompt("impression", "analysis")
    
    async def analyze_impressions(
        self, 
        impressions: List[Dict[str, Any]]
    ) -> ImpressionAnalysisResult:
        """Analyze impressions for follow-up requirements and urgency"""
        
        start_time = time.time()
        
        logger.info(f"Starting impression analysis: {len(impressions)} impressions")
        
        if not llm_service.is_configured():
            logger.warning("Impression analysis failed: No LLM service configured")
            return ImpressionAnalysisResult(
                success=False,
                enhanced_impressions=[],
                analysis_summary={},
                provider_used="none",
                error_message="No LLM service configured"
            )
        
        if not impressions:
            logger.info("No impressions to analyze, returning empty result")
            return ImpressionAnalysisResult(
                success=True,
                enhanced_impressions=[],
                analysis_summary={
                    "total_impressions": 0,
                    "follow_up_required": 0,
                    "critical_findings": 0,
                    "highest_urgency": "low",
                    "immediate_action_needed": False
                },
                provider_used="none"
            )
        
        try:
            # Format impressions for analysis
            impression_texts = [
                {"text": imp.get("text", "")} for imp in impressions
            ]
            
            prompt = self.get_analysis_prompt() + "\n" + json.dumps(impression_texts, indent=2)
            
            # Log prompt details
            estimated_tokens = estimate_prompt_tokens(prompt)
            logger.info(
                f"Impression analysis prompt: 'analysis_prompt' template, "
                f"~{estimated_tokens:,} estimated input tokens, "
                f"input: {json.dumps(impression_texts, separators=(',', ':'))[0:100]}..."
            )
            
            response = await llm_service.generate(prompt)
            
            # Calculate and log cost information
            if response.tokens_used:
                cost_info = calculate_cost(
                    provider=response.provider,
                    model=response.model,
                    total_tokens=response.tokens_used
                )
                cost_summary = format_cost_summary(cost_info)
                logger.info(f"Impression analysis completed: {cost_summary}")
            else:
                logger.info(f"Impression analysis completed using {response.provider}/{response.model}")
            
            # Parse response
            try:
                result_data = json.loads(response.content)
                
                enhanced_impressions = []
                for imp_data in result_data["enhanced_impressions"]:
                    enhanced_impression = EnhancedImpression(
                        original_text=imp_data["original_text"],
                        enhanced_text=imp_data["enhanced_text"],
                        requires_follow_up=imp_data["requires_follow_up"],
                        urgency_level=imp_data["urgency_level"],
                        follow_up_timeframe=imp_data.get("follow_up_timeframe"),
                        follow_up_type=imp_data.get("follow_up_type"),
                        key_findings=imp_data["key_findings"],
                        recommendations=imp_data["recommendations"]
                    )
                    enhanced_impressions.append(enhanced_impression)
                
                analysis_summary = result_data["analysis_summary"]
                
                duration = time.time() - start_time
                
                # Log analysis results summary
                follow_up_count = analysis_summary.get("follow_up_required", 0)
                critical_count = analysis_summary.get("critical_findings", 0)
                highest_urgency = analysis_summary.get("highest_urgency", "low")
                
                logger.info(
                    f"Impression analysis completed successfully in {duration:.2f}s: "
                    f"{len(enhanced_impressions)} impressions analyzed, "
                    f"{follow_up_count} require follow-up, "
                    f"{critical_count} critical findings, "
                    f"highest urgency: {highest_urgency}"
                )
                
                return ImpressionAnalysisResult(
                    success=True,
                    enhanced_impressions=enhanced_impressions,
                    analysis_summary=analysis_summary,
                    provider_used=response.provider
                )
                
            except (json.JSONDecodeError, KeyError) as e:
                duration = time.time() - start_time
                logger.error(f"Failed to parse impression analysis response after {duration:.2f}s: {e}")
                logger.debug(f"Raw response content: {response.content[:500]}...")
                
                # Create fallback analysis
                enhanced_impressions = []
                for imp in impressions:
                    enhanced_impression = EnhancedImpression(
                        original_text=imp.get("text", ""),
                        enhanced_text=imp.get("text", ""),
                        requires_follow_up=imp.get("requires_follow_up", False),
                        urgency_level="medium",
                        follow_up_timeframe=None,
                        follow_up_type=None,
                        key_findings=["Analysis not available"],
                        recommendations=["Consult with healthcare provider"]
                    )
                    enhanced_impressions.append(enhanced_impression)
                
                return ImpressionAnalysisResult(
                    success=False,
                    enhanced_impressions=enhanced_impressions,
                    analysis_summary={
                        "total_impressions": len(impressions),
                        "follow_up_required": sum(1 for imp in impressions if imp.get("requires_follow_up", False)),
                        "critical_findings": 0,
                        "highest_urgency": "medium",
                        "immediate_action_needed": False,
                        "error": "Failed to parse analysis"
                    },
                    provider_used=response.provider,
                    error_message=f"Failed to parse response: {str(e)}"
                )
                
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Impression analysis failed after {duration:.2f}s: {e}", exc_info=True)
            return ImpressionAnalysisResult(
                success=False,
                enhanced_impressions=[],
                analysis_summary={},
                provider_used="error",
                error_message=str(e)
            )