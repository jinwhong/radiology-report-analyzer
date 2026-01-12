"""
Clarity Template - Data Dashboard Style

Key features:
- A-F grading system for each body system
- Executive dashboard with metrics
- Findings matrix table
- Health-tech inspired design (Whoop/Superpower style)
- Optional dark mode
"""

from typing import Dict, Any, Optional
from .base_template import BaseTemplate, SHARED_CSS


class ClarityTemplate(BaseTemplate):
    """Clarity: Data dashboard patient report template"""

    # Color palette (Light mode)
    COLORS = {
        'primary': '#0F766E',       # Teal - health-tech
        'secondary': '#1E40AF',     # Deep blue - data confidence
        'success': '#059669',       # Green - A/B+ grades
        'warning': '#D97706',       # Amber - B-/C grades
        'alert': '#DC7B3C',         # Orange - attention (not red)
        'background': '#F8FAFC',    # Clean gray-white
        'card_bg': '#FFFFFF',
        'text': '#1E293B',          # Dark slate
        'text_secondary': '#64748B',
        'border': '#E2E8F0',
    }

    def get_css(self) -> str:
        return SHARED_CSS + f"""
        /* Clarity Theme - Data Dashboard */
        @page {{
            size: A4;
            margin: 0.5in 0.6in;
            background: {self.COLORS['background']};
        }}

        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: {self.COLORS['text']};
            background: {self.COLORS['background']};
            line-height: 1.5;
        }}

        /* Cover */
        .cover {{
            height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            background: linear-gradient(180deg, {self.COLORS['background']} 0%, #E2E8F0 100%);
        }}

        .cover-badge {{
            background: {self.COLORS['primary']};
            color: white;
            padding: 8px 20px;
            border-radius: 20px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 24px;
        }}

        .cover-title {{
            font-family: 'Space Grotesk', 'Inter', sans-serif;
            font-size: 36px;
            font-weight: 700;
            color: {self.COLORS['text']};
            letter-spacing: -1px;
            margin-bottom: 16px;
        }}

        .cover-patient {{
            font-size: 18px;
            color: {self.COLORS['text_secondary']};
            margin-bottom: 8px;
        }}

        .cover-date {{
            font-size: 14px;
            color: {self.COLORS['text_secondary']};
        }}

        /* Dashboard Header */
        .dashboard-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
            padding-bottom: 16px;
            border-bottom: 2px solid {self.COLORS['primary']};
        }}

        .dashboard-title {{
            font-family: 'Space Grotesk', 'Inter', sans-serif;
            font-size: 24px;
            font-weight: 700;
            color: {self.COLORS['text']};
        }}

        .dashboard-date {{
            font-size: 12px;
            color: {self.COLORS['text_secondary']};
        }}

        /* Overall Score */
        .score-hero {{
            text-align: center;
            padding: 32px;
            background: {self.COLORS['card_bg']};
            border-radius: 12px;
            border: 1px solid {self.COLORS['border']};
            margin-bottom: 24px;
        }}

        .score-label {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: {self.COLORS['text_secondary']};
            margin-bottom: 12px;
        }}

        .score-grade {{
            font-family: 'Space Grotesk', 'Inter', sans-serif;
            font-size: 72px;
            font-weight: 700;
            line-height: 1;
            margin-bottom: 12px;
        }}

        .score-grade--a {{ color: {self.COLORS['success']}; }}
        .score-grade--b {{ color: {self.COLORS['warning']}; }}
        .score-grade--c {{ color: {self.COLORS['alert']}; }}

        .score-summary {{
            font-size: 14px;
            color: {self.COLORS['text']};
            max-width: 400px;
            margin: 0 auto;
        }}

        /* Systems Grid */
        .systems-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 12px;
            margin-bottom: 24px;
        }}

        .system-card {{
            background: {self.COLORS['card_bg']};
            border: 1px solid {self.COLORS['border']};
            border-radius: 8px;
            padding: 16px;
            text-align: center;
        }}

        .system-grade {{
            font-family: 'Space Grotesk', 'Inter', sans-serif;
            font-size: 28px;
            font-weight: 700;
            margin-bottom: 4px;
        }}

        .system-grade--a {{ color: {self.COLORS['success']}; }}
        .system-grade--b {{ color: {self.COLORS['warning']}; }}
        .system-grade--c {{ color: {self.COLORS['alert']}; }}
        .system-grade--attention {{ color: {self.COLORS['alert']}; font-size: 11px; }}

        .system-name {{
            font-size: 11px;
            font-weight: 600;
            color: {self.COLORS['text']};
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .system-bar {{
            height: 4px;
            background: #E2E8F0;
            border-radius: 2px;
            margin-top: 8px;
            overflow: hidden;
        }}

        .system-bar-fill {{
            height: 100%;
            border-radius: 2px;
        }}

        .bar-fill--a {{ background: {self.COLORS['success']}; width: 100%; }}
        .bar-fill--b {{ background: {self.COLORS['warning']}; width: 75%; }}
        .bar-fill--c {{ background: {self.COLORS['alert']}; width: 50%; }}

        /* Metrics Panel */
        .metrics-panel {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 12px;
            margin-bottom: 24px;
        }}

        .metric-card {{
            background: {self.COLORS['card_bg']};
            border: 1px solid {self.COLORS['border']};
            border-radius: 8px;
            padding: 16px;
            text-align: center;
        }}

        .metric-value {{
            font-family: 'Space Grotesk', 'Inter', sans-serif;
            font-size: 32px;
            font-weight: 700;
            color: {self.COLORS['primary']};
            line-height: 1;
        }}

        .metric-label {{
            font-size: 10px;
            color: {self.COLORS['text_secondary']};
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-top: 4px;
        }}

        /* Findings Matrix */
        .matrix-section {{
            margin-bottom: 24px;
        }}

        .matrix-title {{
            font-family: 'Space Grotesk', 'Inter', sans-serif;
            font-size: 18px;
            font-weight: 700;
            color: {self.COLORS['text']};
            margin-bottom: 16px;
        }}

        .matrix-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 11px;
        }}

        .matrix-table th {{
            background: {self.COLORS['primary']};
            color: white;
            padding: 10px 12px;
            text-align: left;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            font-size: 10px;
        }}

        .matrix-table th:first-child {{
            border-radius: 6px 0 0 0;
        }}

        .matrix-table th:last-child {{
            border-radius: 0 6px 0 0;
        }}

        .matrix-table td {{
            padding: 10px 12px;
            border-bottom: 1px solid {self.COLORS['border']};
            vertical-align: top;
        }}

        .matrix-table tr:nth-child(even) {{
            background: #F8FAFC;
        }}

        .matrix-table tr:last-child td:first-child {{
            border-radius: 0 0 0 6px;
        }}

        .matrix-table tr:last-child td:last-child {{
            border-radius: 0 0 6px 0;
        }}

        .grade-badge {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-weight: 700;
            font-size: 11px;
        }}

        .grade-badge--a {{
            background: #ECFDF5;
            color: {self.COLORS['success']};
        }}

        .grade-badge--b {{
            background: #FFFBEB;
            color: {self.COLORS['warning']};
        }}

        .grade-badge--c {{
            background: #FFF7ED;
            color: {self.COLORS['alert']};
        }}

        /* System Deep Dive */
        .deep-dive {{
            margin-bottom: 24px;
            page-break-inside: avoid;
        }}

        .deep-dive-header {{
            display: flex;
            align-items: center;
            gap: 16px;
            margin-bottom: 16px;
        }}

        .deep-dive-grade {{
            font-family: 'Space Grotesk', 'Inter', sans-serif;
            font-size: 36px;
            font-weight: 700;
            width: 60px;
            text-align: center;
        }}

        .deep-dive-info {{
            flex: 1;
        }}

        .deep-dive-name {{
            font-size: 16px;
            font-weight: 700;
            color: {self.COLORS['text']};
            text-transform: capitalize;
        }}

        .deep-dive-summary {{
            font-size: 12px;
            color: {self.COLORS['text_secondary']};
        }}

        .deep-dive-content {{
            background: {self.COLORS['card_bg']};
            border: 1px solid {self.COLORS['border']};
            border-radius: 8px;
            padding: 16px;
        }}

        .finding-card {{
            padding: 12px 0;
            border-bottom: 1px solid {self.COLORS['border']};
        }}

        .finding-card:last-child {{
            border-bottom: none;
            padding-bottom: 0;
        }}

        .finding-description {{
            font-size: 12px;
            color: {self.COLORS['text']};
            margin-bottom: 8px;
        }}

        .finding-details {{
            font-size: 10px;
            color: {self.COLORS['text_secondary']};
            background: #F8FAFC;
            padding: 8px;
            border-radius: 4px;
        }}

        /* Action Plan */
        .action-plan {{
            margin-top: 32px;
        }}

        .action-title {{
            font-family: 'Space Grotesk', 'Inter', sans-serif;
            font-size: 18px;
            font-weight: 700;
            color: {self.COLORS['text']};
            margin-bottom: 16px;
        }}

        .action-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 12px;
        }}

        .action-column {{
            background: {self.COLORS['card_bg']};
            border: 1px solid {self.COLORS['border']};
            border-radius: 8px;
            overflow: hidden;
        }}

        .action-column-header {{
            padding: 10px 12px;
            font-size: 11px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .action-column--now .action-column-header {{
            background: {self.COLORS['alert']};
            color: white;
        }}

        .action-column--soon .action-column-header {{
            background: {self.COLORS['warning']};
            color: white;
        }}

        .action-column--routine .action-column-header {{
            background: {self.COLORS['success']};
            color: white;
        }}

        .action-column-content {{
            padding: 12px;
        }}

        .action-item {{
            font-size: 11px;
            color: {self.COLORS['text']};
            padding: 8px 0;
            border-bottom: 1px solid {self.COLORS['border']};
        }}

        .action-item:last-child {{
            border-bottom: none;
        }}

        .no-actions {{
            font-size: 11px;
            color: {self.COLORS['text_secondary']};
            font-style: italic;
        }}

        /* Footer */
        .footer {{
            margin-top: 40px;
            padding-top: 16px;
            border-top: 1px solid {self.COLORS['border']};
            font-size: 10px;
            color: {self.COLORS['text_secondary']};
            text-align: center;
        }}

        .disclaimer {{
            background: #F8FAFC;
            padding: 12px;
            border-radius: 6px;
            margin-bottom: 16px;
            font-size: 10px;
            color: {self.COLORS['text_secondary']};
        }}
        """

    def _get_overall_grade(self) -> str:
        """Calculate overall grade from system grades"""
        grades = []
        for region in ['brain', 'spine', 'chest', 'liver', 'kidneys', 'pelvis', 'abdomen']:
            grades.append(self.compute_system_grade(region))

        if 'Attention' in grades:
            return 'C'
        if any(g in ['C', 'B-'] for g in grades):
            return 'B'
        if any(g in ['B', 'B+'] for g in grades):
            return 'A-'
        return 'A'

    def get_html(self) -> str:
        return """
        <!-- Cover Page -->
        <div class="cover">
            <div class="cover-badge">Whole Body MRI Analysis</div>
            <h1 class="cover-title">BODY INTELLIGENCE REPORT</h1>
            <p class="cover-patient">{{ report.patient.name }}</p>
            <p class="cover-date">{{ format_date(report.exam.date) }}</p>
        </div>

        <div class="page-break"></div>

        <!-- Executive Dashboard -->
        <div class="dashboard-header">
            <h2 class="dashboard-title">Executive Dashboard</h2>
            <span class="dashboard-date">Exam: {{ format_date(report.exam.date) }}</span>
        </div>

        <!-- Overall Score -->
        {% set overall_grade = 'A' if status == 'all_clear' else ('A-' if counts.minor > 0 and counts.attention == 0 else 'B') %}
        <div class="score-hero">
            <div class="score-label">Your Overall Health Score</div>
            <div class="score-grade score-grade--{{ 'a' if overall_grade in ['A', 'A-'] else ('b' if overall_grade in ['B', 'B+', 'B-'] else 'c') }}">
                {{ overall_grade }}
            </div>
            <p class="score-summary">
                {% if overall_grade in ['A', 'A-'] %}
                Excellent results. Your whole body MRI shows healthy findings across all examined systems.
                {% elif overall_grade in ['B', 'B+', 'B-'] %}
                Good results overall with some minor findings to discuss with your healthcare provider.
                {% else %}
                Some findings require attention. Please review detailed results with your doctor.
                {% endif %}
            </p>
        </div>

        <!-- Systems Grid -->
        <div class="systems-grid">
            {% for region in ['brain', 'spine', 'chest', 'liver', 'kidneys', 'pelvis', 'abdomen'] %}
            {% set grade = compute_grade(region) %}
            {% set grade_class = 'a' if grade in ['A', 'A-'] else ('b' if grade in ['B+', 'B', 'B-'] else 'c') %}
            <div class="system-card">
                <div class="system-grade system-grade--{{ grade_class }}">{{ grade }}</div>
                <div class="system-name">{{ region|capitalize }}</div>
                <div class="system-bar">
                    <div class="system-bar-fill bar-fill--{{ grade_class }}"></div>
                </div>
            </div>
            {% endfor %}
        </div>

        <!-- Metrics Panel -->
        <div class="metrics-panel">
            <div class="metric-card">
                <div class="metric-value">{{ counts.total }}</div>
                <div class="metric-label">Systems Scanned</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{{ counts.clear }}</div>
                <div class="metric-label">All Clear</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{{ counts.minor }}</div>
                <div class="metric-label">Minor Notes</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{{ counts.attention }}</div>
                <div class="metric-label">Action Items</div>
            </div>
        </div>

        <div class="page-break"></div>

        <!-- Findings Matrix -->
        <div class="matrix-section">
            <h3 class="matrix-title">Findings Matrix</h3>
            <table class="matrix-table">
                <thead>
                    <tr>
                        <th>System</th>
                        <th>Grade</th>
                        <th>Finding</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>
                    {% for region, findings in report.translated_findings.items() %}
                    {% set grade = compute_grade(region) %}
                    {% set grade_class = 'a' if grade in ['A', 'A-'] else ('b' if grade in ['B+', 'B', 'B-'] else 'c') %}
                    {% for finding in findings %}
                    <tr>
                        <td><strong>{{ region|capitalize }}</strong></td>
                        <td><span class="grade-badge grade-badge--{{ grade_class }}">{{ grade }}</span></td>
                        <td>{{ finding.patient_friendly_description[:100] }}{% if finding.patient_friendly_description|length > 100 %}...{% endif %}</td>
                        <td>{{ finding.recommended_action if finding.recommended_action else 'None required' }}</td>
                    </tr>
                    {% endfor %}
                    {% endfor %}
                </tbody>
            </table>
        </div>

        <div class="page-break"></div>

        <!-- System Deep Dives -->
        <h3 class="matrix-title">System Details</h3>

        {% for region, findings in report.translated_findings.items() %}
        {% set grade = compute_grade(region) %}
        {% set grade_class = 'a' if grade in ['A', 'A-'] else ('b' if grade in ['B+', 'B', 'B-'] else 'c') %}

        <div class="deep-dive">
            <div class="deep-dive-header">
                <div class="deep-dive-grade system-grade--{{ grade_class }}">{{ grade }}</div>
                <div class="deep-dive-info">
                    <div class="deep-dive-name">{{ region|capitalize|replace('_', ' ') }}</div>
                    <div class="deep-dive-summary">
                        {{ findings|length }} finding{{ 's' if findings|length > 1 else '' }} reviewed
                    </div>
                </div>
            </div>
            <div class="deep-dive-content">
                {% for finding in findings %}
                <div class="finding-card">
                    <p class="finding-description">{{ finding.patient_friendly_description }}</p>
                    <div class="finding-details">
                        <strong>Clinical note:</strong> {{ finding.original_description }}
                    </div>
                </div>
                {% endfor %}
            </div>
        </div>
        {% endfor %}

        <!-- Action Plan -->
        <div class="action-plan">
            <h3 class="action-title">Your Action Plan</h3>
            <div class="action-grid">
                <div class="action-column action-column--now">
                    <div class="action-column-header">Schedule Now</div>
                    <div class="action-column-content">
                        {% set urgent_actions = [] %}
                        {% for region, findings in report.translated_findings.items() %}
                            {% for finding in findings %}
                                {% if finding.urgency_level in ['medium', 'high', 'critical'] and finding.recommended_action %}
                                    {% set _ = urgent_actions.append(finding.recommended_action) %}
                                {% endif %}
                            {% endfor %}
                        {% endfor %}
                        {% if urgent_actions %}
                            {% for action in urgent_actions %}
                            <div class="action-item">{{ action }}</div>
                            {% endfor %}
                        {% else %}
                            <div class="no-actions">No urgent actions needed</div>
                        {% endif %}
                    </div>
                </div>
                <div class="action-column action-column--soon">
                    <div class="action-column-header">Next 1-3 Months</div>
                    <div class="action-column-content">
                        {% set soon_actions = [] %}
                        {% for region, findings in report.translated_findings.items() %}
                            {% for finding in findings %}
                                {% if finding.urgency_level == 'low' and finding.recommended_action %}
                                    {% set _ = soon_actions.append(finding.recommended_action) %}
                                {% endif %}
                            {% endfor %}
                        {% endfor %}
                        {% if soon_actions %}
                            {% for action in soon_actions %}
                            <div class="action-item">{{ action }}</div>
                            {% endfor %}
                        {% else %}
                            <div class="no-actions">No actions in this timeframe</div>
                        {% endif %}
                    </div>
                </div>
                <div class="action-column action-column--routine">
                    <div class="action-column-header">Routine Care</div>
                    <div class="action-column-content">
                        <div class="action-item">Continue regular checkups</div>
                        <div class="action-item">Maintain healthy lifestyle</div>
                        <div class="action-item">Next scan as recommended</div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Disclaimer & Footer -->
        <div class="disclaimer">
            <strong>Important:</strong> This report summarizes your imaging results in an easy-to-understand format.
            Grades reflect the clinical significance of findings. Always discuss results with your healthcare provider.
        </div>

        <div class="footer">
            <p>Report generated on {{ generated_at }}</p>
            <p>{{ report.center_branding.name if report.center_branding else 'Your Imaging Center' }}</p>
        </div>
        """
