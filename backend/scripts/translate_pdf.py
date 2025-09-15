#!/usr/bin/env python3
"""
Script to parse and translate PDF files using the new backend structure.
"""

import sys
import json
import logging
import asyncio
from pathlib import Path

# Add parent directory to path to import from backend modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.pdf_parser import PDFParser
from services.llm.translation import TranslationService
from services.llm.impression import ImpressionService
from app.config import settings


async def main():
    # Configure logging to match the FastAPI application
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper()),
        format=settings.log_format
    )
    
    # Enable detailed logging for LLM services
    logging.getLogger('services.llm.translation').setLevel(logging.INFO)
    logging.getLogger('services.llm.impression').setLevel(logging.INFO)
    logging.getLogger('services.llm.service').setLevel(logging.INFO)
    
    logger = logging.getLogger(__name__)
    
    if len(sys.argv) != 3:
        print("Usage: python translate_pdf.py <input_pdf> <output_json>")
        sys.exit(1)
    
    input_pdf = sys.argv[1]
    output_json = sys.argv[2]
    
    logger.info(f"Starting PDF translation: {input_pdf} -> {output_json}")
    
    try:
        # Parse the PDF
        logger.info("Parsing PDF...")
        parser = PDFParser()
        result = parser.process_pdf(input_pdf)
        logger.info(f"PDF parsed successfully: {len(result.get('findings', {}))} body parts found")
        
        # Translate findings
        logger.info("Starting translation...")
        translation_service = TranslationService()
        translation_result = await translation_service.translate_findings(result['findings'])
        
        # Add translation results
        if translation_result.success:
            result['translated_findings'] = {
                k: [f.__dict__ for f in v] 
                for k, v in translation_result.translated_findings.items()
            }
            if '_metadata' not in result:
                result['_metadata'] = {}
            result['_metadata']['llm_provider'] = translation_result.provider_used
            logger.info("Translation completed successfully")
        else:
            logger.error(f"Translation failed: {translation_result.error_message}")
        
        # Analyze impressions
        if 'impressions' in result and result['impressions']:
            logger.info("Starting impression analysis...")
            impression_service = ImpressionService()
            impression_result = await impression_service.analyze_impressions(result['impressions'])
            
            # Add impression analysis results
            if impression_result.success:
                result['enhanced_impressions'] = [
                    imp.__dict__ for imp in impression_result.enhanced_impressions
                ]
                result['impression_analysis'] = impression_result.analysis_summary
                
                # Update metadata
                if '_metadata' not in result:
                    result['_metadata'] = {}
                result['_metadata']['impression_analysis_provider'] = impression_result.provider_used
                
                logger.info("Impression analysis completed successfully")
            else:
                logger.error(f"Impression analysis failed: {impression_result.error_message}")
        else:
            logger.info("No impressions found to analyze")
        
        # Ensure output directory exists
        output_path = Path(output_json)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save result
        logger.info(f"Saving results to {output_path}")
        with open(output_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        print(f"✅ Parsed and translated! Output: {output_path}")
        
        if translation_result.success:
            print(f"🤖 LLM Provider: {translation_result.provider_used}")
        else:
            print(f"⚠️  Translation failed: {translation_result.error_message}")
        
        # Print impression analysis summary if available
        if 'impressions' in result and result['impressions']:
            if 'impression_analysis' in result:
                analysis = result['impression_analysis']
                print(f"🔍 Impression Analysis: {analysis.get('follow_up_required', 0)} require follow-up, " +
                      f"{analysis.get('critical_findings', 0)} critical findings, " +
                      f"urgency: {analysis.get('highest_urgency', 'unknown')}")
            else:
                print("⚠️  Impression analysis failed or unavailable")
        
    except Exception as e:
        logger.error(f"Error processing PDF: {e}", exc_info=True)
        print(f"❌ Error processing PDF: {e}")
        print(f"📁 Input file: {input_pdf}")
        print(f"📁 Output file: {output_json}")
        print("\n🔍 Debug information:")
        print(f"   - File exists: {Path(input_pdf).exists()}")
        print(f"   - File readable: {Path(input_pdf).is_file()}")
        print(f"   - Working directory: {Path.cwd()}")
        import traceback
        print("\n📋 Full traceback:")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())