"""
PDF Templates Module

Premium patient-friendly report templates:

Main Template:
- PremiumTemplate: Merged Chronicle + Clarity with 3 color themes
  - Classic: Charcoal/Gold/Cream
  - Medical: Blue/Teal/White
  - Warm: Green/Amber/Warm White

Original Prototypes (for reference):
- Sanctuary: Reassurance-first with status circle
- Clarity: Data dashboard with A-F grades
- Chronicle: Magazine editorial with chapters
"""

from .base_template import BaseTemplate, TemplateStyle
from .premium_template import PremiumTemplate, COLOR_THEMES, FONT_THEMES
from .sanctuary_template import SanctuaryTemplate
from .clarity_template import ClarityTemplate
from .chronicle_template import ChronicleTemplate

__all__ = [
    'BaseTemplate',
    'TemplateStyle',
    'PremiumTemplate',
    'COLOR_THEMES',
    'FONT_THEMES',
    'SanctuaryTemplate',
    'ClarityTemplate',
    'ChronicleTemplate',
]
