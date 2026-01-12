#!/usr/bin/env python3
"""
Generate Premium PDF Report Prototypes v3 - Font Variations.

This script generates three versions of the premium patient-friendly report,
using the Classic color theme with different professional font combinations:
- Chronicle: Playfair Display + Source Serif Pro + Cormorant Garamond (elegant editorial)
- Sentinel: Lora + Merriweather + EB Garamond (warm & trustworthy)
- Guardian: Libre Baskerville + Crimson Pro + Spectral (classic authority)

Usage:
    python -m services.pdf_templates.generate_prototypes

Output:
    - mvp_report/sample/chronicle_fonts.pdf
    - mvp_report/sample/sentinel_fonts.pdf
    - mvp_report/sample/guardian_fonts.pdf
"""

import os
import sys

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from services.pdf_templates.premium_template import PremiumTemplate


def generate_font_prototypes(output_dir: str = None):
    """Generate three font variation prototypes with Classic color theme"""

    if output_dir is None:
        # Default to mvp_report/sample/
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        output_dir = os.path.join(base_dir, "mvp_report", "sample")

    os.makedirs(output_dir, exist_ok=True)

    font_themes = [
        ("chronicle", "Playfair Display + Source Serif Pro + Cormorant Garamond", "Elegant editorial - magazine-style sophistication"),
        ("sentinel", "Lora + Merriweather + EB Garamond", "Warm & trustworthy - approachable yet professional"),
        ("guardian", "Libre Baskerville + Crimson Pro + Spectral", "Classic authority - institutional trust"),
    ]

    generated_files = []

    for font_name, fonts, description in font_themes:
        print(f"Generating {font_name} font theme...")
        print(f"  Fonts: {fonts}")
        print(f"  Style: {description}")
        try:
            template = PremiumTemplate(theme="classic", font_theme=font_name)
            output_path = os.path.join(output_dir, f"{font_name}_fonts.pdf")
            template.save_pdf(output_path)
            file_size = os.path.getsize(output_path) / 1024  # KB
            print(f"  Saved: {output_path} ({file_size:.1f} KB)")
            generated_files.append(output_path)
        except Exception as e:
            print(f"  Error generating {font_name}: {e}")
            raise

    return generated_files


def generate_color_prototypes(output_dir: str = None):
    """Generate three color theme prototypes with Chronicle fonts"""

    if output_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        output_dir = os.path.join(base_dir, "mvp_report", "sample")

    os.makedirs(output_dir, exist_ok=True)

    color_themes = [
        ("classic", "Charcoal/Purple/Gold on Cream - Original Chronicle style"),
        ("ocean", "Navy/Teal/Copper on Cool White - Clinical trust"),
        ("forest", "Forest Green/Amber/Bronze on Warm White - Reassuring warmth"),
    ]

    generated_files = []

    for theme_name, description in color_themes:
        print(f"Generating {theme_name} color theme...")
        print(f"  Style: {description}")
        try:
            template = PremiumTemplate(theme=theme_name, font_theme="chronicle")
            output_path = os.path.join(output_dir, f"{theme_name}_report.pdf")
            template.save_pdf(output_path)
            file_size = os.path.getsize(output_path) / 1024  # KB
            print(f"  Saved: {output_path} ({file_size:.1f} KB)")
            generated_files.append(output_path)
        except Exception as e:
            print(f"  Error generating {theme_name}: {e}")
            raise

    return generated_files


def generate_original_prototypes(output_dir: str = None):
    """Generate original three distinct prototypes (Sanctuary, Clarity, Chronicle)"""
    from services.pdf_templates.sanctuary_template import SanctuaryTemplate
    from services.pdf_templates.clarity_template import ClarityTemplate
    from services.pdf_templates.chronicle_template import ChronicleTemplate

    if output_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        output_dir = os.path.join(base_dir, "mvp_report", "sample")

    os.makedirs(output_dir, exist_ok=True)

    templates = [
        ("sanctuary", SanctuaryTemplate),
        ("clarity", ClarityTemplate),
        ("chronicle", ChronicleTemplate),
    ]

    generated_files = []

    for name, TemplateClass in templates:
        print(f"Generating {name} template...")
        try:
            template = TemplateClass()
            output_path = os.path.join(output_dir, f"{name}_report.pdf")
            template.save_pdf(output_path)
            file_size = os.path.getsize(output_path) / 1024  # KB
            print(f"  Saved: {output_path} ({file_size:.1f} KB)")
            generated_files.append(output_path)
        except Exception as e:
            print(f"  Error generating {name}: {e}")
            raise

    return generated_files


if __name__ == "__main__":
    print("=" * 60)
    print("Generating Premium PDF Report Prototypes v3")
    print("=" * 60)
    print()
    print("Font Variations (Classic Color Theme):")
    print("  - Chronicle: Elegant editorial magazines style")
    print("  - Sentinel: Warm, approachable, trustworthy")
    print("  - Guardian: Classic institutional authority")
    print()
    print("-" * 60)

    try:
        files = generate_font_prototypes()
        print()
        print("=" * 60)
        print(f"Successfully generated {len(files)} font variation PDF reports!")
        print("=" * 60)
        for f in files:
            print(f"  - {f}")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
