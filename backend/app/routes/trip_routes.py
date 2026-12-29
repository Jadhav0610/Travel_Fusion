from fastapi import APIRouter, Depends, Response

from app.authentication.dependencies import get_current_user
from app.controllers.trip_controller import TripController
from app.models.user import User
from app.schemas.trip_schema import TripPlanRequest, TripPromptRequest, TripUpdateRequest
from app.utils.pdf_generator import generate_trip_pdf

router = APIRouter(prefix="/trips", tags=["Trip Planner"])


@router.post("/plan", summary="Generate an itinerary from structured trip parameters")
async def plan_from_structured_request(payload: TripPlanRequest, current_user: User = Depends(get_current_user)):
    return await TripController.plan_from_structured_request(current_user, payload)


@router.post("/plan/from-prompt", summary="Generate an itinerary from a natural-language prompt, e.g. 'romantic 3-day Goa trip under ₹15,000'")
async def plan_from_prompt(payload: TripPromptRequest, current_user: User = Depends(get_current_user)):
    return await TripController.plan_from_prompt(current_user, payload)


@router.get("", summary="List the current user's trips")
async def list_my_trips(status: str | None = None, current_user: User = Depends(get_current_user)):
    return await TripController.list_my_trips(current_user, status)


@router.get("/{trip_id}", summary="Get a single trip by ID")
async def get_trip(trip_id: str, current_user: User = Depends(get_current_user)):
    return await TripController.get_trip(trip_id, current_user)


@router.get("/{trip_id}/export", summary="Export the itinerary as a PDF")
async def export_trip(trip_id: str, current_user: User = Depends(get_current_user)):
    trip = await TripController.get_owned_trip_document(trip_id, current_user)
    pdf_bytes = generate_trip_pdf(trip)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="trip-{trip_id}.pdf"'},
    )


@router.patch("/{trip_id}", summary="Update trip title/status")
async def update_trip(trip_id: str, payload: TripUpdateRequest, current_user: User = Depends(get_current_user)):
    return await TripController.update_trip(trip_id, current_user, payload)


@router.delete("/{trip_id}", summary="Delete a trip")
async def delete_trip(trip_id: str, current_user: User = Depends(get_current_user)):
    return await TripController.delete_trip(trip_id, current_user)
