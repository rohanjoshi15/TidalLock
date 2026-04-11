import os
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
import openpyxl

def generate_pdf(path: Path):
    doc = SimpleDocTemplate(str(path), pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("UC3 Sample Report — Q4 2025", styles["Title"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("The operational metrics for Q4 2025 have shown significant improvement across all major departments. Our new initiatives in automated workflows have decreased response times by 35% compared to the previous quarter. Furthermore, the integration of AI-driven analytics has allowed for proactive maintenance, reducing downtime by nearly half.", styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Financial markers are equally promising. The revenue growth stands at an impressive 18% year-over-year, largely attributed to the successful launch of the new product lines. Expenditure on research and development has increased, setting the stage for even more innovative releases in the upcoming fiscal year.", styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("In summary, the organisation is positioned strongly for the next year. We need to focus on capitalising on these gains by expanding our market presence and continuing to invest in cutting-edge technologies. The table below outlines some of the key performance indicators (KPIs) achieved during this quarter.", styles["Normal"]))
    story.append(Spacer(1, 24))

    data = [
        ["Department", "Metric", "Value"],
        ["Sales", "Revenue Growth", "18%"],
        ["Support", "Response Time", "-35%"],
        ["Operations", "Downtime", "-50%"]
    ]

    t = Table(data)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.beige),
        ('GRID', (0,0), (-1,-1), 1, colors.black)
    ]))

    story.append(t)
    # Add page 2 to fulfill "At least 2 pages worth of content" requirement
    for i in range(20):
        story.append(Paragraph(f"Additional data block {i+1}: Operations were proceeding nominally during the measured interval.", styles["Normal"]))
        story.append(Spacer(1, 12))
        
    doc.build(story)

def generate_excel(path: Path):
    wb = openpyxl.Workbook()
    # Sheet 1: Employees
    sheet1 = wb.active
    sheet1.title = "Employees"
    headers = ["Name", "Department", "Score", "Status"]
    sheet1.append(headers)

    employees = [
        ("Alice Smith", "Sales", 85, "Active"),
        ("Bob Johnson", "Support", 92, "Active"),
        ("Charlie Brown", "Operations", 78, "Active"),
        ("Diana Prince", "Engineering", 55, "Under Review"), 
        ("Evan Wright", "Sales", 61, "Active"),
        ("Fiona Gallagher", "Support", 45, "Under Review"), 
        ("George Miller", "Operations", 88, "Active"),
        ("Hannah Abbott", "Engineering", 95, "Active"),
        ("Ian Malcolm", "Sales", 70, "Active"),
        ("Jane Doe", "Support", 58, "Under Review") 
    ]

    for emp in employees:
        sheet1.append(emp)

    # Sheet 2: Summary
    sheet2 = wb.create_sheet(title="Summary")
    sheet2.append(["Metric", "Value"])
    sheet2.append(["Total Employees", len(employees)])
    sheet2.append(["Average Score", sum(e[2] for e in employees) / len(employees)])
    sheet2.append(["Needs Review", len([e for e in employees if e[2] < 60])])

    wb.save(str(path))

if __name__ == "__main__":
    sample_dir = Path(__file__).parent / "sample_files"
    sample_dir.mkdir(exist_ok=True)
    generate_pdf(sample_dir / "test.pdf")
    generate_excel(sample_dir / "test.xlsx")
    print("Sample files generated successfully in sample_files/")
