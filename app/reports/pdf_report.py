from datetime import datetime
from io import BytesIO
from typing import List, Dict, Optional
import uuid

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


class PDFReportGenerator:
    """Generate professional PDF reports for trademark analysis."""
    
    def __init__(self, logo_path: Optional[str] = None):
        self.logo_path = logo_path or "app/web/static/img/logo-impeerium.png"
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
        self.consultation_id = str(uuid.uuid4())[:8].upper()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles."""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#1e3a8a'),
            spaceAfter=20,
            alignment=TA_CENTER,
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#1e40af'),
            spaceAfter=12,
            spaceBefore=20,
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['BodyText'],
            fontSize=10,
            spaceAfter=10,
            alignment=TA_JUSTIFY,
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomSmall',
            parent=self.styles['BodyText'],
            fontSize=9,
            spaceAfter=8,
        ))
        
        self.styles.add(ParagraphStyle(
            name='TableCell',
            parent=self.styles['BodyText'],
            fontSize=7,
            spaceAfter=0,
            alignment=TA_LEFT,
        ))
    
    def _header(self, canvas, doc):
        """Draw header on each page."""
        canvas.saveState()
        
        # Logo (if available)
        if self.logo_path:
            try:
                canvas.drawImage(
                    self.logo_path,
                    1 * cm,
                    A4[1] - 2 * cm,
                    width=2 * cm,
                    height=2 * cm,
                    preserveAspectRatio=True,
                )
            except:
                pass  # Logo not available or error
        
        # Title
        canvas.setFont('Helvetica-Bold', 10)
        canvas.setFillColor(colors.HexColor('#1e3a8a'))
        canvas.drawString(3.5 * cm, A4[1] - 1.5 * cm, "Relatório de Análise de Anterioridade Marcária")
        
        # Line
        canvas.setStrokeColor(colors.HexColor('#3b82f6'))
        canvas.setLineWidth(2)
        canvas.line(1 * cm, A4[1] - 2.2 * cm, A4[0] - 1 * cm, A4[1] - 2.2 * cm)
        
        canvas.restoreState()
    
    def _footer(self, canvas, doc):
        """Draw footer on each page with centered confidentiality notice."""
        canvas.saveState()
        
        # Line
        canvas.setStrokeColor(colors.HexColor('#3b82f6'))
        canvas.setLineWidth(1)
        canvas.line(1 * cm, 2.5 * cm, A4[0] - 1 * cm, 2.5 * cm)
        
        # Confidentiality notice - centered
        canvas.setFont('Helvetica', 7)
        canvas.setFillColor(colors.gray)
        
        notice_lines = [
            "DOCUMENTO CONFIDENCIAL",
            "Este relatório foi gerado exclusivamente para análise preliminar de viabilidade marcária.",
            "Não constitui parecer jurídico definitivo.",
            "A decisão final depende de análise técnica especializada e do exame realizado pelo INPI.",
            "Uso restrito ao contratante."
        ]
        
        y_pos = 2.2 * cm
        for line in notice_lines:
            canvas.drawCentredString(A4[0] / 2, y_pos, line)
            y_pos -= 0.25 * cm
        
        # Page info - centered
        page_num = canvas.getPageNumber()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.gray)
        
        # Center all footer info
        footer_text = f"Consulta: {self.consultation_id} | Página {page_num} | Emitido: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        canvas.drawCentredString(A4[0] / 2, 0.5 * cm, footer_text)
        
        canvas.restoreState()

    def _header_footer(self, canvas, doc):
        """Draw both header and footer on each page."""
        self._header(canvas, doc)
        self._footer(canvas, doc)
        self._add_watermark(canvas, doc)
    
    def _add_watermark(self, canvas, doc):
        """Add CONFIDENTIAL watermark to each page."""
        canvas.saveState()
        
        # Set watermark properties
        canvas.setFont('Helvetica', 60)
        canvas.setFillColor(colors.HexColor('#e5e7eb'))
        
        # Rotate and position watermark
        canvas.translate(A4[0] / 2, A4[1] / 2)
        canvas.rotate(45)
        
        # Draw watermark text
        canvas.drawCentredString(0, 0, "CONFIDENCIAL")
        
        canvas.restoreState()
    
    def generate_report(
        self,
        query_text: str,
        results: List[Dict],
        risk_analysis: Dict,
        opinion: Optional[Dict] = None,
    ) -> BytesIO:
        """
        Generate complete PDF report in landscape format for better table readability.
        
        Returns:
            BytesIO containing the PDF data
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            rightMargin=1 * cm,
            leftMargin=1 * cm,
            topMargin=2.5 * cm,
            bottomMargin=3 * cm,
        )
        
        story = []
        
        # Page 1: Executive Summary
        story.extend(self._build_executive_summary(query_text, risk_analysis))
        
        # Page break
        story.append(PageBreak())
        
        # Page 2+: Results table
        story.extend(self._build_results_table(results))
        
        # Page break
        story.append(PageBreak())
        
        # Page: Preliminary opinion
        if opinion:
            story.extend(self._build_opinion_section(opinion))
        
        # Build PDF
        doc.build(
            story,
            onFirstPage=self._header,
            onLaterPages=self._header_footer,
        )
        
        buffer.seek(0)
        return buffer
    
    def _build_executive_summary(self, query_text: str, risk_analysis: Dict) -> List:
        """Build executive summary section with client-friendly language."""
        elements = []
        
        # Title
        elements.append(Paragraph("Resumo Executivo", self.styles['CustomTitle']))
        elements.append(Spacer(1, 0.5 * cm))
        
        # Client-friendly summary box
        elements.append(Paragraph(
            f"<b>Marca analisada:</b> {query_text}",
            self.styles['CustomBody']
        ))
        
        elements.append(Spacer(1, 0.3 * cm))
        
        # Date and consultation ID
        date_str = datetime.now().strftime("%d/%m/%Y às %H:%M")
        elements.append(Paragraph(
            f"<b>Data da análise:</b> {date_str}",
            self.styles['CustomBody']
        ))
        
        elements.append(Spacer(1, 0.3 * cm))
        
        elements.append(Paragraph(
            f"<b>Número da consulta:</b> {self.consultation_id}",
            self.styles['CustomBody']
        ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Risk assessment - client friendly
        risk_level = risk_analysis['risk_level']
        risk_score = risk_analysis['score']
        
        # Handle zero results case
        if risk_score == 10 and risk_level == "BAIXO":
            client_summary = "Nenhuma marca idêntica foi localizada na base consultada com os critérios informados."
        elif risk_level == "BAIXO":
            client_summary = "A marca apresenta boas perspectivas de registro. Não foram identificados conflitos significativos que impeçam o depósito."
        elif risk_level == "MODERADO":
            client_summary = "A marca apresenta alguns pontos de atenção que devem ser considerados. Recomenda-se avaliar ajustes antes do depósito."
        elif risk_level == "ATENÇÃO":
            client_summary = "A marca apresenta conflitos que requerem análise cuidadosa antes do depósito."
        elif risk_level == "ALTO":
            client_summary = "A marca apresenta riscos relevantes que podem dificultar o registro. Recomenda-se análise estratégica detalhada."
        else:  # CRÍTICO
            client_summary = "A marca apresenta riscos elevados que tornam o registro desafiador. Recomenda-se revisão jurídica aprofundada antes de prosseguir."
        
        elements.append(Paragraph(
            "<b>Avaliação Geral:</b>",
            self.styles['CustomHeading']
        ))
        elements.append(Paragraph(
            client_summary,
            self.styles['CustomBody']
        ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Risk level with color
        risk_color = self._get_risk_color(risk_level)
        display_risk_level = self._get_display_risk_level(risk_level)
        elements.append(Paragraph(
            f"<b>Nível de risco:</b> <font color='{risk_color}' size='12'>{display_risk_level}</font> (Score: {risk_score}/100)",
            self.styles['CustomBody']
        ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Key findings in client language
        if risk_analysis.get('reasons'):
            elements.append(Paragraph(
                "<b>Principais observações:</b>",
                self.styles['CustomHeading']
            ))
            for reason in risk_analysis['reasons']:
                elements.append(Paragraph(
                    f"• {reason}",
                    self.styles['CustomBody']
                ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Recommendation
        elements.append(Paragraph(
            "<b>Recomendação:</b>",
            self.styles['CustomHeading']
        ))
        elements.append(Paragraph(
            risk_analysis['recommendation'],
            self.styles['CustomBody']
        ))
        
        return elements
    
    def _build_results_table(self, results: List[Dict]) -> List:
        """Build results table section with landscape layout and improved readability."""
        elements = []
        
        elements.append(Paragraph("Resultados Encontrados", self.styles['CustomTitle']))
        elements.append(Spacer(1, 0.5 * cm))
        
        if not results:
            elements.append(Paragraph(
                "Nenhum resultado encontrado.",
                self.styles['CustomBody']
            ))
            return elements
        
        # Limit to 20 results for better readability
        display_results = results[:20]
        
        # Calculate column widths for landscape A4 (total width ~28cm with margins)
        # Marca: 28%, Classe: 7%, Titular: 28%, Status: 22%, Score: 7%, Risco: 8%
        total_width = 26 * cm  # landscape A4 width minus margins
        col_widths = [
            total_width * 0.28,  # Marca
            total_width * 0.07,  # Classe
            total_width * 0.28,  # Titular
            total_width * 0.22,  # Status
            total_width * 0.07,  # Score
            total_width * 0.08,  # Risco
        ]
        
        # Table data with Paragraph cells for text wrap
        table_data = [
            [
                Paragraph('<b>Marca</b>', self.styles['TableCell']),
                Paragraph('<b>Classe</b>', self.styles['TableCell']),
                Paragraph('<b>Titular</b>', self.styles['TableCell']),
                Paragraph('<b>Status</b>', self.styles['TableCell']),
                Paragraph('<b>Score</b>', self.styles['TableCell']),
                Paragraph('<b>Risco</b>', self.styles['TableCell']),
            ]
        ]
        
        for result in display_results:
            brand_name = str(result.get('brand_name') or '')[:45]  # Truncate to 45 chars
            nice_class = str(result.get('nice_class') or '')
            owner_name = str(result.get('owner_name') or '')[:45]  # Truncate to 45 chars
            status_text = str(result.get('status_text') or '')[:38]  # Truncate to 38 chars
            score = f"{result.get('score', 0):.1f}"
            risk_level = str(result.get('risk_level') or '')
            display_risk = "RISCO MUITO ELEVADO" if risk_level == "CRÍTICO" else risk_level
            
            table_data.append([
                Paragraph(brand_name, self.styles['TableCell']),
                Paragraph(nice_class, self.styles['TableCell']),
                Paragraph(owner_name, self.styles['TableCell']),
                Paragraph(status_text, self.styles['TableCell']),
                Paragraph(score, self.styles['TableCell']),
                Paragraph(display_risk, self.styles['TableCell']),
            ])
        
        # Create table with proportional widths
        table = Table(table_data, colWidths=col_widths, repeatRows=1)
        
        # Table style with improved spacing
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
            ('FONTSIZE', (0, 1), (-1, -1), 7),
            ('TOPPADDING', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.5 * cm))
        
        elements.append(Paragraph(
            f"Total de resultados: {len(results)} (exibindo os 20 mais relevantes)",
            self.styles['CustomSmall']
        ))
        
        return elements
    
    def _build_opinion_section(self, opinion: Dict) -> List:
        """Build preliminary opinion section."""
        elements = []
        
        elements.append(Paragraph("Parecer Preliminar", self.styles['CustomTitle']))
        elements.append(Spacer(1, 0.5 * cm))
        
        # Summary
        elements.append(Paragraph(
            "<b>Resumo:</b>",
            self.styles['CustomHeading']
        ))
        elements.append(Paragraph(
            opinion['summary'],
            self.styles['CustomBody']
        ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Legal risk
        elements.append(Paragraph(
            "<b>Risco Jurídico:</b>",
            self.styles['CustomHeading']
        ))
        elements.append(Paragraph(
            opinion['legal_risk'],
            self.styles['CustomBody']
        ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Main conflicts
        if opinion.get('main_conflicts'):
            elements.append(Paragraph(
                "<b>Principais Conflitos:</b>",
                self.styles['CustomHeading']
            ))
            for conflict in opinion['main_conflicts']:
                elements.append(Paragraph(
                    f"• {conflict}",
                    self.styles['CustomBody']
                ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Strengths
        if opinion.get('strengths'):
            elements.append(Paragraph(
                "<b>Pontos Favoráveis:</b>",
                self.styles['CustomHeading']
            ))
            for strength in opinion['strengths']:
                elements.append(Paragraph(
                    f"• {strength}",
                    self.styles['CustomBody']
                ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Weaknesses
        if opinion.get('weaknesses'):
            elements.append(Paragraph(
                "<b>Pontos Desfavoráveis:</b>",
                self.styles['CustomHeading']
            ))
            for weakness in opinion['weaknesses']:
                elements.append(Paragraph(
                    f"• {weakness}",
                    self.styles['CustomBody']
                ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Conclusion
        elements.append(Paragraph(
            "<b>Conclusão:</b>",
            self.styles['CustomHeading']
        ))
        elements.append(Paragraph(
            opinion['conclusion'],
            self.styles['CustomBody']
        ))
        
        elements.append(Spacer(1, 0.5 * cm))
        
        # Recommendation
        elements.append(Paragraph(
            "<b>Recomendação:</b>",
            self.styles['CustomHeading']
        ))
        elements.append(Paragraph(
            opinion['recommendation'],
            self.styles['CustomBody']
        ))
        
        return elements
    
    def _get_risk_color(self, risk_level: str) -> str:
        """Get hex color for risk level."""
        risk_level = risk_level.upper()
        if risk_level == "BAIXO":
            return "#22c55e"
        elif risk_level == "MODERADO":
            return "#eab308"
        elif risk_level == "ATENÇÃO":
            return "#f59e0b"
        elif risk_level == "ALTO":
            return "#f97316"
        elif risk_level == "CRÍTICO":
            return "#ef4444"
        return "#000000"
    
    def _get_display_risk_level(self, risk_level: str) -> str:
        """Get client-friendly display name for risk level."""
        risk_level = risk_level.upper()
        if risk_level == "CRÍTICO":
            return "RISCO MUITO ELEVADO"
        return risk_level


def generate_pdf_report(
    query_text: str,
    results: List[Dict],
    risk_analysis: Dict,
    opinion: Optional[Dict] = None,
    logo_path: Optional[str] = None,
) -> BytesIO:
    """
    Generate PDF report for trademark analysis.
    
    Args:
        query_text: The trademark that was searched
        results: List of search results
        risk_analysis: Risk analysis data
        opinion: Preliminary opinion data (optional)
        logo_path: Path to logo image file (optional)
    
    Returns:
        BytesIO containing the PDF data
    """
    generator = PDFReportGenerator(logo_path=logo_path)
    return generator.generate_report(query_text, results, risk_analysis, opinion)
