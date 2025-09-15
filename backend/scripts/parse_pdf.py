#!/usr/bin/env python3
"""
Script to parse PDF files using the new backend structure.
"""

import sys
import json
import logging
from pathlib import Path

# Add parent directory to path to import from backend modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.pdf_parser import PDFParser
from app.config import settings


def main():
    # Configure logging to match the FastAPI application
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper()),
        format=settings.log_format
    )
    
    # Enable detailed logging for PDF parser
    logging.getLogger('services.pdf_parser').setLevel(logging.INFO)
    
    logger = logging.getLogger(__name__)
    
    if len(sys.argv) != 3:
        print("Usage: python parse_pdf.py <input_pdf> <output_json>")
        sys.exit(1)
    
    input_pdf = sys.argv[1]
    output_json = sys.argv[2]
    
    logger.info(f"Starting PDF parsing: {input_pdf} -> {output_json}")
    
    try:
        # Parse the PDF
        logger.info("Parsing PDF...")
        parser = PDFParser()
        result = parser.process_pdf(input_pdf)
        
        # Log parsing results
        findings_count = sum(len(findings) for findings in result.get('findings', {}).values())
        body_parts = list(result.get('findings', {}).keys())
        logger.info(f"PDF parsed successfully: {findings_count} findings across {len(body_parts)} body parts [{', '.join(body_parts)}]")
        
        # Log additional metadata if available
        if 'patient' in result:
            logger.info(f"Patient: {result['patient'].get('name', 'Unknown')}")
        if 'exam' in result:
            exam_date = result['exam'].get('date', 'Unknown')
            exam_type = result['exam'].get('type', 'Unknown')
            logger.info(f"Exam: {exam_type} on {exam_date}")
        
        # Ensure output directory exists
        output_path = Path(output_json)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save result
        logger.info(f"Saving results to {output_path}")
        with open(output_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        logger.info("PDF parsing completed successfully")
        print(f"✅ Parsed successfully! Output: {output_path}")
        
    except Exception as e:
        logger.error(f"Error parsing PDF: {e}", exc_info=True)
        print(f"❌ Error parsing PDF: {e}")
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
    main()