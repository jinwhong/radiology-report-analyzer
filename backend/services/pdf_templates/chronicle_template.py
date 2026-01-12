"""
Chronicle Template - Magazine Editorial Style

Key features:
- Premium keepsake quality
- Chapter-based organization
- Radiologist personal letter
- Narrative storytelling approach
- Elegant serif typography (Playfair Display, Source Serif Pro)
- Educational sidebars
"""

from typing import Dict, Any, Optional
from .base_template import BaseTemplate, SHARED_CSS


class ChronicleTemplate(BaseTemplate):
    """Chronicle: Magazine editorial patient report template"""

    # Color palette
    COLORS = {
        'primary': '#1F2937',       # Deep charcoal - sophisticated
        'accent': '#7C3AED',        # Purple - premium, unique
        'gold': '#C9A959',          # Gold - chapter numbers, callouts
        'success': '#2D5A3D',       # Forest green
        'attention': '#B45309',     # Warm brown
        'background': '#FFFEF5',    # Cream paper
        'text': '#1F2937',          # Near-black
        'text_secondary': '#6B7280', # Gray
        'border': '#E5E7EB',
    }

    def get_css(self) -> str:
        return SHARED_CSS + f"""
        /* Chronicle Theme - Magazine Editorial */
        @page {{
            size: A4;
            margin: 0.75in 0.9in;
            background: {self.COLORS['background']};
        }}

        @page :first {{
            margin: 0;
        }}

        body {{
            font-family: 'Source Serif Pro', 'Georgia', serif;
            color: {self.COLORS['text']};
            background: {self.COLORS['background']};
            line-height: 1.7;
            font-size: 11pt;
        }}

        /* Cover Page */
        .cover {{
            height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            padding: 80px;
            background: linear-gradient(180deg, {self.COLORS['background']} 0%, #F5F3EB 100%);
        }}

        .cover-accent {{
            width: 60px;
            height: 4px;
            background: {self.COLORS['gold']};
            margin-bottom: 32px;
        }}

        .cover-subtitle {{
            font-family: 'Inter', sans-serif;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 3px;
            color: {self.COLORS['accent']};
            margin-bottom: 16px;
        }}

        .cover-title {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 42px;
            font-weight: 400;
            color: {self.COLORS['primary']};
            line-height: 1.2;
            margin-bottom: 24px;
        }}

        .cover-patient {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 24px;
            font-style: italic;
            color: {self.COLORS['text_secondary']};
            margin-bottom: 48px;
        }}

        .cover-meta {{
            font-family: 'Inter', sans-serif;
            font-size: 11px;
            color: {self.COLORS['text_secondary']};
        }}

        .cover-meta p {{
            margin-bottom: 4px;
        }}

        /* Letter Page */
        .letter-page {{
            padding: 40px 0;
        }}

        .letter-header {{
            text-align: center;
            margin-bottom: 40px;
        }}

        .letter-portrait {{
            width: 80px;
            height: 80px;
            background: {self.COLORS['border']};
            border-radius: 50%;
            margin: 0 auto 16px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: {self.COLORS['text_secondary']};
            font-size: 32px;
        }}

        .letter-from {{
            font-family: 'Inter', sans-serif;
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 2px;
            color: {self.COLORS['text_secondary']};
        }}

        .letter-greeting {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 22px;
            font-style: italic;
            color: {self.COLORS['primary']};
            margin-bottom: 24px;
        }}

        .letter-body {{
            font-size: 12px;
            line-height: 1.9;
            color: {self.COLORS['text']};
            max-width: 540px;
            margin: 0 auto;
        }}

        .letter-body p {{
            margin-bottom: 18px;
            text-indent: 24px;
        }}

        .letter-body p:first-child {{
            text-indent: 0;
        }}

        .letter-signature {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid {self.COLORS['border']};
            text-align: right;
        }}

        .letter-signature-name {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 16px;
            font-style: italic;
            color: {self.COLORS['primary']};
        }}

        .letter-signature-title {{
            font-family: 'Inter', sans-serif;
            font-size: 10px;
            color: {self.COLORS['text_secondary']};
            margin-top: 4px;
        }}

        /* Contents Page */
        .contents {{
            padding: 40px 0;
        }}

        .contents-title {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 28px;
            color: {self.COLORS['primary']};
            margin-bottom: 32px;
            padding-bottom: 16px;
            border-bottom: 2px solid {self.COLORS['gold']};
        }}

        .contents-list {{
            list-style: none;
        }}

        .contents-item {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            padding: 12px 0;
            border-bottom: 1px dotted {self.COLORS['border']};
        }}

        .contents-chapter {{
            font-family: 'Inter', sans-serif;
            font-size: 10px;
            color: {self.COLORS['gold']};
            font-weight: 600;
            margin-right: 12px;
        }}

        .contents-name {{
            font-size: 14px;
            color: {self.COLORS['text']};
        }}

        .contents-page {{
            font-family: 'Inter', sans-serif;
            font-size: 11px;
            color: {self.COLORS['text_secondary']};
        }}

        /* Overview Spread */
        .overview {{
            padding: 40px 0;
        }}

        .overview-title {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 28px;
            color: {self.COLORS['primary']};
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

        .overview-stats {{
            background: #F9F8F4;
            padding: 24px;
            border-radius: 4px;
        }}

        .overview-stat {{
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid {self.COLORS['border']};
        }}

        .overview-stat:last-child {{
            border-bottom: none;
        }}

        .overview-stat-label {{
            font-family: 'Inter', sans-serif;
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: {self.COLORS['text_secondary']};
        }}

        .overview-stat-value {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 18px;
            color: {self.COLORS['primary']};
        }}

        .pull-quote {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 18px;
            font-style: italic;
            color: {self.COLORS['accent']};
            border-left: 3px solid {self.COLORS['gold']};
            padding-left: 20px;
            margin: 24px 0;
        }}

        /* Chapter Pages */
        .chapter {{
            page-break-before: always;
        }}

        .chapter-opener {{
            text-align: center;
            padding: 60px 0;
        }}

        .chapter-number {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 72px;
            font-weight: 400;
            color: {self.COLORS['gold']};
            line-height: 1;
            margin-bottom: 16px;
        }}

        .chapter-title {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 32px;
            color: {self.COLORS['primary']};
            margin-bottom: 16px;
        }}

        .chapter-summary {{
            font-size: 14px;
            color: {self.COLORS['text_secondary']};
            max-width: 400px;
            margin: 0 auto;
        }}

        .chapter-content {{
            columns: 2;
            column-gap: 32px;
            font-size: 11px;
            line-height: 1.8;
        }}

        .chapter-content p {{
            margin-bottom: 14px;
            text-align: justify;
        }}

        /* Inset Boxes */
        .inset-box {{
            break-inside: avoid;
            background: #F9F8F4;
            padding: 16px;
            margin: 16px 0;
            border-radius: 4px;
        }}

        .inset-box-title {{
            font-family: 'Inter', sans-serif;
            font-size: 9px;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            color: {self.COLORS['accent']};
            margin-bottom: 8px;
        }}

        .inset-box-content {{
            font-size: 10px;
            color: {self.COLORS['text']};
        }}

        /* Medical View Quote */
        .medical-view {{
            break-inside: avoid;
            background: white;
            border: 1px solid {self.COLORS['border']};
            padding: 16px;
            margin: 16px 0;
            font-size: 10px;
            font-style: italic;
            color: {self.COLORS['text_secondary']};
        }}

        .medical-view-label {{
            font-family: 'Inter', sans-serif;
            font-size: 8px;
            text-transform: uppercase;
            letter-spacing: 1px;
            font-style: normal;
            margin-bottom: 8px;
            color: {self.COLORS['text_secondary']};
        }}

        /* Finding Status */
        .finding-status {{
            display: inline-block;
            font-family: 'Inter', sans-serif;
            font-size: 9px;
            text-transform: uppercase;
            letter-spacing: 1px;
            padding: 4px 10px;
            border-radius: 3px;
            margin-bottom: 12px;
        }}

        .finding-status--normal {{
            background: #E8F5E9;
            color: {self.COLORS['success']};
        }}

        .finding-status--minor {{
            background: #FFF8E1;
            color: {self.COLORS['attention']};
        }}

        /* Path Forward Section */
        .path-forward {{
            padding: 40px 0;
        }}

        .path-forward-title {{
            font-family: 'Playfair Display', 'Georgia', serif;
            font-size: 28px;
            color: {self.COLORS['primary']};
            margin-bottom: 24px;
        }}

        .timeline {{
            position: relative;
            padding-left: 24px;
            border-left: 2px solid {self.COLORS['gold']};
        }}

        .timeline-item {{
            margin-bottom: 24px;
            position: relative;
        }}

        .timeline-item::before {{
            content: '';
            position: absolute;
            left: -29px;
            top: 4px;
            width: 10px;
            height: 10px;
            background: {self.COLORS['gold']};
            border-radius: 50%;
        }}

        .timeline-when {{
            font-family: 'Inter', sans-serif;
            font-size: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: {self.COLORS['accent']};
            margin-bottom: 4px;
        }}

        .timeline-what {{
            font-size: 13px;
            color: {self.COLORS['text']};
        }}

        /* Footer */
        .footer {{
            margin-top: 48px;
            padding-top: 24px;
            border-top: 1px solid {self.COLORS['border']};
            text-align: center;
        }}

        .footer-text {{
            font-family: 'Inter', sans-serif;
            font-size: 9px;
            color: {self.COLORS['text_secondary']};
        }}

        .disclaimer {{
            font-family: 'Inter', sans-serif;
            font-size: 9px;
            color: {self.COLORS['text_secondary']};
            background: #F9F8F4;
            padding: 16px;
            margin-bottom: 24px;
            text-align: left;
            line-height: 1.6;
        }}
        """

    def get_html(self) -> str:
        return """
        <!-- Cover Page -->
        <div class="cover">
            <div class="cover-accent"></div>
            <p class="cover-subtitle">A Complete Portrait of Your Health</p>
            <h1 class="cover-title">Your Whole Body<br>MRI Results</h1>
            <p class="cover-patient">{{ report.patient.name }}</p>
            <div class="cover-meta">
                <p>Examination Date: {{ format_date(report.exam.date) }}</p>
                <p>{{ report.center_branding.name if report.center_branding else 'Your Imaging Center' }}</p>
            </div>
        </div>

        <div class="page-break"></div>

        <!-- Letter from Radiologist -->
        <div class="letter-page">
            <div class="letter-header">
                <div class="letter-portrait">DR</div>
                <p class="letter-from">A Letter From Your Radiologist</p>
            </div>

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
                <p>
                    Wishing you continued good health.
                </p>
            </div>

            <div class="letter-signature">
                <p class="letter-signature-name">{{ report.exam.signed_by if report.exam.signed_by else 'Your Radiologist' }}</p>
                <p class="letter-signature-title">Board Certified Radiologist</p>
            </div>
        </div>

        <div class="page-break"></div>

        <!-- Contents -->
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

        <!-- The Big Picture -->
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
                    <div class="overview-stat">
                        <span class="overview-stat-label">Systems Examined</span>
                        <span class="overview-stat-value">{{ counts.total }}</span>
                    </div>
                    <div class="overview-stat">
                        <span class="overview-stat-label">Normal Findings</span>
                        <span class="overview-stat-value">{{ counts.clear }}</span>
                    </div>
                    <div class="overview-stat">
                        <span class="overview-stat-label">Points of Note</span>
                        <span class="overview-stat-value">{{ counts.minor + counts.attention }}</span>
                    </div>
                    <div class="overview-stat">
                        <span class="overview-stat-label">Overall Assessment</span>
                        <span class="overview-stat-value">{{ 'Healthy' if status == 'all_clear' else ('Good' if status == 'minor_findings' else 'Review') }}</span>
                    </div>
                </div>
            </div>
        </div>

        <!-- Body System Chapters -->
        {% set chapters = ['brain', 'spine', 'chest', 'abdomen', 'pelvis'] %}
        {% set roman = ['II', 'III', 'IV', 'V', 'VI'] %}

        {% for region in chapters %}
        {% set findings = report.translated_findings.get(region, []) %}
        {% set grade = compute_grade(region) %}

        <div class="chapter">
            <div class="chapter-opener">
                <div class="chapter-number">{{ roman[loop.index0] }}</div>
                <h2 class="chapter-title">Your {{ region|capitalize }}</h2>
                <p class="chapter-summary">
                    {% if grade in ['A', 'A-'] %}
                    Your {{ region }} examination shows healthy, normal findings.
                    {% else %}
                    We noted some findings in your {{ region }} worth discussing.
                    {% endif %}
                </p>
            </div>

            <div class="chapter-content">
                {% for finding in findings %}
                <div>
                    <span class="finding-status finding-status--{{ 'normal' if finding.urgency_level in ['normal', None] else 'minor' }}">
                        {{ 'Normal' if finding.urgency_level in ['normal', None] else 'Point of Note' }}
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

        <!-- Your Path Forward -->
        <div class="path-forward">
            <h2 class="path-forward-title">Your Path Forward</h2>

            <div class="timeline">
                {% if status == 'all_clear' %}
                <div class="timeline-item">
                    <p class="timeline-when">Continue As Planned</p>
                    <p class="timeline-what">Maintain your regular healthcare routine. No additional follow-up is needed based on these results.</p>
                </div>
                <div class="timeline-item">
                    <p class="timeline-when">Next Scan</p>
                    <p class="timeline-what">Consider your next whole body MRI in 12-24 months for ongoing preventive care.</p>
                </div>
                {% else %}
                {% for region, findings in report.translated_findings.items() %}
                    {% for finding in findings %}
                        {% if finding.recommended_action %}
                        <div class="timeline-item">
                            <p class="timeline-when">{{ region|capitalize }} Follow-Up</p>
                            <p class="timeline-what">{{ finding.recommended_action }}</p>
                        </div>
                        {% endif %}
                    {% endfor %}
                {% endfor %}
                <div class="timeline-item">
                    <p class="timeline-when">Ongoing Care</p>
                    <p class="timeline-what">Share this report with your primary care physician at your next appointment.</p>
                </div>
                {% endif %}
            </div>
        </div>

        <!-- Disclaimer -->
        <div class="disclaimer">
            <strong>Important Notice:</strong> This report provides a comprehensive but simplified explanation of your medical imaging results. It is designed to help you understand your health but should not replace consultation with your healthcare provider. Please discuss these results with your doctor to understand their full significance for your specific medical situation.
        </div>

        <!-- Footer -->
        <div class="footer">
            <p class="footer-text">
                Report prepared on {{ generated_at }}<br>
                {{ report.center_branding.name if report.center_branding else 'Your Imaging Center' }}
            </p>
        </div>
        """
