from typing import Dict, Any, Optional, List
from datetime import datetime
import weasyprint
import tempfile
import os
from jinja2 import Template


class PatientFriendlyPDFGenerator:
    """Generates patient-friendly PDF reports from radiology data"""
    
    def __init__(self, anonymize: bool = False, include_original: bool = False):
        self.anonymize = anonymize
        self.include_original = include_original
        self.css_template = self._get_base_css()
        self.html_template = self._get_html_template()
    
    def _get_base_css(self) -> str:
        """Base CSS styles for patient-friendly reports"""
        return """
        @page {
            size: A4;
            margin: 0.5in 0.75in;
            @top-center {
                content: "Your Radiology Report";
                font-family: Helvetica, Arial, sans-serif;
                font-size: 11px;
                color: #6b7280;
                font-weight: 500;
            }
        }
        
        body {
            font-family: Helvetica, Arial, sans-serif;
            line-height: 1.5;
            color: #1f2937;
            font-size: 12px;
            font-weight: 400;
        }
        
        .header {
            text-align: center;
            background: linear-gradient(135deg, #f0f7ff 0%, #e0f0ff 100%);
            border-radius: 8px;
            padding: 16px 12px;
            margin-bottom: 16px;
            border: 1px solid #bfdbfe;
        }
        
        .title {
            font-size: 20px;
            font-weight: 700;
            color: #1e40af;
            margin-bottom: 8px;
            letter-spacing: -0.5px;
        }
        
        .subtitle {
            font-size: 16px;
            color: #64748b;
            font-weight: 500;
            margin-top: 4px;
        }
        
        .section {
            margin-bottom: 16px;
        }
        
        .section-title {
            font-size: 16px;
            font-weight: 700;
            color: #1e40af;
            margin-bottom: 8px;
            padding-bottom: 4px;
            border-bottom: 2px solid #bfdbfe;
            letter-spacing: -0.25px;
            page-break-after: avoid;
        }
        
        .patient-info {
            background: #f8fafc;
            padding: 14px;
            border-radius: 6px;
            margin-bottom: 16px;
            border: 1px solid #e2e8f0;
        }
        
        .info-row {
            display: flex;
            margin-bottom: 8px;
            align-items: baseline;
        }
        
        .info-label {
            font-weight: 600;
            width: 140px;
            color: #475569;
            font-size: 15px;
        }
        
        .info-value {
            color: #1f2937;
            font-weight: 500;
        }
        
        .finding-item {
            margin-bottom: 12px;
            padding: 14px;
            border-radius: 6px;
            background: white;
            border: 1px solid #e5e7eb;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
            border-left: 4px solid #3b82f6;
            page-break-inside: avoid;
        }
        
        .body-part {
            font-size: 16px;
            font-weight: 700;
            color: #1e40af;
            margin-bottom: 16px;
            text-transform: capitalize;
            letter-spacing: -0.25px;
        }
        
        .description {
            margin-bottom: 12px;
            line-height: 1.5;
            font-size: 12px;
            color: #374151;
        }
        
        .key-points {
            margin-top: 12px;
            background: #f8fafc;
            padding: 12px;
            border-radius: 6px;
            border-left: 3px solid #06b6d4;
        }
        
        .key-points-title {
            font-weight: 600;
            color: #0e7490;
            margin-bottom: 6px;
            font-size: 13px;
        }
        
        .key-points ul {
            margin: 0;
            padding-left: 20px;
        }
        
        .key-points li {
            margin-bottom: 4px;
            line-height: 1.5;
            color: #374151;
        }
        
        .what-this-means {
            margin-top: 12px;
            padding: 12px;
            background: #fef3c7;
            border-radius: 6px;
            border-left: 3px solid #f59e0b;
        }
        
        .what-this-means-title {
            font-weight: 600;
            color: #92400e;
            margin-bottom: 6px;
            font-size: 13px;
        }
        
        .severity {
            display: inline-block;
            padding: 6px 14px;
            border-radius: 20px;
            font-size: 13px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .severity-normal {
            background-color: #d1fae5;
            color: #065f46;
            border: 1px solid #a7f3d0;
        }
        
        .severity-mild {
            background-color: #fef3c7;
            color: #92400e;
            border: 1px solid #fde68a;
        }
        
        .severity-moderate {
            background-color: #fed7d7;
            color: #991b1b;
            border: 1px solid #fca5a5;
        }
        
        .severity-severe {
            background-color: #fecaca;
            color: #7f1d1d;
            border: 1px solid #f87171;
        }
        
        .impression-item {
            margin-bottom: 12px;
            padding: 14px;
            border-radius: 6px;
            background: white;
            border: 1px solid #e5e7eb;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
        }
        
        .urgency-low {
            border-left: 6px solid #10b981;
            background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
        }
        
        .urgency-medium {
            border-left: 6px solid #f59e0b;
            background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
        }
        
        .urgency-high {
            border-left: 6px solid #ef4444;
            background: linear-gradient(135deg, #fef2f2 0%, #fecaca 100%);
        }
        
        .urgency-critical {
            border-left: 6px solid #dc2626;
            background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%);
        }
        
        .follow-up-box {
            background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
            border: 2px solid #3b82f6;
            border-radius: 8px;
            padding: 16px;
            margin-top: 20px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        }
        
        .follow-up-title {
            font-size: 14px;
            font-weight: 700;
            color: #1e40af;
            margin-bottom: 8px;
            letter-spacing: -0.25px;
        }
        
        .follow-up-content {
            font-size: 12px;
            line-height: 1.5;
            color: #1f2937;
        }
        
        .footer {
            margin-top: 24px;
            padding-top: 16px;
            border-top: 1px solid #e5e7eb;
            font-size: 11px;
            color: #6b7280;
            text-align: center;
            line-height: 1.4;
        }
        
        .disclaimer {
            background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
            border: 1px solid #fbbf24;
            padding: 14px;
            border-radius: 8px;
            margin-top: 20px;
            font-size: 11px;
            line-height: 1.5;
            color: #1f2937;
        }
        
        .disclaimer-title {
            font-weight: 700;
            color: #92400e;
            margin-bottom: 8px;
        }
        
        .no-findings {
            text-align: center;
            color: #059669;
            font-size: 18px;
            font-weight: 600;
            padding: 32px 24px;
            background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
            border-radius: 12px;
            border: 1px solid #a7f3d0;
        }
        
        .original-text {
            margin-top: 12px;
            padding: 12px;
            background: #f8fafc;
            border-left: 3px solid #94a3b8;
            border-radius: 6px;
            font-style: italic;
            color: #64748b;
            font-size: 11px;
        }
        
        .original-label {
            font-weight: 600;
            color: #475569;
            margin-bottom: 6px;
            font-style: normal;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .anonymized {
            background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
            padding: 3px 8px;
            border-radius: 6px;
            font-style: italic;
            color: #64748b;
            border: 1px solid #cbd5e1;
        }
        
        .positive-finding {
            background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
            border-left: 6px solid #10b981;
        }
        
        .normal-finding {
            background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%);
            border-left: 6px solid #22c55e;
        }
        
        .attention-needed {
            background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
            border-left: 6px solid #f59e0b;
        }
        
        .summary-box {
            background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
            border: 2px solid #0ea5e9;
            border-radius: 8px;
            padding: 14px;
            margin-bottom: 16px;
        }
        
        .summary-title {
            font-size: 14px;
            font-weight: 700;
            color: #0c4a6e;
            margin-bottom: 12px;
            letter-spacing: -0.25px;
        }
        
        .summary-content {
            display: flex;
            flex-direction: column;
            gap: 16px;
        }
        
        .summary-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px 20px;
        }
        
        .summary-item {
            display: flex;
            flex-direction: column;
            gap: 4px;
        }
        
        .summary-label {
            font-size: 12px;
            font-weight: 600;
            color: #475569;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .summary-value {
            font-size: 14px;
            font-weight: 600;
            color: #1f2937;
            line-height: 1.4;
        }
        
        .normal-status {
            color: #059669;
            background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
            padding: 8px 12px;
            border-radius: 6px;
            border: 1px solid #a7f3d0;
        }
        
        .findings-status {
            color: #dc2626;
            background: linear-gradient(135deg, #fef2f2 0%, #fecaca 100%);
            padding: 8px 12px;
            border-radius: 6px;
            border: 1px solid #fca5a5;
        }
        
        .priority-routine {
            color: #059669;
            background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 14px;
        }
        
        .priority-follow-up {
            color: #d97706;
            background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 14px;
        }
        
        .priority-urgent {
            color: #dc2626;
            background: linear-gradient(135deg, #fef2f2 0%, #fecaca 100%);
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 14px;
        }
        
        .priority-critical {
            color: #7f1d1d;
            background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%);
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 14px;
            font-weight: 700;
        }
        
        .key-takeaways {
            background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%);
            border: 1px solid #bbf7d0;
            border-radius: 6px;
            padding: 12px;
            margin-top: 12px;
        }
        
        .takeaway-title {
            font-size: 14px;
            font-weight: 700;
            color: #14532d;
            margin-bottom: 8px;
        }
        
        .takeaway-list {
            margin: 0;
            padding-left: 20px;
            list-style-type: none;
        }
        
        .takeaway-list li {
            position: relative;
            margin-bottom: 4px;
            padding-left: 16px;
            color: #166534;
            font-weight: 500;
            line-height: 1.5;
        }
        
        .takeaway-list li:before {
            content: "✓";
            position: absolute;
            left: 0;
            color: #22c55e;
            font-weight: bold;
        }
        
        .clinical-reason {
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            padding: 14px;
            border-radius: 6px;
            border-left: 3px solid #3b82f6;
            font-size: 12px;
            line-height: 1.5;
            color: #374151;
            margin-top: 8px;
        }
        
        .section-icon {
            display: inline-block;
            margin-right: 8px;
            font-size: 22px;
        }
        
        .visual-separator {
            height: 1px;
            background: linear-gradient(90deg, #3b82f6 0%, #60a5fa 50%, #3b82f6 100%);
            border-radius: 1px;
            margin: 16px 0;
            opacity: 0.3;
        }
        
        .body-part-section {
            margin-bottom: 16px;
        }
        
        .body-part-header {
            font-size: 16px;
            font-weight: 700;
            color: #1e40af;
            background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
            padding: 10px 12px;
            border-radius: 6px;
            margin-bottom: 8px;
            border-left: 4px solid #3b82f6;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            display: flex;
            align-items: center;
            page-break-after: avoid;
        }
        
        .body-part-icon {
            font-size: 24px;
            margin-right: 12px;
        }
        
        .sub-region-section {
            margin-bottom: 12px;
            margin-left: 12px;
        }
        
        .sub-region-header {
            font-size: 14px;
            font-weight: 700;
            color: #1f2937;
            background: #f1f5f9;
            padding: 8px 12px;
            border-radius: 4px;
            margin-bottom: 6px;
            border-left: 3px solid #475569;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
            border: 1px solid #cbd5e1;
            page-break-after: avoid;
        }
        
        .sub-region-findings {
            margin-left: 8px;
        }
        
        .sub-region-findings .finding-item {
            margin-bottom: 8px;
            margin-left: 0;
        }
        
        .ungrouped-findings .finding-item {
            margin-left: 12px;
        }
        """
    
    def _get_html_template(self) -> str:
        """HTML template for patient-friendly reports"""
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Your Radiology Report</title>
            <style>{{ css }}</style>
        </head>
        <body>
            <div class="header">
                <div class="title">Your Radiology Report</div>
                <div class="subtitle">Easy-to-understand results from your medical imaging</div>
            </div>
            
            <div class="section">
                <div class="patient-info">
                    <div class="info-row">
                        <span class="info-label">Patient:</span>
                        <span class="info-value">{{ patient.name or 'Not specified' }}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Date of Birth:</span>
                        <span class="info-value">{{ patient.dob or 'Not specified' }}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Exam Type:</span>
                        <span class="info-value">{{ exam.type or 'Not specified' }}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Exam Date:</span>
                        <span class="info-value">{{ exam.date or 'Not specified' }}</span>
                    </div>
                </div>
            </div>
            
            <!-- Summary Section -->
            <div class="section">
                <div class="summary-box">
                    <div class="summary-title">📋 Summary at a Glance</div>
                    <div class="summary-content">
                        <div class="summary-grid">
                            <div class="summary-item">
                                <div class="summary-label">Body Parts Examined:</div>
                                <div class="summary-value">{{ summary_data.body_parts_examined }}</div>
                            </div>
                            
                            <div class="summary-item">
                                <div class="summary-label">Next Steps:</div>
                                <div class="summary-value">{{ summary_data.next_steps }}</div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            {% if clinical_info.reason %}
            <div class="section">
                <div class="section-title">🏥 Why This Scan Was Ordered</div>
                <div class="clinical-reason">{{ clinical_info.reason }}</div>
            </div>
            {% endif %}
            
            <div class="section">
                <div class="section-title">🔍 What We Found</div>
                
                {% if translated_findings %}
                    {% for body_part, grouped_findings in translated_findings.items() %}
                    <div class="body-part-section">
                        <div class="body-part-header">
                            <span class="body-part-icon">🏥</span>
                            {{ body_part.title() }}
                        </div>
                        
                        {% for sub_region, findings in grouped_findings.items() %}
                            {% if sub_region == '_ungrouped' %}
                                <!-- Findings without sub-region -->
                                <div class="ungrouped-findings">
                                    {% for finding in findings %}
                                    <div class="finding-item">
                                        <div class="description">{{ finding.patient_friendly_description }}</div>
                                        
                                        {% if finding.key_points %}
                                        <div class="key-points">
                                            <div class="key-points-title">Key Points:</div>
                                            <ul>
                                                {% for point in finding.key_points %}
                                                <li>{{ point }}</li>
                                                {% endfor %}
                                            </ul>
                                        </div>
                                        {% endif %}
                                        
                                        {% if include_original and finding.original_description %}
                                        <div class="original-text">
                                            <div class="original-label">Original medical text:</div>
                                            {{ finding.original_description }}
                                        </div>
                                        {% endif %}
                                    </div>
                                    {% endfor %}
                                </div>
                            {% else %}
                                <!-- Findings grouped by sub-region -->
                                <div class="sub-region-section">
                                    <div class="sub-region-header">
                                        <strong>📍 {{ sub_region }}</strong>
                                    </div>
                                    
                                    <div class="sub-region-findings">
                                        {% for finding in findings %}
                                        <div class="finding-item">
                                            <div class="description">{{ finding.patient_friendly_description }}</div>
                                            
                                            {% if finding.key_points %}
                                            <div class="key-points">
                                                <div class="key-points-title">Key Points:</div>
                                                <ul>
                                                    {% for point in finding.key_points %}
                                                    <li>{{ point }}</li>
                                                    {% endfor %}
                                                </ul>
                                            </div>
                                            {% endif %}
                                            
                                            {% if include_original and finding.original_description %}
                                            <div class="original-text">
                                                <div class="original-label">Original medical text:</div>
                                                {{ finding.original_description }}
                                            </div>
                                            {% endif %}
                                        </div>
                                        {% endfor %}
                                    </div>
                                </div>
                            {% endif %}
                        {% endfor %}
                    </div>
                    {% endfor %}
                {% else %}
                    <div class="no-findings">
                        <strong>No specific findings described in patient-friendly terms yet.</strong><br>
                        The original medical report contains technical details that may need translation.
                    </div>
                {% endif %}
            </div>
            
            {% if enhanced_impressions %}
            <div class="section">
                <div class="section-title">💡 What This Means for You</div>
                
                {% for impression in enhanced_impressions %}
                <div class="impression-item urgency-{{ impression.urgency_level }}">
                    <div>{{ impression.enhanced_text }}</div>
                    
                    {% if impression.requires_follow_up %}
                    <div style="margin-top: 10px;">
                        <strong>Follow-up needed:</strong> 
                        {% if impression.follow_up_timeframe %}
                            {{ impression.follow_up_timeframe }}
                        {% else %}
                            Yes, please discuss with your doctor
                        {% endif %}
                    </div>
                    {% endif %}
                    
                    {% if impression.recommendations %}
                    <div style="margin-top: 10px;">
                        <strong>Recommendations:</strong>
                        <ul>
                            {% for rec in impression.recommendations %}
                            <li>{{ rec }}</li>
                            {% endfor %}
                        </ul>
                    </div>
                    {% endif %}
                </div>
                {% endfor %}
            </div>
            {% endif %}
            
            {% if follow_up_summary %}
            <div class="follow-up-box">
                <div class="follow-up-title">📅 Next Steps</div>
                <div class="follow-up-content">{{ follow_up_summary }}</div>
            </div>
            {% endif %}
            
            <div class="disclaimer">
                <strong>Important Notice:</strong> This report provides a simplified explanation of your medical imaging results. 
                It should not replace consultation with your healthcare provider. Please discuss these results with your doctor 
                to understand their significance for your specific medical situation and to determine appropriate next steps.
            </div>
            
            <div class="footer">
                Report generated on {{ generation_date }}<br>
                For questions about this report, please contact your healthcare provider.
            </div>
        </body>
        </html>
        """
    
    def _group_findings_by_subregion(self, findings: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Group findings by sub_region within a body part"""
        grouped = {}
        ungrouped = []
        
        for finding in findings:
            # Handle both translated findings and original findings structure
            sub_region = finding.get('sub_region')
            if sub_region:
                if sub_region not in grouped:
                    grouped[sub_region] = []
                grouped[sub_region].append(finding)
            else:
                ungrouped.append(finding)
        
        # Add ungrouped findings without sub-region header
        if ungrouped:
            grouped['_ungrouped'] = ungrouped
        
        return grouped
    
    def generate_pdf(self, report_data: Dict[str, Any]) -> bytes:
        """Generate patient-friendly PDF from report data"""
        
        # Anonymize data if requested
        if self.anonymize:
            report_data = self._anonymize_data(report_data)
        
        # Process translated_findings to include sub-region grouping
        translated_findings = report_data.get('translated_findings', {})
        original_findings = report_data.get('findings', {})
        processed_findings = {}
        
        for body_part, findings in translated_findings.items():
            # Check if translated findings have sub_region data
            has_subregion_data = any(finding.get('sub_region') for finding in findings)
            
            if not has_subregion_data and body_part in original_findings:
                # Fallback: use original findings sub_region data for translated findings
                original_findings_list = original_findings[body_part]
                enhanced_findings = []
                
                for i, translated_finding in enumerate(findings):
                    # Create enhanced finding with sub_region from original
                    enhanced_finding = dict(translated_finding)
                    if i < len(original_findings_list):
                        enhanced_finding['sub_region'] = original_findings_list[i].get('sub_region')
                    enhanced_findings.append(enhanced_finding)
                
                processed_findings[body_part] = self._group_findings_by_subregion(enhanced_findings)
            else:
                # Use translated findings as-is (they already have sub_region data)
                processed_findings[body_part] = self._group_findings_by_subregion(findings)
            
        # If no translated findings, try to use original findings for structure
        if not processed_findings:
            for body_part, findings in original_findings.items():
                # Convert original findings to translated format for template compatibility
                converted_findings = []
                for finding in findings:
                    converted_finding = {
                        'patient_friendly_description': finding.get('description', ''),
                        'original_description': finding.get('description', ''),
                        'sub_region': finding.get('sub_region'),
                        'key_points': []
                    }
                    converted_findings.append(converted_finding)
                processed_findings[body_part] = self._group_findings_by_subregion(converted_findings)
        
        # Prepare template data
        template_data = {
            'css': self.css_template,
            'patient': report_data.get('patient', {}),
            'exam': report_data.get('exam', {}),
            'clinical_info': report_data.get('clinical_info', {}),
            'translated_findings': processed_findings,
            'enhanced_impressions': report_data.get('enhanced_impressions', []),
            'follow_up_summary': self._generate_follow_up_summary(report_data),
            'summary_data': self._generate_summary_data(report_data),
            'generation_date': datetime.now().strftime('%B %d, %Y at %I:%M %p'),
            'include_original': self.include_original,
            'anonymized': self.anonymize
        }
        
        # Render HTML
        template = Template(self.html_template)
        html_content = template.render(**template_data)
        
        # Generate PDF
        pdf_bytes = weasyprint.HTML(string=html_content).write_pdf()
        return pdf_bytes
    
    def _generate_follow_up_summary(self, report_data: Dict[str, Any]) -> str:
        """Generate a summary of follow-up requirements"""
        enhanced_impressions = report_data.get('enhanced_impressions', [])
        
        if not enhanced_impressions:
            return "Please discuss these results with your healthcare provider."
        
        follow_ups = [imp for imp in enhanced_impressions if imp.get('requires_follow_up', False)]
        
        if not follow_ups:
            return "No immediate follow-up required based on current findings. Continue with routine care as recommended by your doctor."
        
        # Categorize by urgency
        critical = [imp for imp in follow_ups if imp.get('urgency_level') == 'critical']
        high = [imp for imp in follow_ups if imp.get('urgency_level') == 'high']
        medium = [imp for imp in follow_ups if imp.get('urgency_level') == 'medium']
        low = [imp for imp in follow_ups if imp.get('urgency_level') == 'low']
        
        summary_parts = []
        
        if critical:
            summary_parts.append("⚠️ <strong>Urgent attention needed</strong> - Contact your doctor immediately")
        elif high:
            summary_parts.append("🔴 <strong>Prompt follow-up recommended</strong> - Schedule appointment soon")
        elif medium:
            summary_parts.append("🟡 <strong>Follow-up needed</strong> - Schedule appointment within recommended timeframe")
        elif low:
            summary_parts.append("🟢 <strong>Routine follow-up</strong> - Schedule as recommended by your doctor")
        
        return " • ".join(summary_parts)
    
    def _generate_summary_data(self, report_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary data for at-a-glance overview"""
        
        translated_findings = report_data.get('translated_findings', {})
        enhanced_impressions = report_data.get('enhanced_impressions', [])
        findings = report_data.get('findings', {})
        summary = report_data.get('summary', {})
        
        # Generate body parts examined list
        body_parts = []
        if translated_findings:
            body_parts = list(translated_findings.keys())
        elif findings:
            body_parts = list(findings.keys())
        
        # Format body parts list
        if not body_parts:
            body_parts_examined = "Not specified"
        elif len(body_parts) == 1:
            body_parts_examined = body_parts[0].title()
        elif len(body_parts) == 2:
            body_parts_examined = f"{body_parts[0].title()} and {body_parts[1].title()}"
        else:
            body_parts_examined = ", ".join([part.title() for part in body_parts[:-1]]) + f", and {body_parts[-1].title()}"
        
        # Determine next steps based on enhanced impressions and findings
        follow_ups = [imp for imp in enhanced_impressions if imp.get('requires_follow_up', False)]
        has_abnormal_findings = summary.get('abnormal_findings', 0) > 0
        
        if enhanced_impressions:
            urgency_levels = [imp.get('urgency_level', 'low') for imp in enhanced_impressions]
            
            if 'critical' in urgency_levels:
                next_steps = "Contact doctor immediately"
            elif 'high' in urgency_levels:
                next_steps = "Schedule appointment within days"
            elif 'medium' in urgency_levels or follow_ups:
                next_steps = "Schedule follow-up appointment"
            else:
                next_steps = "Continue routine care"
        elif has_abnormal_findings:
            next_steps = "Discuss results with doctor"
        else:
            next_steps = "Continue routine care"
        
        return {
            'body_parts_examined': body_parts_examined,
            'next_steps': next_steps
        }
    
    def _anonymize_data(self, report_data: Dict[str, Any]) -> Dict[str, Any]:
        """Anonymize sensitive patient and hospital information"""
        import copy
        
        # Deep copy to avoid modifying original data
        anonymized_data = copy.deepcopy(report_data)
        
        # Anonymize patient info
        if 'patient' in anonymized_data:
            patient = anonymized_data['patient']
            if 'name' in patient:
                patient['name'] = 'Anonymized'
            if 'dob' in patient:
                patient['dob'] = 'Anonymized'
            if 'mrn' in patient:
                patient['mrn'] = 'Anonymized'
            if 'id' in patient:
                patient['id'] = 'Anonymized'
        
        # Anonymize exam info
        if 'exam' in anonymized_data:
            exam = anonymized_data['exam']
            if 'location' in exam:
                exam['location'] = 'Anonymized'
            if 'referring_physician' in exam:
                exam['referring_physician'] = 'Anonymized'
            if 'signed_by' in exam:
                exam['signed_by'] = 'Anonymized'
        
        # Anonymize metadata
        if '_metadata' in anonymized_data:
            metadata = anonymized_data['_metadata']
            if 'original_filename' in metadata:
                # Keep file extension but anonymize name
                ext = metadata['original_filename'].split('.')[-1] if '.' in metadata['original_filename'] else 'pdf'
                metadata['original_filename'] = f'anonymized_report.{ext}'
        
        return anonymized_data


async def generate_patient_friendly_pdf(
    report_data: Dict[str, Any],
    anonymize: bool = False,
    include_original: bool = False
) -> bytes:
    """
    Generate a patient-friendly PDF report
    
    Args:
        report_data: Enhanced report data containing patient info, findings, and translations
        anonymize: Whether to anonymize patient information
        include_original: Whether to include original medical text alongside translations
        
    Returns:
        PDF content as bytes
    """
    generator = PatientFriendlyPDFGenerator(anonymize=anonymize, include_original=include_original)
    return generator.generate_pdf(report_data)