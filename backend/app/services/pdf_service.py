import io
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from backend.app.services.usage_service import usage_service
from backend.app.services.wellbeing_service import wellbeing_service


class PDFReportService:
    async def generate_user_report(
        self,
        user_id: str,
        user_name: str,
        location: str = "",
        institution: str = "",
    ) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
        story = []

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontSize=22,
            leading=26,
            textColor=colors.HexColor('#4f46e5'),
            spaceAfter=6
        )
        subtitle_style = ParagraphStyle(
            'ReportSubTitle',
            parent=styles['Normal'],
            fontSize=11,
            leading=14,
            textColor=colors.HexColor('#64748b'),
            spaceAfter=15
        )
        heading_style = ParagraphStyle(
            'SectionHead',
            parent=styles['Heading2'],
            fontSize=14,
            leading=18,
            textColor=colors.HexColor('#1e293b'),
            spaceBefore=12,
            spaceAfter=8
        )
        body_style = ParagraphStyle(
            'BodyText',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#334155')
        )

        # Header Title
        story.append(Paragraph("Resilify &bull; User Digital Wellbeing Report", title_style))
        story.append(Paragraph(f"AI Digital Wellbeing &amp; Resilience Platform | Generated on: {datetime.utcnow().strftime('%B %d, %Y')}", subtitle_style))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cbd5e1'), spaceAfter=15))

        # User Details Table
        wellbeing = await wellbeing_service.compute_user_wellbeing(user_id)
        summary = await usage_service.get_usage_summary(user_id)
        display_location = (location or "").strip() or "Not specified"

        meta_data = [
            [Paragraph("<b>User Name:</b>", body_style), Paragraph(user_name, body_style)],
            [Paragraph("<b>Location:</b>", body_style), Paragraph(display_location, body_style)],
            [Paragraph("<b>Wellbeing Score:</b>", body_style), Paragraph(f"<b>{wellbeing['overallScore']} / 100 ({wellbeing['category']})</b>", body_style)],
            [Paragraph("<b>Recorded Screen Time:</b>", body_style), Paragraph(f"{summary['totalHours']} Hours (Avg: {summary['weeklyAverageHours']} hrs/day)", body_style)],
            [Paragraph("<b>Most Active Platform:</b>", body_style), Paragraph(summary['mostUsedPlatform'], body_style)],
        ]
        meta_table = Table(meta_data, colWidths=[160, 360])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 15))

        # Component Factor Breakdown
        story.append(Paragraph("1. Digital Wellbeing Mathematical Components", heading_style))
        factors = wellbeing['factors']
        factor_data = [
            ["Metric Component", "Assigned Weight", "Score (0-100)"],
            ["Screen-Time Duration Control", "30%", f"{factors['screenTimeControl']}"],
            ["Usage Consistency & Routine", "20%", f"{factors['usageConsistency']}"],
            ["Goal Compliance Rate", "20%", f"{factors['goalAchievement']}"],
            ["Break & Eye Rest Frequency", "15%", f"{factors['breakFrequency']}"],
            ["Emotional Valence & Sentiment Balance", "15%", f"{factors['emotionalBalance']}"],
        ]
        factor_table = Table(factor_data, colWidths=[240, 140, 140])
        factor_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f1f5f9')]),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(factor_table)
        story.append(Spacer(1, 15))

        # Tailored Improvement Areas
        story.append(Paragraph("2. Targeted Behavioral Recommendations", heading_style))
        for area in wellbeing.get('improvementAreas', []):
            story.append(Paragraph(f"&bull; {area}", body_style))
            story.append(Spacer(1, 4))

        story.append(Spacer(1, 20))
        disclaimer_text = (
            "<b>Transparency &amp; Ethical Notice:</b> This report is generated algorithmically for personal digital wellbeing awareness. "
            "It does not represent a medical or psychiatric diagnosis. All underlying data was voluntarily submitted or synchronized by the user."
        )
        story.append(Paragraph(disclaimer_text, ParagraphStyle('Disc', parent=body_style, fontSize=8, leading=11, textColor=colors.HexColor('#94a3b8'))))

        doc.build(story)
        buffer.seek(0)
        return buffer

    # Backward-compatible method alias
    async def generate_student_report(self, user_id: str, user_name: str, institution: str = "") -> io.BytesIO:
        return await self.generate_user_report(user_id=user_id, user_name=user_name, location="", institution=institution)


pdf_report_service = PDFReportService()
