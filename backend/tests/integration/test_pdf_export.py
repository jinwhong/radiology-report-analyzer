#!/usr/bin/env python3
"""
Test script for the patient-friendly PDF export feature.
Run this to test the PDF generation functionality without a full server setup.
"""

import asyncio
import json
import sys
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from services.pdf_generator import generate_patient_friendly_pdf


# Sample enhanced report data for testing
SAMPLE_REPORT_DATA = {
    "patient": {
        "name": "John Doe",
        "dob": "1970-01-01",
        "mrn": "123456"
    },
    "exam": {
        "date": "2024-01-15",
        "type": "MRI Brain with and without contrast",
        "location": "Main Hospital Radiology"
    },
    "clinical_info": {
        "reason": "Patient reports persistent headaches for the past 3 weeks",
        "history": "No prior imaging, no significant medical history"
    },
    "translated_findings": {
        "brain": [
            {
                "original_description": "No acute intracranial abnormality identified",
                "patient_friendly_description": "Your brain scan looks normal with no signs of stroke, bleeding, or other urgent problems",
                "key_points": [
                    "No signs of stroke or brain attack",
                    "No bleeding in the brain",
                    "No tumors or masses found",
                    "Brain tissue appears healthy"
                ],
                "severity_explanation": "This is a reassuring finding that indicates no serious brain problems were detected",
                "confidence": 0.95,
                "provider_used": "openai"
            }
        ],
        "ventricles": [
            {
                "original_description": "Ventricular system is normal in size and configuration",
                "patient_friendly_description": "The fluid-filled spaces in your brain are normal in size and shape",
                "key_points": [
                    "Brain fluid spaces are the right size",
                    "No signs of excess fluid buildup",
                    "Normal brain pressure indicated"
                ],
                "severity_explanation": "Normal ventricles suggest healthy brain fluid circulation",
                "confidence": 0.92,
                "provider_used": "openai"
            }
        ]
    },
    "enhanced_impressions": [
        {
            "original_text": "No acute intracranial abnormality",
            "enhanced_text": "Your brain MRI shows no signs of stroke, bleeding, tumors, or other serious problems. This is reassuring news.",
            "requires_follow_up": False,
            "urgency_level": "low",
            "follow_up_timeframe": None,
            "follow_up_type": None,
            "key_findings": ["Normal brain scan"],
            "recommendations": [
                "Continue working with your doctor to address your headaches",
                "Consider other causes of headaches like stress, tension, or sleep issues"
            ]
        }
    ],
    "_metadata": {
        "report_id": "test-123",
        "upload_timestamp": "2024-01-15T10:30:00",
        "original_filename": "test_brain_mri.pdf"
    }
}

# Sample report with concerning findings for testing
SAMPLE_CONCERNING_REPORT = {
    "patient": {
        "name": "Jane Smith",
        "dob": "1985-05-15",
        "mrn": "789012"
    },
    "exam": {
        "date": "2024-01-20",
        "type": "CT Chest with contrast",
        "location": "Main Hospital Radiology"
    },
    "clinical_info": {
        "reason": "Persistent cough and shortness of breath",
        "history": "Smoking history, recent weight loss"
    },
    "translated_findings": {
        "lungs": [
            {
                "original_description": "4mm nodule in the right upper lobe",
                "patient_friendly_description": "A small spot was found in the upper part of your right lung",
                "key_points": [
                    "The spot is 4 millimeters in size (about the size of a pencil eraser)",
                    "It's located in the upper right lung",
                    "Small lung spots are common and often not cancerous"
                ],
                "severity_explanation": "While small spots can be concerning, many are not cancerous. Follow-up is needed to monitor for changes",
                "confidence": 0.88,
                "provider_used": "openai"
            }
        ]
    },
    "enhanced_impressions": [
        {
            "original_text": "Small pulmonary nodule, recommend follow-up CT in 3-6 months",
            "enhanced_text": "A small spot was found in your lung that needs to be watched. Many of these spots are not cancerous, but we need to check it again with another scan to make sure it's not growing.",
            "requires_follow_up": True,
            "urgency_level": "medium",
            "follow_up_timeframe": "3-6 months",
            "follow_up_type": "Follow-up CT scan",
            "key_findings": ["4mm pulmonary nodule"],
            "recommendations": [
                "Schedule follow-up CT scan in 3-6 months",
                "Discuss smoking cessation if applicable",
                "Contact your doctor if you develop new symptoms"
            ]
        }
    ],
    "_metadata": {
        "report_id": "test-456",
        "upload_timestamp": "2024-01-20T14:15:00",
        "original_filename": "test_chest_ct.pdf"
    }
}


async def test_pdf_generation():
    """Test PDF generation with sample data"""
    print("🧪 Testing Patient-Friendly PDF Export Feature (WITH NEW OPTIONS)")
    print("=" * 50)
    
    # Test 1: Normal findings report
    print("\n📄 Test 1: Generating PDF for normal brain MRI...")
    try:
        pdf_bytes = await generate_patient_friendly_pdf(SAMPLE_REPORT_DATA)
        
        # Save to file
        output_path = Path("test_normal_brain_report.pdf")
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)
        
        print(f"✅ Successfully generated PDF: {output_path}")
        print(f"   File size: {len(pdf_bytes):,} bytes")
        print(f"   Contains translations: {'translated_findings' in SAMPLE_REPORT_DATA}")
        print(f"   Contains enhanced impressions: {'enhanced_impressions' in SAMPLE_REPORT_DATA}")
        
    except Exception as e:
        print(f"❌ Failed to generate normal report PDF: {e}")
    
    # Test 2: Concerning findings report
    print("\n📄 Test 2: Generating PDF for concerning chest CT...")
    try:
        pdf_bytes = await generate_patient_friendly_pdf(SAMPLE_CONCERNING_REPORT)
        
        # Save to file
        output_path = Path("test_concerning_chest_report.pdf")
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)
        
        print(f"✅ Successfully generated PDF: {output_path}")
        print(f"   File size: {len(pdf_bytes):,} bytes")
        print(f"   Requires follow-up: {any(imp.get('requires_follow_up', False) for imp in SAMPLE_CONCERNING_REPORT['enhanced_impressions'])}")
        
    except Exception as e:
        print(f"❌ Failed to generate concerning report PDF: {e}")
    
    # Test 3: Report without translations
    print("\n📄 Test 3: Generating PDF without translations...")
    try:
        basic_report = {
            **SAMPLE_REPORT_DATA,
            "translated_findings": {},
            "enhanced_impressions": []
        }
        
        pdf_bytes = await generate_patient_friendly_pdf(basic_report)
        
        # Save to file
        output_path = Path("test_basic_report.pdf")
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)
        
        print(f"✅ Successfully generated basic PDF: {output_path}")
        print(f"   File size: {len(pdf_bytes):,} bytes")
        print("   Note: This PDF shows what happens when no translations are available")
        
    except Exception as e:
        print(f"❌ Failed to generate basic report PDF: {e}")
    
    # Test 4: Anonymized report
    print("\n📄 Test 4: Generating anonymized PDF...")
    try:
        pdf_bytes = await generate_patient_friendly_pdf(
            SAMPLE_REPORT_DATA,
            anonymize=True,
            include_original=False
        )
        
        # Save to file
        output_path = Path("test_anonymized_report.pdf")
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)
        
        print(f"✅ Successfully generated anonymized PDF: {output_path}")
        print(f"   File size: {len(pdf_bytes):,} bytes")
        print("   Patient info: Anonymized")
        
    except Exception as e:
        print(f"❌ Failed to generate anonymized report PDF: {e}")
    
    # Test 5: Report with original text
    print("\n📄 Test 5: Generating PDF with original medical text...")
    try:
        pdf_bytes = await generate_patient_friendly_pdf(
            SAMPLE_REPORT_DATA,
            anonymize=False,
            include_original=True
        )
        
        # Save to file
        output_path = Path("test_with_original_text.pdf")
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)
        
        print(f"✅ Successfully generated PDF with original text: {output_path}")
        print(f"   File size: {len(pdf_bytes):,} bytes")
        print("   Includes: Original medical terminology alongside translations")
        
    except Exception as e:
        print(f"❌ Failed to generate report with original text: {e}")
    
    # Test 6: Anonymized report with original text
    print("\n📄 Test 6: Generating anonymized PDF with original text...")
    try:
        pdf_bytes = await generate_patient_friendly_pdf(
            SAMPLE_CONCERNING_REPORT,
            anonymize=True,
            include_original=True
        )
        
        # Save to file
        output_path = Path("test_anonymized_with_original.pdf")
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)
        
        print(f"✅ Successfully generated anonymized PDF with original: {output_path}")
        print(f"   File size: {len(pdf_bytes):,} bytes")
        print("   Patient info: Anonymized")
        print("   Includes: Original medical text")
        
    except Exception as e:
        print(f"❌ Failed to generate anonymized report with original: {e}")
    
    print("\n🎉 PDF Export Testing Complete!")
    print("=" * 50)
    print("📁 Generated test PDFs:")
    print("   • test_normal_brain_report.pdf - Normal brain MRI with reassuring findings")
    print("   • test_concerning_chest_report.pdf - Chest CT with nodule requiring follow-up")
    print("   • test_basic_report.pdf - Report without LLM translations")
    print("   • test_anonymized_report.pdf - Anonymized patient information")
    print("   • test_with_original_text.pdf - Includes original medical text")
    print("   • test_anonymized_with_original.pdf - Both anonymized AND original text")
    print("\n💡 Open these PDFs to review the patient-friendly format and new options.")


if __name__ == "__main__":
    asyncio.run(test_pdf_generation())