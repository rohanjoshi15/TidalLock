import os
import csv
import json
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from docx import Document
import openpyxl
from PIL import Image, ImageDraw, ImageFont

def generate_pdf(path: str):
    doc = SimpleDocTemplate(path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("FDA Regulatory Framework - Medical Robotics (Mock)", styles["Title"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Section 1: Classification", styles["Heading1"]))
    story.append(Paragraph("Robotic surgical systems are generally classified as Class II devices under 21 CFR 876.1500. They require 510(k) clearance before marketing. The primary risk factors include mechanical failure, software bugs, and user interface errors.", styles["Normal"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Section 2: Compliance Table", styles["Heading1"]))
    data = [
        ["Control ID", "Requirement", "Status"],
        ["CTRL-001", "Registration and Listing", "Mandatory"],
        ["CTRL-002", "Good Manufacturing Practice (GMP)", "Mandatory"],
        ["CTRL-003", "Medical Device Reporting (MDR)", "Active"],
        ["CTRL-004", "Software Validation", "Critical"]
    ]
    t = Table(data)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.darkblue),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('GRID', (0,0), (-1,-1), 1, colors.black)
    ]))
    story.append(t)
    story.append(Spacer(1, 24))
    story.append(Paragraph("Section 3: Clinical Evidence", styles["Heading1"]))
    story.append(Paragraph("Manufacturers must provide clinical data demonstrating that the robotic assistance does not introduce new safety concerns compared to traditional laparoscopic methods.", styles["Normal"]))
    doc.build(story)

def generate_docx(path: str):
    doc = Document()
    doc.add_heading('Standard Operating Procedure: Ventilator Calibration', 0)
    p = doc.add_paragraph('This document outlines the mandatory calibration steps for the ')
    p.add_run('TidalLock V-Series Ventilators').bold = True
    p.add_run('.')
    
    doc.add_heading('Step 1: Initial Pressure Check', level=1)
    doc.add_paragraph('Ensure the oxygen line pressure is between 45 and 55 psi.', style='List Bullet')
    
    doc.add_heading('Step 2: Sensor Synchronization', level=1)
    doc.add_paragraph('Connect the calibration module and run the auto-sync utility.', style='List Bullet')
    
    table = doc.add_table(rows=1, cols=3)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Setting'
    hdr_cells[1].text = 'Tolerance'
    hdr_cells[2].text = 'Action if Out of Range'
    
    row_cells = table.add_row().cells
    row_cells[0].text = 'Tidal Volume'
    row_cells[1].text = '+/- 5%'
    row_cells[2].text = 'Recalibrate Pump'
    
    doc.save(path)

def generate_excel(path: str):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Device Inventory"
    headers = ["Device ID", "Model", "Manufacturer", "Last Service Date", "Condition"]
    ws.append(headers)
    
    devices = [
        ("PM-101", "PaceMaster Pro", "BioHeart Inc.", "2024-01-15", "Good"),
        ("VT-202", "VentiFlow X", "AeroMed", "2023-11-20", "Service Required"),
        ("RB-303", "FlexRobot", "MedRobotics", "2024-03-01", "Optimal"),
        ("PM-105", "PaceMaster Lite", "BioHeart Inc.", "2023-12-10", "Good")
    ]
    for d in devices:
        ws.append(d)
        
    ws2 = wb.create_sheet(title="Manufacturer Metadata")
    ws2.append(["Manufacturer", "Contact Email", "Support Level"])
    ws2.append(["BioHeart Inc.", "support@bioheart.com", "Tier 1"])
    ws2.append(["AeroMed", "tech@aeromed.io", "Tier 2"])
    ws2.append(["MedRobotics", "ops@medrobotics.com", "Tier 1"])
    
    wb.save(path)

def generate_csv(path: str):
    with open(path, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["Timestamp", "HeartRate", "SpO2", "RespRate", "Temp"])
        for i in range(10):
            writer.writerow([f"2024-04-12 10:0{i}:00", 72+i, 98, 16+i, 37.0])

def generate_image(path: str):
    # Create a 400x200 image with white background
    img = Image.new('RGB', (600, 200), color=(255, 255, 255))
    d = ImageDraw.Draw(img)
    # Use default font if custom font not available
    try:
        font = ImageFont.load_default()
    except:
        font = None
    
    d.text((50, 50), "TIDALLOCK ALERT: TEST OCR SUCCESS", fill=(0, 0, 0))
    d.text((50, 100), "SYSTEM STATUS: MONITORING ACTIVE", fill=(255, 0, 0))
    d.text((50, 150), "VENTILATOR PRESSURE: 48 PSI", fill=(0, 128, 0))
    
    img.save(path)

if __name__ == "__main__":
    out_dir = Path("test_docs")
    out_dir.mkdir(exist_ok=True)
    
    generate_pdf(str(out_dir / "regulatory_framework.pdf"))
    generate_docx(str(out_dir / "standard_operating_procedures.docx"))
    generate_excel(str(out_dir / "inventory_master.xlsx"))
    generate_csv(str(out_dir / "telemetry_snapshot.csv"))
    generate_image(str(out_dir / "scanned_alert.png"))
    
    print(f"Generated test assets in {out_dir}/")
