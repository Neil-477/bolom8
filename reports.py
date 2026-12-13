import csv
import io
from pathlib import Path
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from database import list_observations

def make_csv(passport):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Passport ID","Crop","Location","Registration date","Observation date","Notes","Manual demo status","Image path"])
    for o in list_observations(passport["id"]):
        writer.writerow([passport["cluster_id"],passport["crop_name"],passport["location"],passport["registration_date"],o["observation_date"],o["notes"],o["demo_status"],o["image_path"]])
    if not list_observations(passport["id"]):
        writer.writerow([passport["cluster_id"],passport["crop_name"],passport["location"],passport["registration_date"],"","","",""])
    return output.getvalue().encode("utf-8-sig")

def make_pdf(passport):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=38, leftMargin=38, topMargin=38, bottomMargin=38)
    styles = getSampleStyleSheet()
    story = [Paragraph("BloomGuard AI · Bloom Passport Report", styles["Title"]), Spacer(1, 10)]
    details = [
        ["Passport ID", passport["cluster_id"]],
        ["Crop", passport["crop_name"]],
        ["Location", passport["location"]],
        ["Registration date", passport["registration_date"]],
        ["Passport notes", passport["notes"] or "—"],
    ]
    table = Table(details, colWidths=[125, 360])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(0,-1),colors.HexColor("#e8efe6")),("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#cbd5c8")),("PADDING",(0,0),(-1,-1),7)]))
    story += [table, Spacer(1, 18), Paragraph("Observation history", styles["Heading2"])]
    for o in list_observations(passport["id"]):
        story.append(Paragraph(f"<b>{o['observation_date']}</b> · {o['demo_status']}", styles["Heading3"]))
        story.append(Paragraph((o["notes"] or "No notes").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"), styles["BodyText"]))
        p = Path(o["image_path"])
        if p.exists():
            try:
                story.append(RLImage(str(p), width=3.6*inch, height=2.35*inch, kind="proportional"))
            except Exception:
                pass
        story.append(Spacer(1, 10))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Prototype only. This app does not diagnose plant disease. Demo statuses are manually selected and are not AI predictions.", styles["Italic"]))
    doc.build(story)
    return buffer.getvalue()
