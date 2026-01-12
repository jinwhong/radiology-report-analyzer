"""
Base Template Module

Shared utilities, CSS constants, and helper functions for all PDF templates.
"""

from typing import Dict, Any, Optional, List
from enum import Enum
from datetime import datetime
from abc import ABC, abstractmethod
import weasyprint
from jinja2 import Template


class TemplateStyle(str, Enum):
    """Available template styles"""
    SANCTUARY = "sanctuary"
    CLARITY = "clarity"
    CHRONICLE = "chronicle"


class FindingStatus(str, Enum):
    """Finding urgency/status levels"""
    NORMAL = "normal"
    MINOR = "minor"
    ATTENTION = "attention"
    URGENT = "urgent"


class BaseTemplate(ABC):
    """Abstract base class for PDF templates"""

    # Sample data for testing
    SAMPLE_REPORT_DATA = {
        "patient": {
            "name": "Amanda Rose Gearhart",
            "dob": "1985-03-15",
            "id": "MRN-2024-001",
            "sex": "Female"
        },
        "exam": {
            "date": "2024-10-08",
            "description": "Whole Body MRI with Contrast",
            "order_number": "WB-2024-1008",
            "referring_physician": "Dr. Sarah Chen",
            "signed_by": "Dr. Michael Roberts, MD, FACR",
            "report_date": "2024-10-09"
        },
        "findings": {
            "brain": [
                {"description": "Normal brain parenchyma. No mass, hemorrhage, or acute infarct.", "sub_region": "Parenchyma"},
                {"description": "Ventricles normal in size and configuration.", "sub_region": "Ventricles"},
                {"description": "No abnormal enhancement.", "sub_region": "Enhancement"}
            ],
            "spine": [
                {"description": "Mild degenerative changes at L4-L5 with disc bulge. No spinal cord compression.", "sub_region": "Lumbar"},
                {"description": "Cervical and thoracic spine unremarkable.", "sub_region": "Cervical/Thoracic"}
            ],
            "chest": [
                {"description": "Lungs are clear bilaterally. No masses, nodules, or infiltrates.", "sub_region": "Lungs"},
                {"description": "Heart size is normal. No pericardial effusion.", "sub_region": "Heart"},
                {"description": "No pleural effusion or pneumothorax.", "sub_region": "Pleura"}
            ],
            "liver": [
                {"description": "Liver is normal in size and signal intensity. No focal lesions identified.", "sub_region": "Parenchyma"},
                {"description": "Biliary system is unremarkable.", "sub_region": "Biliary"}
            ],
            "kidneys": [
                {"description": "Bilateral kidneys are normal in size and position.", "sub_region": "Size/Position"},
                {"description": "Simple cyst in right kidney measuring 8mm. Benign appearance.", "sub_region": "Right kidney"}
            ],
            "pelvis": [
                {"description": "Uterus and ovaries appear normal in size and signal.", "sub_region": "Reproductive"},
                {"description": "No pelvic masses or lymphadenopathy.", "sub_region": "General"}
            ],
            "abdomen": [
                {"description": "Spleen is normal in size. No focal lesions.", "sub_region": "Spleen"},
                {"description": "Pancreas is unremarkable.", "sub_region": "Pancreas"},
                {"description": "Adrenal glands are normal bilaterally.", "sub_region": "Adrenals"}
            ]
        },
        "translated_findings": {
            "brain": [
                {
                    "original_description": "Normal brain parenchyma. No mass, hemorrhage, or acute infarct.",
                    "patient_friendly_description": "Your brain tissue looks completely healthy. There are no growths, bleeding, or signs of stroke.",
                    "key_points": ["Brain tissue is healthy", "No tumors or masses", "No bleeding detected", "No stroke signs"],
                    "urgency_level": "normal"
                }
            ],
            "spine": [
                {
                    "original_description": "Mild degenerative changes at L4-L5 with disc bulge. No spinal cord compression.",
                    "patient_friendly_description": "Your lower back shows some normal wear and tear at the L4-L5 level, with a small disc bulge. This is very common and doesn't affect your spinal cord.",
                    "key_points": ["Common age-related changes", "Small disc bulge at L4-L5", "Spinal cord is not affected", "Often causes no symptoms"],
                    "urgency_level": "low",
                    "recommended_action": "Mention to your doctor at your next regular visit if you have back pain."
                }
            ],
            "chest": [
                {
                    "original_description": "Lungs are clear bilaterally. No masses, nodules, or infiltrates. Heart size is normal.",
                    "patient_friendly_description": "Your lungs are clear and healthy. Your heart is normal size with no concerns.",
                    "key_points": ["Lungs are clear", "No masses or nodules", "Heart size is normal"],
                    "urgency_level": "normal"
                }
            ],
            "liver": [
                {
                    "original_description": "Liver is normal in size and signal intensity. No focal lesions identified.",
                    "patient_friendly_description": "Your liver looks healthy with no abnormalities detected.",
                    "key_points": ["Liver is healthy", "Normal size", "No lesions"],
                    "urgency_level": "normal"
                }
            ],
            "kidneys": [
                {
                    "original_description": "Simple cyst in right kidney measuring 8mm. Benign appearance.",
                    "patient_friendly_description": "A tiny fluid-filled sac (simple cyst) was found in your right kidney, measuring only 8mm. These are extremely common and almost always harmless.",
                    "key_points": ["Very small cyst (8mm)", "Simple/benign type", "Extremely common finding", "No treatment needed"],
                    "urgency_level": "low",
                    "recommended_action": "No action needed. May be rechecked on future scans to confirm stability."
                }
            ],
            "pelvis": [
                {
                    "original_description": "Uterus and ovaries appear normal. No pelvic masses.",
                    "patient_friendly_description": "Your pelvic organs look healthy with no abnormalities.",
                    "key_points": ["Reproductive organs normal", "No masses detected"],
                    "urgency_level": "normal"
                }
            ],
            "abdomen": [
                {
                    "original_description": "Spleen, pancreas, and adrenal glands are unremarkable.",
                    "patient_friendly_description": "Your spleen, pancreas, and adrenal glands all appear healthy and normal.",
                    "key_points": ["All organs healthy", "No abnormalities"],
                    "urgency_level": "normal"
                }
            ]
        },
        "impressions": [
            {"text": "Essentially normal whole body MRI examination."},
            {"text": "Mild lumbar degenerative disc disease at L4-L5, clinically insignificant."},
            {"text": "Incidental 8mm simple renal cyst, right kidney. Benign."}
        ],
        "summary": {
            "total_findings": 7,
            "regions_examined": ["brain", "spine", "chest", "liver", "kidneys", "pelvis", "abdomen"]
        },
        "center_branding": {
            "name": "Precision Imaging Center",
            "logo_url": None,
            "accent_color": "#2D5A3D",
            "contact": "1-800-IMAGING | info@precisionimaging.com"
        }
    }

    def __init__(self, report_data: Optional[Dict[str, Any]] = None):
        """Initialize template with report data or sample data"""
        self.report_data = report_data or self.SAMPLE_REPORT_DATA
        self.generated_at = datetime.now()

    @abstractmethod
    def get_css(self) -> str:
        """Return template-specific CSS"""
        pass

    @abstractmethod
    def get_html(self) -> str:
        """Return template-specific HTML"""
        pass

    def get_template_name(self) -> str:
        """Return template name for identification"""
        return self.__class__.__name__.replace('Template', '')

    def compute_overall_status(self) -> str:
        """Compute overall status from findings"""
        translated = self.report_data.get('translated_findings', {})

        has_urgent = False
        has_attention = False
        has_minor = False

        for region_findings in translated.values():
            for finding in region_findings:
                urgency = finding.get('urgency_level', 'normal').lower()
                if urgency in ['critical', 'high', 'urgent']:
                    has_urgent = True
                elif urgency in ['medium', 'moderate']:
                    has_attention = True
                elif urgency == 'low':
                    has_minor = True

        if has_urgent:
            return 'needs_attention'
        elif has_attention or has_minor:
            return 'minor_findings'
        return 'all_clear'

    def compute_system_grade(self, region: str) -> str:
        """Compute A-F grade for a body system"""
        translated = self.report_data.get('translated_findings', {})
        region_findings = translated.get(region, [])

        if not region_findings:
            return 'A'

        worst_urgency = 'normal'
        for finding in region_findings:
            urgency = finding.get('urgency_level', 'normal').lower()
            if urgency in ['critical', 'high', 'urgent']:
                return 'Attention'
            elif urgency in ['medium', 'moderate']:
                worst_urgency = 'medium'
            elif urgency == 'low' and worst_urgency == 'normal':
                worst_urgency = 'low'

        if worst_urgency == 'medium':
            return 'C'
        elif worst_urgency == 'low':
            return 'B+'
        return 'A'

    def get_status_counts(self) -> Dict[str, int]:
        """Count findings by status"""
        regions = self.report_data.get('findings', {})
        translated = self.report_data.get('translated_findings', {})

        total = len(regions)
        attention = 0
        minor = 0

        for region, findings in translated.items():
            for finding in findings:
                urgency = finding.get('urgency_level', 'normal').lower()
                if urgency in ['critical', 'high', 'urgent', 'medium']:
                    attention += 1
                    break
                elif urgency == 'low':
                    minor += 1
                    break

        return {
            'total': total,
            'clear': total - attention - minor,
            'minor': minor,
            'attention': attention
        }

    def format_date(self, date_str: Optional[str]) -> str:
        """Format date string for display"""
        if not date_str:
            return "Not specified"
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            return dt.strftime("%B %d, %Y")
        except:
            return date_str

    def generate_pdf(self) -> bytes:
        """Generate PDF from template"""
        css = self.get_css()
        html = self.get_html()

        # Render Jinja2 template
        template = Template(html)
        rendered_html = template.render(
            report=self.report_data,
            status=self.compute_overall_status(),
            counts=self.get_status_counts(),
            generated_at=self.generated_at.strftime("%B %d, %Y at %I:%M %p"),
            format_date=self.format_date,
            compute_grade=self.compute_system_grade,
        )

        # Combine CSS and HTML
        full_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>{css}</style>
        </head>
        <body>
            {rendered_html}
        </body>
        </html>
        """

        # Generate PDF
        pdf_bytes = weasyprint.HTML(string=full_html).write_pdf()
        return pdf_bytes

    def save_pdf(self, filepath: str) -> str:
        """Generate and save PDF to file"""
        pdf_bytes = self.generate_pdf()
        with open(filepath, 'wb') as f:
            f.write(pdf_bytes)
        return filepath


# Shared CSS utilities
SHARED_CSS = """
/* Page setup */
@page {
    size: A4;
    margin: 0.6in 0.75in;
}

/* Reset */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    line-height: 1.5;
    color: #2D3748;
    font-size: 11pt;
}

/* Page break utilities */
.page-break {
    page-break-after: always;
}

.avoid-break {
    page-break-inside: avoid;
}

.break-before {
    page-break-before: always;
}

/* Typography utilities */
.text-center { text-align: center; }
.text-right { text-align: right; }
.font-bold { font-weight: 700; }
.font-medium { font-weight: 500; }
.uppercase { text-transform: uppercase; }
.lowercase { text-transform: lowercase; }
.capitalize { text-transform: capitalize; }

/* Spacing utilities */
.mt-1 { margin-top: 4px; }
.mt-2 { margin-top: 8px; }
.mt-3 { margin-top: 12px; }
.mt-4 { margin-top: 16px; }
.mb-1 { margin-bottom: 4px; }
.mb-2 { margin-bottom: 8px; }
.mb-3 { margin-bottom: 12px; }
.mb-4 { margin-bottom: 16px; }
.p-2 { padding: 8px; }
.p-3 { padding: 12px; }
.p-4 { padding: 16px; }

/* Flex utilities */
.flex { display: flex; }
.flex-col { flex-direction: column; }
.items-center { align-items: center; }
.justify-center { justify-content: center; }
.justify-between { justify-content: space-between; }
.gap-2 { gap: 8px; }
.gap-4 { gap: 16px; }

/* Grid utilities */
.grid { display: grid; }
.grid-2 { grid-template-columns: repeat(2, 1fr); }
.grid-3 { grid-template-columns: repeat(3, 1fr); }
.grid-4 { grid-template-columns: repeat(4, 1fr); }
"""


def get_status_svg(status: str, size: int = 120) -> str:
    """Generate SVG status circle"""
    colors = {
        'all_clear': ('#2D5A3D', '#E8F5E9'),  # Forest green
        'minor_findings': ('#B8860B', '#FFF8E1'),  # Amber
        'needs_attention': ('#C75B39', '#FBE9E7'),  # Terracotta
    }

    icons = {
        'all_clear': '✓',
        'minor_findings': 'i',
        'needs_attention': '!',
    }

    labels = {
        'all_clear': 'All Clear',
        'minor_findings': 'Minor Findings',
        'needs_attention': 'Needs Attention',
    }

    color, bg = colors.get(status, colors['minor_findings'])
    icon = icons.get(status, 'i')
    label = labels.get(status, 'Results Ready')

    return f'''
    <svg width="{size}" height="{size}" viewBox="0 0 {size} {size}">
        <circle cx="{size//2}" cy="{size//2}" r="{size//2 - 4}" fill="{bg}" stroke="{color}" stroke-width="4"/>
        <text x="{size//2}" y="{size//2 - 10}" text-anchor="middle" font-size="{size//3}" fill="{color}" font-weight="bold">{icon}</text>
        <text x="{size//2}" y="{size//2 + 20}" text-anchor="middle" font-size="{size//10}" fill="{color}" font-weight="600">{label}</text>
    </svg>
    '''


def get_body_region_icon(region: str, status: str = 'normal', size: int = 24) -> str:
    """Generate simple SVG icon for body region"""
    colors = {
        'normal': '#2D5A3D',
        'minor': '#B8860B',
        'attention': '#C75B39',
    }
    color = colors.get(status, colors['normal'])

    # Simple circle indicator
    return f'''
    <svg width="{size}" height="{size}" viewBox="0 0 24 24">
        <circle cx="12" cy="12" r="10" fill="{color}" opacity="0.2"/>
        <circle cx="12" cy="12" r="6" fill="{color}"/>
    </svg>
    '''


def get_grade_badge(grade: str) -> str:
    """Generate grade badge HTML"""
    colors = {
        'A': ('#059669', '#ECFDF5'),
        'A-': ('#059669', '#ECFDF5'),
        'B+': ('#059669', '#ECFDF5'),
        'B': ('#D97706', '#FFFBEB'),
        'B-': ('#D97706', '#FFFBEB'),
        'C': ('#DC7B3C', '#FFF7ED'),
        'Attention': ('#C75B39', '#FEF2F2'),
    }

    text_color, bg_color = colors.get(grade, colors['B'])

    return f'''
    <span style="
        display: inline-block;
        padding: 4px 12px;
        background: {bg_color};
        color: {text_color};
        font-weight: 700;
        font-size: 14px;
        border-radius: 4px;
    ">{grade}</span>
    '''
