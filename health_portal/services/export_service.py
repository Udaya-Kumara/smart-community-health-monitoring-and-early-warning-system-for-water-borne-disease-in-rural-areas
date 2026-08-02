"""
Export service — centralises PDF (reportlab) and Excel (openpyxl) generation
so routes just call build_x() and return the bytes. Keeps export formatting
logic out of the route/controller layer.
"""
import io
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

PRIMARY_HEX = "0B4F8A"
ACCENT_HEX = "12875A"


# ---------------------------------------------------------------- Excel ----

def build_excel(title, headers, rows, sheet_name="Report"):
    """
    headers: list[str]
    rows: list[list] (already in display order matching headers)
    Returns BytesIO ready to send as a file.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name[:31]

    # Title row
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title_cell = ws.cell(row=1, column=1, value=title)
    title_cell.font = Font(size=14, bold=True, color=PRIMARY_HEX)
    title_cell.alignment = Alignment(horizontal="left")

    ws.cell(row=2, column=1, value=f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    ws.cell(row=2, column=1).font = Font(size=9, italic=True, color="666666")

    header_row = 4
    header_fill = PatternFill(start_color=PRIMARY_HEX, end_color=PRIMARY_HEX, fill_type="solid")
    thin_border = Border(*(Side(style="thin", color="DDDDDD"),) * 4)

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=header_row, column=col_idx, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    for r_idx, row in enumerate(rows, start=header_row + 1):
        for c_idx, value in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=value)
            cell.border = thin_border
            if r_idx % 2 == 0:
                cell.fill = PatternFill(start_color="F4F7FA", end_color="F4F7FA", fill_type="solid")

    # Auto column widths
    for col_idx, header in enumerate(headers, start=1):
        max_len = max([len(str(header))] + [len(str(row[col_idx - 1])) for row in rows] or [10])
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 40)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


# ------------------------------------------------------------------ PDF ----

def build_pdf(title, subtitle, headers, rows, landscape_mode=True):
    """
    headers: list[str]
    rows: list[list-of-str] (already formatted as strings)
    Returns BytesIO ready to send as a file.
    """
    buffer = io.BytesIO()
    pagesize = landscape(A4) if landscape_mode else A4
    doc = SimpleDocTemplate(
        buffer, pagesize=pagesize,
        leftMargin=14 * mm, rightMargin=14 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleStyle", parent=styles["Heading1"], textColor=colors.HexColor(f"#{PRIMARY_HEX}"), fontSize=18,
    )
    subtitle_style = ParagraphStyle(
        "SubtitleStyle", parent=styles["Normal"], textColor=colors.HexColor("#66788A"), fontSize=9, spaceAfter=14,
    )

    elements = [
        Paragraph("Government Health Monitoring Portal", title_style),
        Paragraph(f"{subtitle} &nbsp;|&nbsp; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", subtitle_style),
        Spacer(1, 6),
    ]

    table_data = [headers] + rows
    col_count = len(headers)
    avail_width = pagesize[0] - 28 * mm
    col_widths = [avail_width / col_count] * col_count

    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{PRIMARY_HEX}")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E1E8EF")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer
