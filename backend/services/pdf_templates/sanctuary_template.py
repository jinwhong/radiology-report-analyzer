"""
Sanctuary Template - Reassurance First Design

Key features:
- Large status circle answering "Am I okay?" immediately
- Body systems grid with status indicators
- Warm but authoritative color palette (forest green, amber, terracotta)
- Personal letter from radiologist
- Clear next steps box
"""

from typing import Dict, Any, Optional
from .base_template import BaseTemplate, SHARED_CSS, get_status_svg


class SanctuaryTemplate(BaseTemplate):
    """Sanctuary: Reassurance-first patient report template"""

    # Color palette
    COLORS = {
        'primary': '#2D5A3D',      # Forest green - authority, health
        'secondary': '#1A365D',     # Navy - trust
        'accent': '#B8860B',        # Warm amber - attention
        'alert': '#C75B39',         # Terracotta - urgent (not red)
        'background': '#FAFAF8',    # Warm white
        'text': '#2D3748',          # Dark slate
        'text_secondary': '#718096', # Gray
        'card_bg': '#FFFFFF',
        'border': '#E2E8F0',
    }

    def get_css(self) -> str:
        return SHARED_CSS + f"""
        /* Sanctuary Theme */
        @page {{
            size: A4;
            margin: 0.5in 0.65in;
            background: {self.COLORS['background']};
        }}

        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: {self.COLORS['text']};
            background: {self.COLORS['background']};
            line-height: 1.6;
        }}

        /* Cover Page */
        .cover {{
            height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            padding: 60px 40px;
        }}

        .cover-logo {{
            width: 80px;
            height: 80px;
            background: {self.COLORS['primary']};
            border-radius: 50%;
            margin-bottom: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 32px;
            font-weight: 700;
        }}

        .cover-title {{
            font-family: 'Libre Baskerville', 'Georgia', serif;
            font-size: 32px;
            font-weight: 400;
            color: {self.COLORS['secondary']};
            margin-bottom: 16px;
            letter-spacing: -0.5px;
        }}

        .cover-patient {{
            font-size: 24px;
            font-weight: 500;
            color: {self.COLORS['text']};
            margin-bottom: 8px;
        }}

        .cover-date {{
            font-size: 14px;
            color: {self.COLORS['text_secondary']};
        }}

        .cover-center {{
            margin-top: 60px;
            font-size: 12px;
            color: {self.COLORS['text_secondary']};
        }}

        /* Results at a Glance Page */
        .glance-header {{
            text-align: center;
            margin-bottom: 32px;
        }}

        .glance-title {{
            font-family: 'Libre Baskerville', 'Georgia', serif;
            font-size: 24px;
            color: {self.COLORS['secondary']};
            margin-bottom: 8px;
        }}

        .glance-subtitle {{
            font-size: 14px;
            color: {self.COLORS['text_secondary']};
        }}

        /* Status Circle */
        .status-circle {{
            text-align: center;
            margin: 24px 0 32px 0;
        }}

        .status-circle svg {{
            max-width: 180px;
        }}

        .status-message {{
            font-size: 16px;
            color: {self.COLORS['text']};
            max-width: 500px;
            margin: 16px auto 0;
            line-height: 1.6;
        }}

        /* Body Systems Grid */
        .systems-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 12px;
            margin: 24px 0;
        }}

        .system-card {{
            background: {self.COLORS['card_bg']};
            border: 1px solid {self.COLORS['border']};
            border-radius: 8px;
            padding: 12px;
            text-align: center;
        }}

        .system-card--clear {{
            border-left: 3px solid {self.COLORS['primary']};
        }}

        .system-card--minor {{
            border-left: 3px solid {self.COLORS['accent']};
        }}

        .system-card--attention {{
            border-left: 3px solid {self.COLORS['alert']};
        }}

        .system-name {{
            font-size: 11px;
            font-weight: 600;
            color: {self.COLORS['text']};
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 4px;
        }}

        .system-status {{
            font-size: 10px;
            color: {self.COLORS['text_secondary']};
        }}

        .system-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
            margin-right: 4px;
        }}

        .dot-clear {{ background: {self.COLORS['primary']}; }}
        .dot-minor {{ background: {self.COLORS['accent']}; }}
        .dot-attention {{ background: {self.COLORS['alert']}; }}

        /* Next Steps Box */
        .next-steps {{
            background: #F0F7F4;
            border: 1px solid {self.COLORS['primary']};
            border-radius: 8px;
            padding: 20px;
            margin-top: 24px;
        }}

        .next-steps-title {{
            font-size: 14px;
            font-weight: 700;
            color: {self.COLORS['primary']};
            margin-bottom: 8px;
        }}

        .next-steps-content {{
            font-size: 13px;
            color: {self.COLORS['text']};
        }}

        /* Personal Letter */
        .letter {{
            padding: 40px 20px;
        }}

        .letter-greeting {{
            font-family: 'Libre Baskerville', 'Georgia', serif;
            font-size: 18px;
            color: {self.COLORS['secondary']};
            margin-bottom: 24px;
        }}

        .letter-body {{
            font-size: 12px;
            line-height: 1.8;
            color: {self.COLORS['text']};
        }}

        .letter-body p {{
            margin-bottom: 16px;
        }}

        .letter-signature {{
            margin-top: 32px;
        }}

        .letter-signature-name {{
            font-weight: 600;
            color: {self.COLORS['text']};
        }}

        .letter-signature-title {{
            font-size: 11px;
            color: {self.COLORS['text_secondary']};
        }}

        /* Body Region Details */
        .region-section {{
            margin-bottom: 24px;
            page-break-inside: avoid;
        }}

        .region-header {{
            background: {self.COLORS['primary']};
            color: white;
            padding: 10px 16px;
            border-radius: 6px 6px 0 0;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .region-header--minor {{
            background: {self.COLORS['accent']};
        }}

        .region-header--attention {{
            background: {self.COLORS['alert']};
        }}

        .region-name {{
            font-size: 14px;
            font-weight: 600;
        }}

        .region-status {{
            font-size: 11px;
            opacity: 0.9;
        }}

        .region-content {{
            background: {self.COLORS['card_bg']};
            border: 1px solid {self.COLORS['border']};
            border-top: none;
            border-radius: 0 0 6px 6px;
            padding: 16px;
        }}

        .finding-item {{
            margin-bottom: 16px;
            padding-bottom: 16px;
            border-bottom: 1px solid {self.COLORS['border']};
        }}

        .finding-item:last-child {{
            margin-bottom: 0;
            padding-bottom: 0;
            border-bottom: none;
        }}

        .finding-friendly {{
            font-size: 12px;
            color: {self.COLORS['text']};
            margin-bottom: 8px;
            line-height: 1.6;
        }}

        .finding-points {{
            margin: 8px 0;
            padding-left: 20px;
        }}

        .finding-points li {{
            font-size: 11px;
            color: {self.COLORS['text_secondary']};
            margin-bottom: 4px;
        }}

        .finding-action {{
            background: #FFF8E1;
            border-left: 3px solid {self.COLORS['accent']};
            padding: 10px 12px;
            font-size: 11px;
            color: {self.COLORS['text']};
            margin-top: 8px;
        }}

        .finding-action strong {{
            color: {self.COLORS['accent']};
        }}

        .finding-original {{
            font-size: 10px;
            color: {self.COLORS['text_secondary']};
            background: #F8FAFC;
            padding: 8px;
            border-radius: 4px;
            margin-top: 8px;
            font-style: italic;
        }}

        /* Normal findings list */
        .normal-list {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 8px;
        }}

        .normal-item {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 11px;
            color: {self.COLORS['text']};
        }}

        .normal-check {{
            color: {self.COLORS['primary']};
            font-weight: 700;
        }}

        /* Section titles */
        .section-title {{
            font-family: 'Libre Baskerville', 'Georgia', serif;
            font-size: 18px;
            color: {self.COLORS['secondary']};
            margin-bottom: 16px;
            padding-bottom: 8px;
            border-bottom: 2px solid {self.COLORS['primary']};
        }}

        /* Footer */
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid {self.COLORS['border']};
            font-size: 10px;
            color: {self.COLORS['text_secondary']};
            text-align: center;
        }}

        .disclaimer {{
            background: #F8FAFC;
            padding: 16px;
            border-radius: 6px;
            margin-top: 24px;
            font-size: 10px;
            color: {self.COLORS['text_secondary']};
            line-height: 1.6;
        }}

        .disclaimer strong {{
            color: {self.COLORS['text']};
        }}
        """

    def get_html(self) -> str:
        return """
        <!-- Cover Page -->
        <div class="cover">
            <div class="cover-logo">{{ report.center_branding.name[0] if report.center_branding else 'P' }}</div>
            <h1 class="cover-title">Your Whole Body MRI Results</h1>
            <p class="cover-patient">{{ report.patient.name }}</p>
            <p class="cover-date">{{ format_date(report.exam.date) }}</p>
            <p class="cover-center">
                {{ report.center_branding.name if report.center_branding else 'Your Imaging Center' }}<br>
                {{ report.center_branding.contact if report.center_branding else '' }}
            </p>
        </div>

        <div class="page-break"></div>

        <!-- Results at a Glance -->
        <div class="glance-header">
            <h2 class="glance-title">Your Results at a Glance</h2>
            <p class="glance-subtitle">A summary of your whole body MRI examination</p>
        </div>

        <!-- Status Circle -->
        <div class="status-circle">
            {% if status == 'all_clear' %}
            <svg width="180" height="180" viewBox="0 0 180 180">
                <circle cx="90" cy="90" r="85" fill="#E8F5E9" stroke="#2D5A3D" stroke-width="5"/>
                <text x="90" y="80" text-anchor="middle" font-size="48" fill="#2D5A3D" font-weight="bold">✓</text>
                <text x="90" y="110" text-anchor="middle" font-size="16" fill="#2D5A3D" font-weight="600">All Clear</text>
            </svg>
            <p class="status-message">
                Your whole body MRI shows no significant findings. Your body is functioning as it should.
            </p>
            {% elif status == 'minor_findings' %}
            <svg width="180" height="180" viewBox="0 0 180 180">
                <circle cx="90" cy="90" r="85" fill="#FFF8E1" stroke="#B8860B" stroke-width="5"/>
                <text x="90" y="80" text-anchor="middle" font-size="48" fill="#B8860B" font-weight="bold">i</text>
                <text x="90" y="110" text-anchor="middle" font-size="14" fill="#B8860B" font-weight="600">Minor Findings</text>
            </svg>
            <p class="status-message">
                Your whole body MRI found mostly healthy results, with {{ counts.minor + counts.attention }} item{{ 's' if counts.minor + counts.attention > 1 else '' }} worth discussing with your doctor.
            </p>
            {% else %}
            <svg width="180" height="180" viewBox="0 0 180 180">
                <circle cx="90" cy="90" r="85" fill="#FBE9E7" stroke="#C75B39" stroke-width="5"/>
                <text x="90" y="80" text-anchor="middle" font-size="48" fill="#C75B39" font-weight="bold">!</text>
                <text x="90" y="110" text-anchor="middle" font-size="13" fill="#C75B39" font-weight="600">Needs Attention</text>
            </svg>
            <p class="status-message">
                Your whole body MRI found {{ counts.attention }} item{{ 's' if counts.attention > 1 else '' }} that {{ 'need' if counts.attention > 1 else 'needs' }} follow-up. Please contact your healthcare provider.
            </p>
            {% endif %}
        </div>

        <!-- Body Systems Grid -->
        <div class="systems-grid">
            {% for region in ['brain', 'spine', 'chest', 'liver', 'kidneys', 'pelvis', 'abdomen'] %}
            {% set grade = compute_grade(region) %}
            {% set status_class = 'clear' if grade in ['A', 'A-'] else ('minor' if grade in ['B+', 'B', 'B-'] else 'attention') %}
            <div class="system-card system-card--{{ status_class }}">
                <span class="system-dot dot-{{ status_class }}"></span>
                <div class="system-name">{{ region|capitalize }}</div>
                <div class="system-status">
                    {% if grade in ['A', 'A-'] %}Normal{% elif grade in ['B+', 'B'] %}Minor Note{% else %}Review{% endif %}
                </div>
            </div>
            {% endfor %}
        </div>

        <!-- Next Steps Box -->
        <div class="next-steps">
            <div class="next-steps-title">Your Next Steps</div>
            <div class="next-steps-content">
                {% if status == 'all_clear' %}
                Continue with your regular healthcare routine. No additional follow-up is needed based on these results.
                {% elif status == 'minor_findings' %}
                Bring this report to your next doctor's appointment to discuss the noted findings. No urgent action is required.
                {% else %}
                Please contact your healthcare provider within the next few days to discuss these results and schedule any necessary follow-up.
                {% endif %}
            </div>
        </div>

        <div class="page-break"></div>

        <!-- Personal Letter -->
        <div class="letter">
            <p class="letter-greeting">Dear {{ report.patient.name.split()[0] }},</p>
            <div class="letter-body">
                <p>
                    Thank you for choosing us for your whole body MRI examination. We've carefully reviewed
                    every aspect of your scan, and I'm pleased to share your results with you.
                </p>
                <p>
                    {% if status == 'all_clear' %}
                    I'm happy to report that your scan shows no significant findings across all examined areas.
                    Your brain, spine, chest, abdominal organs, and pelvic structures all appear healthy and normal.
                    {% elif status == 'minor_findings' %}
                    Your scan shows largely healthy results across most areas. We did note a few minor findings
                    that are worth mentioning, though they are common and generally not cause for concern.
                    These are detailed in the following pages for you to review with your doctor.
                    {% else %}
                    Your scan revealed some findings that warrant further attention. While finding something
                    on a scan can be concerning, please know that early detection is often beneficial.
                    The detailed findings are explained in the following pages.
                    {% endif %}
                </p>
                <p>
                    Please don't hesitate to reach out if you have any questions about this report.
                    We're here to support you on your health journey.
                </p>
            </div>
            <div class="letter-signature">
                <p class="letter-signature-name">{{ report.exam.signed_by if report.exam.signed_by else 'Your Imaging Team' }}</p>
                <p class="letter-signature-title">Board Certified Radiologist</p>
            </div>
        </div>

        <div class="page-break"></div>

        <!-- Detailed Findings -->
        <h2 class="section-title">Your Detailed Results</h2>

        {% for region, findings in report.translated_findings.items() %}
        {% set grade = compute_grade(region) %}
        {% set header_class = '' if grade in ['A', 'A-'] else ('--minor' if grade in ['B+', 'B', 'B-'] else '--attention') %}

        <div class="region-section">
            <div class="region-header{{ header_class }}">
                <span class="region-name">{{ region|capitalize|replace('_', ' ') }}</span>
                <span class="region-status">
                    {% if grade in ['A', 'A-'] %}✓ Normal{% elif grade in ['B+', 'B'] %}○ Minor Note{% else %}! Review{% endif %}
                </span>
            </div>
            <div class="region-content">
                {% for finding in findings %}
                <div class="finding-item">
                    <p class="finding-friendly">{{ finding.patient_friendly_description }}</p>

                    {% if finding.key_points %}
                    <ul class="finding-points">
                        {% for point in finding.key_points %}
                        <li>{{ point }}</li>
                        {% endfor %}
                    </ul>
                    {% endif %}

                    {% if finding.recommended_action %}
                    <div class="finding-action">
                        <strong>Recommended:</strong> {{ finding.recommended_action }}
                    </div>
                    {% endif %}

                    <div class="finding-original">
                        <strong>Medical terminology:</strong> {{ finding.original_description }}
                    </div>
                </div>
                {% endfor %}
            </div>
        </div>
        {% endfor %}

        <!-- Disclaimer -->
        <div class="disclaimer">
            <strong>Important Notice:</strong> This report provides a simplified explanation of your medical
            imaging results. It should not replace consultation with your healthcare provider. Please discuss
            these results with your doctor to understand their significance for your specific medical situation.
        </div>

        <!-- Footer -->
        <div class="footer">
            <p>Report generated on {{ generated_at }}</p>
            <p>{{ report.center_branding.name if report.center_branding else 'Your Imaging Center' }} | {{ report.center_branding.contact if report.center_branding else '' }}</p>
        </div>
        """
