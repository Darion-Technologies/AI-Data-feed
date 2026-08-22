"""Generates realistic, complex test PDFs with tables, headers, forms, and multi-page content."""

import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors


def generate_test_pdf(output_path: str = "sample_financial_report.pdf") -> str:
    """Generates a complex multi-page financial & invoice PDF for testing."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    title_style = styles["Heading1"]
    title_style.textColor = colors.HexColor("#1F497D")
    title_style.fontSize = 18

    h2_style = styles["Heading2"]
    h2_style.textColor = colors.HexColor("#2C3E50")
    h2_style.fontSize = 14

    body_style = styles["Normal"]
    body_style.fontSize = 10
    body_style.leading = 14

    story = []

    # Page 1: Header, Key-Value Metadata, and Financial Statement Table
    story.append(Paragraph("Acme Global Technologies - Annual Financial Audit", title_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph("This document provides complete audited financial statements for FY2025-2026.", body_style))
    story.append(Spacer(1, 10))

    # Key-Value metadata block
    story.append(Paragraph("<b>Report ID:</b> AUD-2026-9921", body_style))
    story.append(Paragraph("<b>Audit Date:</b> 2026-08-22", body_style))
    story.append(Paragraph("<b>Auditor:</b> Ernst & Price LLP", body_style))
    story.append(Paragraph("<b>Company Status:</b> Active Enterprise", body_style))
    story.append(Paragraph("<b>Total Assets:</b> $128,450,000.00", body_style))
    story.append(Spacer(1, 15))

    story.append(Paragraph("Consolidated Revenue & Operational Income (USD in Millions)", h2_style))
    story.append(Spacer(1, 8))

    table_data_1 = [
        ["Quarter", "Cloud AI Revenue", "Enterprise SaaS", "Hardware", "Operating Cost", "Net Margin (%)"],
        ["Q1 2025", "$24.5M", "$18.2M", "$8.1M", "$32.4M", "24.8%"],
        ["Q2 2025", "$29.1M", "$19.5M", "$7.8M", "$35.1M", "26.3%"],
        ["Q3 2025", "$35.8M", "$21.0M", "$9.2M", "$39.0M", "28.5%"],
        ["Q4 2025", "$42.4M", "$23.8M", "$10.5M", "$43.2M", "31.2%"],
        ["Full Year", "$131.8M", "$82.5M", "$35.6M", "$149.7M", "27.7%"]
    ]

    t1 = Table(table_data_1, colWidths=[80, 100, 100, 75, 95, 80])
    t1.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1F497D")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('BACKGROUND', (0, 1), (-1, -2), colors.HexColor("#F8F9FA")),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
    ]))
    story.append(t1)
    story.append(Spacer(1, 15))

    story.append(Paragraph("<b>Notes on Revenue:</b> Cloud AI division grew by 48% YoY, exceeding initial forecasts.", body_style))
    
    # Page 2: Multi-Page Continuation / Inventory & Product Breakdown Table
    story.append(PageBreak())
    story.append(Paragraph("Product Inventory & Global Shipments Log", title_style))
    story.append(Spacer(1, 10))

    story.append(Paragraph("<b>Warehouse Location:</b> Central Distribution Hub 4", body_style))
    story.append(Paragraph("<b>Manager:</b> Sarah Jenkins", body_style))
    story.append(Paragraph("<b>Total SKUs Monitored:</b> 450", body_style))
    story.append(Spacer(1, 12))

    table_data_2 = [
        ["SKU Code", "Product Description", "Category", "Unit Price", "Stock Units", "Total Valuation"],
        ["SKU-001", "AI Accelerator Edge Box X1", "Hardware", "$1,499.00", "520", "$779,480.00"],
        ["SKU-002", "Neural Sensor Node V2", "IoT Devices", "$249.50", "1,850", "$461,575.00"],
        ["SKU-003", "Enterprise Vision Gateway", "Networking", "$3,200.00", "140", "$448,000.00"],
        ["SKU-004", "Data Center TPU Blade", "Compute", "$8,500.00", "75", "$637,500.00"],
        ["SKU-005", "Industrial Smart Hub 5G", "IoT Devices", "$890.00", "410", "$364,900.00"],
        ["SKU-006", "Optical Fiber Transceiver", "Cabling", "$125.00", "4,200", "$525,000.00"]
    ]

    t2 = Table(table_data_2, colWidths=[70, 160, 80, 75, 70, 75])
    t2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0D9488")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor("#F0FDFA")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#99F6E4")),
    ]))
    story.append(t2)
    story.append(Spacer(1, 15))

    story.append(Paragraph("<b>Compliance Statement:</b> All inventory counts conform to standard GAAP guidelines.", body_style))

    doc.build(story)
    print(f"Generated sample PDF at: {output_path}")
    return output_path


if __name__ == "__main__":
    generate_test_pdf("sample_financial_report.pdf")
