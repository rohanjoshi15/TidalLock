import os
from reportlab.pdfgen import canvas
import openpyxl

def generate_samples():
    os.makedirs("sample_files", exist_ok=True)
    
    # Generate PDF
    pdf_path = "sample_files/test.pdf"
    c = canvas.Canvas(pdf_path)
    c.drawString(100, 750, "UC3 Verification Document")
    c.drawString(100, 730, "This is a sample PDF file for testing the Document Agent.")
    c.drawString(100, 710, "Key Finding: MCP protocols are highly modular.")
    c.save()
    print(f"Generated {pdf_path}")
    
    # Generate Excel
    xlsx_path = "sample_files/test.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "VerificationData"
    ws.append(["ID", "Name", "Status", "Score"])
    ws.append([1, "Agent A", "Online", 95])
    ws.append([2, "Agent B", "Online", 88])
    ws.append([3, "Agent C", "Offline", 42])
    wb.save(xlsx_path)
    print(f"Generated {xlsx_path}")

if __name__ == "__main__":
    generate_samples()
