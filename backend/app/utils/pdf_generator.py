from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.budget import Budget
from app.models.trip import Trip

styles = getSampleStyleSheet()


def _doc(buffer: BytesIO) -> SimpleDocTemplate:
    return SimpleDocTemplate(buffer, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)


def generate_trip_pdf(trip: Trip) -> bytes:
    buffer = BytesIO()
    doc = _doc(buffer)
    story = [
        Paragraph(trip.title, styles["Title"]),
        Paragraph(
            f"Destination: {trip.destination} | Duration: {trip.duration_days} days | "
            f"Travelers: {trip.group_size} | Budget: ₹{trip.budget_inr:.0f}",
            styles["Normal"],
        ),
        Spacer(1, 12),
    ]

    for day in trip.day_plans:
        story.append(Paragraph(day.title, styles["Heading2"]))
        story.append(Paragraph(f"<b>Morning:</b> {'; '.join(day.morning_activities)}", styles["Normal"]))
        story.append(Paragraph(f"<b>Afternoon:</b> {'; '.join(day.afternoon_activities)}", styles["Normal"]))
        story.append(Paragraph(f"<b>Evening:</b> {'; '.join(day.evening_activities)}", styles["Normal"]))
        story.append(Paragraph(
            f"<b>Meals:</b> Breakfast - {day.meals.breakfast or 'N/A'} | Lunch - {day.meals.lunch or 'N/A'} | "
            f"Dinner - {day.meals.dinner or 'N/A'}",
            styles["Normal"],
        ))
        if day.night_stay:
            story.append(Paragraph(f"<b>Night stay:</b> {day.night_stay}", styles["Normal"]))
        story.append(Paragraph(f"<b>Estimated cost:</b> ₹{day.estimated_cost_inr:.0f}", styles["Normal"]))
        story.append(Spacer(1, 10))

    for title, items in [
        ("Packing Checklist", trip.packing_checklist),
        ("Travel Tips", trip.travel_tips),
        ("Safety Tips", trip.safety_tips),
        ("Alternative Plans", trip.alternative_plans),
    ]:
        if items:
            story.append(Paragraph(title, styles["Heading2"]))
            story.append(ListFlowable([ListItem(Paragraph(i, styles["Normal"])) for i in items], bulletType="bullet"))
            story.append(Spacer(1, 10))

    doc.build(story)
    return buffer.getvalue()


def generate_budget_pdf(budget: Budget) -> bytes:
    buffer = BytesIO()
    doc = _doc(buffer)
    story = [
        Paragraph(f"Budget Report — {budget.destination}", styles["Title"]),
        Paragraph(
            f"Days: {budget.days} | Travelers: {budget.travelers} | Total budget: ₹{budget.total_budget_inr:.0f}",
            styles["Normal"],
        ),
        Spacer(1, 16),
    ]

    rows = [
        ["Category", "Amount (INR)"],
        ["Hotel", f"{budget.hotel_cost_inr:.0f}"],
        ["Food", f"{budget.food_cost_inr:.0f}"],
        ["Transport", f"{budget.transport_cost_inr:.0f}"],
        ["Entry Tickets", f"{budget.entry_tickets_cost_inr:.0f}"],
        ["Shopping", f"{budget.shopping_cost_inr:.0f}"],
        ["Miscellaneous", f"{budget.miscellaneous_cost_inr:.0f}"],
        ["Estimated Total", f"{budget.estimated_total_cost_inr:.0f}"],
        ["Remaining Budget", f"{budget.remaining_budget_inr:.0f}"],
    ]
    table = Table(rows, colWidths=[8 * cm, 6 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, -2), (-1, -1), "Helvetica-Bold"),
    ]))
    story.append(table)
    story.append(Spacer(1, 16))

    if budget.suggestions:
        story.append(Paragraph("Suggestions", styles["Heading2"]))
        story.append(ListFlowable([ListItem(Paragraph(s, styles["Normal"])) for s in budget.suggestions], bulletType="bullet"))

    doc.build(story)
    return buffer.getvalue()
