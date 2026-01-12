"""
Premium Template v2 - Chronicle Style with Color Themes

This template faithfully replicates Chronicle's premium editorial visual style
with only color theme variations. All typography, layout, and visual elements
match the original Chronicle template.

Color Themes:
- Classic: Charcoal/Purple/Gold on Cream (original Chronicle)
- Ocean: Navy/Teal/Copper on Cool White
- Forest: Forest Green/Amber/Bronze on Warm White
"""

import os
from typing import Dict, Any, Optional, Literal
import weasyprint
from jinja2 import Template
from .base_template import BaseTemplate, SHARED_CSS


# Color theme definitions
COLOR_THEMES = {
    "classic": {
        "primary": "#1F2937",      # Deep charcoal
        "accent": "#7C3AED",       # Purple
        "gold": "#C9A959",         # Gold accents
        "success": "#2D5A3D",      # Forest green
        "attention": "#B45309",    # Warm brown
        "background": "#FFFEF5",   # Cream paper
        "background_gradient": "#F5F3EB",
        "card_bg": "#F9F8F4",      # Light cream
        "text": "#1F2937",         # Near-black
        "text_secondary": "#6B7280",
        "border": "#E5E7EB",
    },
    "ocean": {
        "primary": "#1E3A5F",      # Navy
        "accent": "#0D9488",       # Teal
        "gold": "#B87333",         # Copper
        "success": "#047857",      # Emerald
        "attention": "#B45309",    # Warm brown
        "background": "#F8FAFC",   # Cool white
        "background_gradient": "#EEF2F6",
        "card_bg": "#F1F5F9",      # Light slate
        "text": "#1E293B",         # Slate
        "text_secondary": "#64748B",
        "border": "#E2E8F0",
    },
    "forest": {
        "primary": "#2D5A3D",      # Forest green
        "accent": "#B8860B",       # Amber
        "gold": "#A16207",         # Bronze
        "success": "#2D5A3D",      # Forest green
        "attention": "#92400E",    # Burnt orange
        "background": "#FAFAF8",   # Warm white
        "background_gradient": "#F5F5F0",
        "card_bg": "#F5F5F0",      # Light warm
        "text": "#2D3748",         # Dark slate
        "text_secondary": "#718096",
        "border": "#E2E8F0",
    },
}

ThemeType = Literal["classic", "ocean", "forest"]

# Font theme definitions - 3 professional combinations for patient-friendly reports
# Using local font files for reliable PDF rendering
FONT_THEMES = {
    "chronicle": {
        # Elegant editorial - magazine-style sophistication
        "display_name": "Playfair Display",
        "body_name": "Source Serif Pro",
        "label_name": "Cormorant Garamond",
        "display_files": ("PlayfairDisplay-Regular.ttf", "PlayfairDisplay-Italic.ttf", "PlayfairDisplay-Bold.ttf"),
        "body_files": ("SourceSerifPro-Regular.ttf", "SourceSerifPro-Italic.ttf", "SourceSerifPro-Bold.ttf"),
        "label_files": ("CormorantGaramond-Regular.ttf", "CormorantGaramond-Italic.ttf", "CormorantGaramond-Bold.ttf"),
    },
    "sentinel": {
        # Warm & trustworthy - approachable yet professional
        "display_name": "Lora",
        "body_name": "Merriweather",
        "label_name": "EB Garamond",
        "display_files": ("Lora-Regular.ttf", "Lora-Italic.ttf", "Lora-Bold.ttf"),
        "body_files": ("Merriweather-Regular.ttf", "Merriweather-Italic.ttf", "Merriweather-Bold.ttf"),
        "label_files": ("EBGaramond-Regular.ttf", "EBGaramond-Italic.ttf", "EBGaramond-Bold.ttf"),
    },
    "guardian": {
        # Classic authority - institutional trust
        "display_name": "Libre Baskerville",
        "body_name": "Crimson Pro",
        "label_name": "Spectral",
        "display_files": ("LibreBaskerville-Regular.ttf", "LibreBaskerville-Italic.ttf", "LibreBaskerville-Bold.ttf"),
        "body_files": ("CrimsonPro-Regular.ttf", "CrimsonPro-Italic.ttf", "CrimsonPro-Bold.ttf"),
        "label_files": ("Spectral-Regular.ttf", "Spectral-Italic.ttf", "Spectral-Bold.ttf"),
    },
}

FontThemeType = Literal["chronicle", "sentinel", "guardian"]


class PremiumTemplate(BaseTemplate):
    """Premium patient-friendly report template - Chronicle style with color themes"""

    def __init__(
        self,
        report_data: Optional[Dict[str, Any]] = None,
        theme: ThemeType = "classic",
        font_theme: FontThemeType = "chronicle"
    ):
        super().__init__(report_data)
        self.theme = theme
        self.font_theme = font_theme
        self.colors = COLOR_THEMES.get(theme, COLOR_THEMES["classic"])
        self.fonts = FONT_THEMES.get(font_theme, FONT_THEMES["chronicle"])

    def get_template_name(self) -> str:
        return f"Premium-{self.theme.capitalize()}"

    def get_fonts_dir(self) -> str:
        """Get the absolute path to the fonts directory"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(current_dir, "assets", "fonts")

    def get_font_face_css(self) -> str:
        """Generate @font-face declarations for the current font theme"""
        fonts_dir = self.get_fonts_dir()
        f = self.fonts

        def font_face(family: str, filename: str, weight: str = "normal", style: str = "normal") -> str:
            path = os.path.join(fonts_dir, filename)
            return f"""
            @font-face {{
                font-family: '{family}';
                src: url('file://{path}') format('truetype');
                font-weight: {weight};
                font-style: {style};
            }}"""

        css_parts = []

        # Display font (titles, headlines)
        display_name = f["display_name"]
        display_files = f["display_files"]
        css_parts.append(font_face(display_name, display_files[0], "normal", "normal"))
        css_parts.append(font_face(display_name, display_files[1], "normal", "italic"))
        css_parts.append(font_face(display_name, display_files[2], "bold", "normal"))

        # Body font (main text)
        body_name = f["body_name"]
        body_files = f["body_files"]
        css_parts.append(font_face(body_name, body_files[0], "normal", "normal"))
        css_parts.append(font_face(body_name, body_files[1], "normal", "italic"))
        css_parts.append(font_face(body_name, body_files[2], "bold", "normal"))

        # Label font (metadata, small text)
        label_name = f["label_name"]
        label_files = f["label_files"]
        css_parts.append(font_face(label_name, label_files[0], "normal", "normal"))
        css_parts.append(font_face(label_name, label_files[1], "normal", "italic"))
        css_parts.append(font_face(label_name, label_files[2], "bold", "normal"))

        return "\n".join(css_parts)

    def get_body_image_path(self) -> str:
        """Get the absolute path to the body image"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        image_path = os.path.join(current_dir, "assets", "images", "body_img.jpeg")
        return f"file://{image_path}"

    def generate_pdf(self) -> bytes:
        """Generate PDF from template with body image"""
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
            body_image_path=self.get_body_image_path(),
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

    def get_css(self) -> str:
        c = self.colors
        f = self.fonts
        font_faces = self.get_font_face_css()

        # Font family declarations
        display_font = f"'{f['display_name']}', Georgia, serif"
        body_font = f"'{f['body_name']}', Georgia, serif"
        label_font = f"'{f['label_name']}', Georgia, serif"

        return SHARED_CSS + font_faces + f"""
        /* Premium Template v2 - {self.theme.capitalize()} Theme, {self.font_theme.capitalize()} Fonts */
        /* Chronicle Editorial Style with Local Fonts */

        @page {{
            size: A4;
            margin: 0.75in 0.9in;
            background: {c['background']};
        }}

        @page :first {{
            margin: 0;
        }}

        body {{
            font-family: {body_font};
            color: {c['text']};
            background: {c['background']};
            line-height: 1.7;
            font-size: 11pt;
        }}

        /* ===== COVER PAGE (Enhanced Premium) ===== */
        .cover {{
            height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
            padding: 140px 100px 80px;
            background: linear-gradient(180deg, {c['background']} 0%, {c['background_gradient']} 100%);
        }}

        .cover-content {{
            max-width: 520px;
        }}

        .cover-accent {{
            width: 80px;
            height: 3px;
            background: {c['gold']};
            margin-bottom: 40px;
        }}

        .cover-tagline {{
            font-family: {label_font};
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 3px;
            color: {c['text_secondary']};
            margin-bottom: 12px;
        }}

        .cover-subtitle {{
            font-family: {label_font};
            font-size: 13px;
            text-transform: uppercase;
            letter-spacing: 4px;
            color: {c['accent']};
            margin-bottom: 20px;
        }}

        .cover-title {{
            font-family: {display_font};
            font-size: 52px;
            font-weight: 400;
            color: {c['primary']};
            line-height: 1.15;
            margin-bottom: 32px;
        }}

        .cover-patient {{
            font-family: {display_font};
            font-size: 26px;
            font-style: italic;
            color: {c['text_secondary']};
            margin-bottom: 48px;
        }}

        .cover-divider {{
            width: 40px;
            height: 1px;
            background: {c['gold']};
            margin-bottom: 24px;
        }}

        .cover-meta {{
            font-family: {label_font};
            font-size: 11px;
            color: {c['text_secondary']};
            letter-spacing: 0.5px;
        }}

        .cover-meta p {{
            margin-bottom: 6px;
        }}

        .cover-date {{
            font-family: {display_font};
            font-size: 14px;
            color: {c['primary']};
            margin-bottom: 8px;
        }}

        /* ===== LETTER PAGE (Enhanced Personal) ===== */
        .letter-page {{
            padding: 48px 0;
        }}

        .letter-header {{
            text-align: center;
            margin-bottom: 48px;
        }}

        .letter-portrait {{
            width: 72px;
            height: 72px;
            border: 2px solid {c['gold']};
            border-radius: 50%;
            margin: 0 auto 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: {c['primary']};
            font-size: 24px;
            font-family: {display_font};
            font-style: italic;
            background: {c['background']};
        }}

        .letter-from-label {{
            font-family: {label_font};
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 2px;
            color: {c['text_secondary']};
            margin-bottom: 8px;
        }}

        .letter-from {{
            font-family: {display_font};
            font-size: 18px;
            color: {c['primary']};
        }}

        .letter-divider {{
            width: 40px;
            height: 1px;
            background: {c['gold']};
            margin: 28px auto;
        }}

        .letter-greeting {{
            font-family: {display_font};
            font-size: 24px;
            font-style: italic;
            color: {c['primary']};
            margin-bottom: 28px;
            text-align: center;
        }}

        .letter-body {{
            font-size: 12px;
            line-height: 1.9;
            color: {c['text']};
            max-width: 520px;
            margin: 0 auto;
        }}

        .letter-body p {{
            margin-bottom: 18px;
            text-indent: 28px;
        }}

        .letter-body p:first-child {{
            text-indent: 0;
        }}

        .letter-closing {{
            font-family: {display_font};
            font-style: italic;
            font-size: 13px;
            color: {c['primary']};
            margin-top: 32px;
            margin-bottom: 8px;
        }}

        .letter-signature {{
            margin-top: 36px;
            padding-top: 20px;
            border-top: 1px solid {c['gold']};
            max-width: 280px;
            margin-left: auto;
        }}

        .letter-signature-name {{
            font-family: {display_font};
            font-size: 18px;
            font-style: italic;
            color: {c['primary']};
        }}

        .letter-signature-title {{
            font-family: {label_font};
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: {c['text_secondary']};
            margin-top: 6px;
        }}

        /* ===== CONTENTS PAGE ===== */
        .contents {{
            padding: 40px 0;
        }}

        .contents-title {{
            font-family: {display_font};
            font-size: 28px;
            color: {c['primary']};
            margin-bottom: 32px;
            padding-bottom: 16px;
            border-bottom: 2px solid {c['gold']};
        }}

        .contents-list {{
            list-style: none;
        }}

        .contents-item {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            padding: 12px 0;
            border-bottom: 1px dotted {c['border']};
        }}

        .contents-chapter {{
            font-family: {label_font};
            font-size: 11px;
            color: {c['gold']};
            font-weight: 600;
            margin-right: 12px;
        }}

        .contents-name {{
            font-size: 14px;
            color: {c['text']};
        }}

        .contents-page {{
            font-family: {label_font};
            font-size: 12px;
            color: {c['text_secondary']};
        }}

        /* ===== OVERVIEW / BIG PICTURE ===== */
        .overview {{
            padding: 40px 0;
        }}

        .overview-title {{
            font-family: {display_font};
            font-size: 28px;
            color: {c['primary']};
            margin-bottom: 24px;
        }}

        .overview-columns {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 32px;
        }}

        .overview-summary {{
            font-size: 12px;
            line-height: 1.8;
        }}

        .overview-summary p {{
            margin-bottom: 16px;
        }}

        /* ===== STATS SECTION (Elegant Vertical List) ===== */
        .overview-stats {{
            background: {c['card_bg']};
            border-radius: 4px;
            padding: 28px 32px;
            margin-top: 8px;
        }}

        .stats-list {{
            margin-bottom: 24px;
        }}

        .stats-item {{
            padding: 14px 0;
            border-bottom: 1px dotted {c['border']};
        }}

        .stats-item:last-child {{
            border-bottom: none;
        }}

        .stats-item-inner {{
            display: table;
            width: 100%;
        }}

        .stats-value {{
            display: table-cell;
            font-family: {display_font};
            font-size: 28px;
            font-weight: 400;
            color: {c['primary']};
            width: 50px;
            vertical-align: middle;
        }}

        .stats-label {{
            display: table-cell;
            font-family: {label_font};
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 2px;
            color: {c['text_secondary']};
            vertical-align: middle;
            padding-left: 16px;
        }}

        .stats-bar-section {{
            padding-top: 20px;
            border-top: 1px solid {c['gold']};
        }}

        .stats-bar-label {{
            font-family: {label_font};
            font-size: 9px;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            color: {c['text_secondary']};
            margin-bottom: 10px;
        }}

        .stats-bar {{
            height: 8px;
            background: {c['border']};
            border-radius: 4px;
            overflow: hidden;
            margin-bottom: 16px;
        }}

        .stats-bar-fill {{
            height: 100%;
            border-radius: 4px;
            background: {c['success']};
        }}

        .stats-assessment {{
            font-family: {display_font};
            font-size: 16px;
            font-style: italic;
            color: {c['accent']};
            text-align: center;
        }}

        .pull-quote {{
            font-family: {display_font};
            font-size: 18px;
            font-style: italic;
            color: {c['accent']};
            border-left: 3px solid {c['gold']};
            padding-left: 20px;
            margin: 24px 0;
        }}

        /* ===== FINDINGS AT A GLANCE (Typography-Based Editorial) ===== */
        .findings-glance {{
            margin-top: 40px;
        }}

        .findings-glance-title {{
            font-family: {label_font};
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 2px;
            color: {c['text_secondary']};
            margin-bottom: 24px;
            padding-bottom: 12px;
            border-bottom: 1px solid {c['gold']};
        }}

        .finding-row {{
            padding: 16px 0;
            border-bottom: 1px solid {c['border']};
        }}

        .finding-row:last-child {{
            border-bottom: none;
        }}

        .finding-row--attention {{
            background: {c['card_bg']};
            margin: 0 -20px;
            padding: 16px 20px;
            border-left: 3px solid {c['gold']};
            border-bottom: none;
        }}

        .finding-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
        }}

        .finding-region {{
            font-family: {display_font};
            font-size: 15px;
            font-weight: 500;
            color: {c['primary']};
        }}

        .finding-status {{
            font-family: {label_font};
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            line-height: 1;
        }}

        .finding-status--clear {{
            color: {c['success']};
        }}

        .finding-status--note {{
            color: {c['attention']};
        }}

        .finding-icon {{
            display: inline-block;
            width: 16px;
            height: 16px;
            border-radius: 50%;
            position: relative;
            vertical-align: middle;
            flex-shrink: 0;
        }}

        .finding-icon--check {{
            background: {c['success']};
        }}

        /* CSS Checkmark - pixel perfect */
        .finding-icon--check::after {{
            content: '';
            position: absolute;
            left: 5px;
            top: 3px;
            width: 4px;
            height: 7px;
            border: solid white;
            border-width: 0 2px 2px 0;
            transform: rotate(45deg);
        }}

        .finding-icon--note {{
            background: {c['attention']};
        }}

        /* CSS Exclamation - pixel perfect */
        .finding-icon--note::before {{
            content: '';
            position: absolute;
            left: 50%;
            top: 3px;
            width: 2px;
            height: 6px;
            background: white;
            transform: translateX(-50%);
        }}

        .finding-icon--note::after {{
            content: '';
            position: absolute;
            left: 50%;
            bottom: 3px;
            width: 2px;
            height: 2px;
            background: white;
            transform: translateX(-50%);
            border-radius: 50%;
        }}

        .finding-description {{
            font-size: 12px;
            color: {c['text_secondary']};
            line-height: 1.7;
            margin-bottom: 0;
        }}

        .finding-action {{
            font-family: {body_font};
            font-size: 11px;
            color: {c['gold']};
            margin-top: 10px;
            padding-left: 16px;
            border-left: 2px solid {c['gold']};
        }}

        /* ===== CHAPTER PAGES (Enhanced Editorial) ===== */
        .chapter {{
            page-break-before: always;
        }}

        .chapter-opener {{
            text-align: center;
            padding: 60px 0 40px;
        }}

        .chapter-number {{
            font-family: {display_font};
            font-size: 64px;
            font-weight: 400;
            color: {c['gold']};
            line-height: 1;
            margin-bottom: 20px;
            letter-spacing: 0.05em;
        }}

        .chapter-title {{
            font-family: {display_font};
            font-size: 34px;
            color: {c['primary']};
            margin-bottom: 24px;
        }}

        .chapter-pullquote {{
            font-family: {display_font};
            font-size: 16px;
            font-style: italic;
            color: {c['accent']};
            max-width: 420px;
            margin: 0 auto 16px;
            line-height: 1.6;
        }}

        .chapter-summary {{
            font-size: 13px;
            color: {c['text_secondary']};
            max-width: 400px;
            margin: 0 auto;
        }}

        .chapter-divider {{
            width: 40px;
            height: 1px;
            background: {c['gold']};
            margin: 32px auto;
        }}

        .chapter-content {{
            columns: 2;
            column-gap: 36px;
            font-size: 11px;
            line-height: 1.85;
        }}

        .chapter-content p {{
            margin-bottom: 16px;
            text-align: justify;
        }}

        /* ===== INSET BOXES (Gold Top Border) ===== */
        .inset-box {{
            break-inside: avoid;
            background: {c['card_bg']};
            padding: 18px;
            margin: 20px 0;
            border-radius: 0 0 4px 4px;
            border-top: 3px solid {c['gold']};
        }}

        .inset-box-title {{
            font-family: {label_font};
            font-size: 9px;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            color: {c['gold']};
            margin-bottom: 10px;
        }}

        .inset-box-content {{
            font-size: 11px;
            color: {c['text']};
            line-height: 1.7;
        }}

        .inset-box-content ul {{
            margin: 0;
            padding-left: 18px;
        }}

        .inset-box-content li {{
            margin-bottom: 6px;
        }}

        /* Medical View Quote (Refined) */
        .medical-view {{
            break-inside: avoid;
            background: {c['background']};
            border-left: 2px solid {c['border']};
            padding: 16px 20px;
            margin: 20px 0;
            font-size: 10px;
            font-style: italic;
            color: {c['text_secondary']};
            line-height: 1.7;
        }}

        .medical-view-label {{
            font-family: {label_font};
            font-size: 8px;
            text-transform: uppercase;
            letter-spacing: 1px;
            font-style: normal;
            margin-bottom: 10px;
            color: {c['text_secondary']};
        }}

        /* Chapter Status Badge */
        .chapter-status-badge {{
            display: inline-block;
            font-family: {label_font};
            font-size: 9px;
            text-transform: uppercase;
            letter-spacing: 1px;
            padding: 4px 10px;
            border-radius: 3px;
            margin-bottom: 12px;
        }}

        .chapter-status-badge--normal {{
            background: #E8F5E9;
            color: {c['success']};
        }}

        .chapter-status-badge--minor {{
            background: #FFF8E1;
            color: {c['attention']};
        }}

        /* ===== PATH FORWARD (Timeframe Groups) ===== */
        .path-forward {{
            padding: 48px 0;
        }}

        .path-forward-title {{
            font-family: {label_font};
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 2px;
            color: {c['text_secondary']};
            margin-bottom: 32px;
            padding-bottom: 12px;
            border-bottom: 1px solid {c['gold']};
        }}

        .path-section {{
            margin-bottom: 28px;
        }}

        .path-timeframe {{
            font-family: {display_font};
            font-size: 18px;
            color: {c['primary']};
            margin-bottom: 14px;
        }}

        .path-item {{
            padding-left: 18px;
            border-left: 2px solid {c['gold']};
            margin-bottom: 14px;
        }}

        .path-item-label {{
            font-family: {label_font};
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: {c['accent']};
            margin-bottom: 4px;
        }}

        .path-item-text {{
            font-size: 12px;
            color: {c['text']};
            line-height: 1.7;
        }}

        .path-closing {{
            margin-top: 36px;
            padding: 20px 24px;
            background: {c['card_bg']};
            border-radius: 4px;
            text-align: center;
        }}

        .path-closing-text {{
            font-family: {display_font};
            font-size: 14px;
            font-style: italic;
            color: {c['primary']};
            line-height: 1.6;
        }}

        /* ===== FOOTER ===== */
        .footer {{
            margin-top: 48px;
            padding-top: 24px;
            border-top: 1px solid {c['border']};
            text-align: center;
        }}

        .footer-text {{
            font-family: {label_font};
            font-size: 10px;
            color: {c['text_secondary']};
        }}

        .disclaimer {{
            font-family: {body_font};
            font-size: 9px;
            color: {c['text_secondary']};
            background: {c['card_bg']};
            padding: 16px;
            margin-bottom: 24px;
            text-align: left;
            line-height: 1.6;
        }}
        """

    def get_html(self) -> str:
        return """
        <!-- ===== COVER PAGE (Enhanced Premium) ===== -->
        <div class="cover">
            <div class="cover-content">
                <div class="cover-accent"></div>
                <p class="cover-tagline">Your Personal Health Portrait</p>
                <p class="cover-subtitle">A Complete Portrait of Your Health</p>
                <h1 class="cover-title">Your Whole Body<br>MRI Results</h1>
                <p class="cover-patient">Prepared for {{ report.patient.name }}</p>
                <div class="cover-divider"></div>
                <div class="cover-meta">
                    <p class="cover-date">{{ format_date(report.exam.date) }}</p>
                    <p>{{ report.center_branding.name if report.center_branding else 'Your Imaging Center' }}</p>
                </div>
            </div>
        </div>

        <div class="page-break"></div>

        <!-- ===== LETTER FROM RADIOLOGIST (Enhanced Personal) ===== -->
        <div class="letter-page">
            <div class="letter-header">
                <div class="letter-portrait">DR</div>
                <p class="letter-from-label">A Personal Note From</p>
                <p class="letter-from">Your Radiologist</p>
            </div>

            <div class="letter-divider"></div>

            <p class="letter-greeting">Dear {{ report.patient.name.split()[0] }},</p>

            <div class="letter-body">
                <p>
                    Thank you for entrusting us with your care. A whole body MRI is more than just a medical procedure—it's an opportunity to understand your health in remarkable detail. I've personally reviewed every image from your scan, and I'm pleased to share my findings with you.
                </p>
                <p>
                    {% if status == 'all_clear' %}
                    I'm delighted to report that your examination reveals a picture of health. Each system we examined—from your brain to your pelvis—shows normal findings. This is the result we hope for, and I trust it brings you peace of mind.
                    {% elif status == 'minor_findings' %}
                    Your scan shows overwhelmingly positive results. While we noted a few findings worth mentioning, I want to assure you that these are common observations and generally not cause for concern. I've detailed each one in the following pages, explaining what they mean in plain language.
                    {% else %}
                    Your scan revealed some findings that deserve attention. While this news may feel concerning, I want you to know that early detection is one of the greatest gifts of preventive imaging. Knowledge empowers action, and the findings detailed in this report provide a clear path forward.
                    {% endif %}
                </p>
                <p>
                    This report is designed to be your guide—a document you can reference, share with your doctors, and use to ask informed questions about your health. Please don't hesitate to reach out if anything is unclear.
                </p>
            </div>

            <p class="letter-closing">With warm regards,</p>

            <div class="letter-signature">
                <p class="letter-signature-name">{{ report.exam.signed_by if report.exam.signed_by else 'Dr. Rebecca Chen' }}</p>
                <p class="letter-signature-title">Board Certified Radiologist</p>
            </div>
        </div>

        <div class="page-break"></div>

        <!-- ===== CONTENTS ===== -->
        <div class="contents">
            <h2 class="contents-title">Contents</h2>
            <ul class="contents-list">
                <li class="contents-item">
                    <span><span class="contents-chapter">I</span> <span class="contents-name">The Big Picture</span></span>
                    <span class="contents-page">4</span>
                </li>
                {% set chapter_num = 2 %}
                {% for region in ['brain', 'spine', 'chest', 'abdomen', 'pelvis'] %}
                <li class="contents-item">
                    <span><span class="contents-chapter">{{ ['II', 'III', 'IV', 'V', 'VI'][loop.index0] }}</span> <span class="contents-name">Your {{ region|capitalize }}</span></span>
                    <span class="contents-page">{{ 4 + loop.index }}</span>
                </li>
                {% endfor %}
                <li class="contents-item">
                    <span><span class="contents-chapter">VII</span> <span class="contents-name">Your Path Forward</span></span>
                    <span class="contents-page">10</span>
                </li>
            </ul>
        </div>

        <div class="page-break"></div>

        <!-- ===== THE BIG PICTURE ===== -->
        <div class="overview">
            <h2 class="overview-title">The Big Picture</h2>

            <div class="overview-columns">
                <div class="overview-summary">
                    <p>
                        {% if status == 'all_clear' %}
                        Your whole body MRI examination reveals a reassuring picture of health. We carefully examined multiple organ systems, from your brain through your pelvis, and found no significant abnormalities.
                        {% elif status == 'minor_findings' %}
                        Your whole body MRI examination shows predominantly healthy findings across all major organ systems. We identified {{ counts.minor + counts.attention }} minor observation{{ 's' if (counts.minor + counts.attention) > 1 else '' }} worth noting, each detailed in the chapters that follow.
                        {% else %}
                        Your whole body MRI examination identified some findings that warrant your attention. While this may feel concerning, remember that knowledge is power—and early detection is precisely why preventive imaging is so valuable.
                        {% endif %}
                    </p>

                    <div class="pull-quote">
                        {% if status == 'all_clear' %}
                        "A clean scan is more than the absence of disease—it's confirmation of health."
                        {% else %}
                        "Every finding is an opportunity for informed action and proactive care."
                        {% endif %}
                    </div>
                </div>

                <div class="overview-stats">
                    <div class="stats-list">
                        <div class="stats-item">
                            <div class="stats-item-inner">
                                <span class="stats-value">{{ counts['total'] }}</span>
                                <span class="stats-label">Systems Examined</span>
                            </div>
                        </div>
                        <div class="stats-item">
                            <div class="stats-item-inner">
                                <span class="stats-value">{{ counts['clear'] }}</span>
                                <span class="stats-label">Normal Findings</span>
                            </div>
                        </div>
                        <div class="stats-item">
                            <div class="stats-item-inner">
                                <span class="stats-value">{{ counts['minor'] + counts['attention'] }}</span>
                                <span class="stats-label">Points of Note</span>
                            </div>
                        </div>
                    </div>
                    <div class="stats-bar-section">
                        <p class="stats-bar-label">Overall Health</p>
                        <div class="stats-bar">
                            <div class="stats-bar-fill" style="width: {{ (counts['clear'] / counts['total'] * 100)|int if counts['total'] > 0 else 0 }}%;"></div>
                        </div>
                        <p class="stats-assessment">
                            "{{ 'Excellent results — everything looks healthy' if status == 'all_clear' else ('Good results — minor findings noted' if status == 'minor_findings' else 'Please review findings with your doctor') }}"
                        </p>
                    </div>
                </div>
            </div>

            <!-- ===== FINDINGS AT A GLANCE (Typography-Based Editorial) ===== -->
            <div class="findings-glance">
                <h3 class="findings-glance-title">Your Results at a Glance</h3>

                {% for region in ['brain', 'spine', 'chest', 'abdomen', 'pelvis'] %}
                {% set findings = report.translated_findings.get(region, []) %}
                {% set has_action = findings and findings[0].get('recommended_action') %}
                {% set urgency = findings[0].get('urgency_level', 'normal') if findings else 'normal' %}
                {% set is_attention = urgency == 'low' %}

                <div class="finding-row {{ 'finding-row--attention' if is_attention else '' }}">
                    <div class="finding-header">
                        <span class="finding-region">{{ region|capitalize }}</span>
                        <span class="finding-status {{ 'finding-status--note' if is_attention else 'finding-status--clear' }}">
                            <span class="finding-icon {{ 'finding-icon--note' if is_attention else 'finding-icon--check' }}"></span>
                            {{ 'Point of Note' if is_attention else 'All Clear' }}
                        </span>
                    </div>
                    <p class="finding-description">
                        {% if findings %}
                        {{ findings[0].patient_friendly_description[:150] }}{% if findings[0].patient_friendly_description|length > 150 %}...{% endif %}
                        {% else %}
                        Your {{ region }} scan shows healthy tissue with no abnormalities detected.
                        {% endif %}
                    </p>
                    {% if has_action %}
                    <div class="finding-action">{{ findings[0].recommended_action }}</div>
                    {% endif %}
                </div>
                {% endfor %}
            </div>
        </div>

        <!-- ===== BODY SYSTEM CHAPTERS ===== -->
        {% set chapters = ['brain', 'spine', 'chest', 'abdomen', 'pelvis'] %}
        {% set roman = ['II', 'III', 'IV', 'V', 'VI'] %}

        {% for region in chapters %}
        {% set findings = report.translated_findings.get(region, []) %}
        {% set grade = compute_grade(region) %}

        <div class="chapter">
            <div class="chapter-opener">
                <div class="chapter-number">{{ roman[loop.index0] }}</div>
                <h2 class="chapter-title">Your {{ region|capitalize }}</h2>
                <p class="chapter-pullquote">
                    {% if grade in ['A', 'A-'] %}
                    "Your {{ region }} imaging reveals healthy, normal findings throughout."
                    {% else %}
                    "We noted some findings in your {{ region }} that are worth your attention."
                    {% endif %}
                </p>
                <div class="chapter-divider"></div>
            </div>

            <div class="chapter-content">
                {% for finding in findings %}
                <div>
                    <span class="chapter-status-badge chapter-status-badge--{{ 'normal' if finding.urgency_level in ['normal', None] else 'minor' }}">
                        {{ 'All Clear' if finding.urgency_level in ['normal', None] else 'Point of Note' }}
                    </span>

                    <p>{{ finding.patient_friendly_description }}</p>

                    {% if finding.key_points %}
                    <div class="inset-box">
                        <p class="inset-box-title">Key Points</p>
                        <div class="inset-box-content">
                            <ul>
                            {% for point in finding.key_points %}
                                <li>{{ point }}</li>
                            {% endfor %}
                            </ul>
                        </div>
                    </div>
                    {% endif %}

                    {% if finding.recommended_action %}
                    <div class="inset-box">
                        <p class="inset-box-title">Your Next Step</p>
                        <div class="inset-box-content">{{ finding.recommended_action }}</div>
                    </div>
                    {% endif %}

                    <div class="medical-view">
                        <p class="medical-view-label">The Medical View</p>
                        {{ finding.original_description }}
                    </div>
                </div>
                {% endfor %}
            </div>
        </div>
        {% endfor %}

        <div class="page-break"></div>

        <!-- ===== YOUR PATH FORWARD ===== -->
        <div class="path-forward">
            <h2 class="path-forward-title">Your Path Forward</h2>

            {% if status == 'all_clear' %}
            <!-- All Clear Path -->
            <div class="path-section">
                <p class="path-timeframe">Now</p>
                <div class="path-item">
                    <p class="path-item-text">Celebrate your healthy results. Share this good news with your loved ones.</p>
                </div>
            </div>

            <div class="path-section">
                <p class="path-timeframe">This Year</p>
                <div class="path-item">
                    <p class="path-item-text">Continue your regular healthcare routine. Maintain the healthy habits that contributed to these excellent results.</p>
                </div>
                <div class="path-item">
                    <p class="path-item-text">Schedule your next whole-body scan in 12 months to continue proactive health monitoring.</p>
                </div>
            </div>

            {% else %}
            <!-- Follow-Up Required Path -->
            <div class="path-section">
                <p class="path-timeframe">Now</p>
                {% for region, findings in report.translated_findings.items() %}
                    {% for finding in findings %}
                        {% if finding.recommended_action %}
                        <div class="path-item">
                            <p class="path-item-text"><strong>{{ region|capitalize }}:</strong> {{ finding.recommended_action }}</p>
                        </div>
                        {% endif %}
                    {% endfor %}
                {% endfor %}
            </div>

            <div class="path-section">
                <p class="path-timeframe">This Month</p>
                <div class="path-item">
                    <p class="path-item-text">Share this report with your primary care physician to discuss any findings that need attention.</p>
                </div>
            </div>

            <div class="path-section">
                <p class="path-timeframe">This Year</p>
                <div class="path-item">
                    <p class="path-item-text">Schedule your next whole-body scan in 12 months to monitor your health.</p>
                </div>
            </div>
            {% endif %}

            <div class="path-closing">
                <p class="path-closing-text">"Your proactive approach to health monitoring is the best investment you can make in your future well-being."</p>
            </div>
        </div>

        <!-- ===== DISCLAIMER ===== -->
        <div class="disclaimer">
            <strong>Important Notice:</strong> This report provides a comprehensive but simplified explanation of your medical imaging results. It is designed to help you understand your health but should not replace consultation with your healthcare provider. Please discuss these results with your doctor to understand their full significance for your specific medical situation.
        </div>

        <!-- ===== FOOTER ===== -->
        <div class="footer">
            <p class="footer-text">
                Report prepared on {{ generated_at }}<br>
                {{ report.center_branding.name if report.center_branding else 'Your Imaging Center' }}
            </p>
        </div>
        """
