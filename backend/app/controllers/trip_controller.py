from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.user import User
from app.repositories.trip_repository import TripRepository
from app.schemas.trip_schema import TripPlanRequest, TripPromptRequest, TripUpdateRequest
from app.services.trip_planner_service import TripPlannerService
from app.services.trip_prompt_parser import TripPromptParser
from app.utils.response import success_response


class TripController:
    @staticmethod
    async def get_owned_trip_document(trip_id: str, user: User):
        """Fetches the raw Trip document with an ownership check. Public (not just used
        internally) so routes like the PDF export can reuse it instead of the JSON envelope."""
        trip = await TripRepository.get_by_id(trip_id)
        if trip is None:
            raise NotFoundException("Trip not found")
        if trip.user_id != str(user.id):
            raise ForbiddenException("This trip does not belong to you")
        return trip

    @staticmethod
    async def plan_from_structured_request(current_user: User, payload: TripPlanRequest) -> dict:
        trip = await TripPlannerService.generate_itinerary(str(current_user.id), payload)
        return success_response(trip.model_dump(mode="json"), message="Itinerary generated")

    @staticmethod
    async def plan_from_prompt(current_user: User, payload: TripPromptRequest) -> dict:
        parsed_request = TripPromptParser.parse(payload.prompt)
        trip = await TripPlannerService.generate_itinerary(str(current_user.id), parsed_request, raw_prompt=payload.prompt)
        return success_response(trip.model_dump(mode="json"), message="Itinerary generated from your prompt")

    @staticmethod
    async def list_my_trips(current_user: User, status: str | None) -> dict:
        trips = await TripRepository.list_for_user(str(current_user.id), status)
        return success_response([t.model_dump(mode="json") for t in trips])

    @staticmethod
    async def get_trip(trip_id: str, current_user: User) -> dict:
        trip = await TripController.get_owned_trip_document(trip_id, current_user)
        return success_response(trip.model_dump(mode="json"))

    @staticmethod
    async def update_trip(trip_id: str, current_user: User, payload: TripUpdateRequest) -> dict:
        trip = await TripController.get_owned_trip_document(trip_id, current_user)
        updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
        if updates:
            await TripRepository.update(trip, updates)
        return success_response(trip.model_dump(mode="json"), message="Trip updated")

    @staticmethod
    async def delete_trip(trip_id: str, current_user: User) -> dict:
        trip = await TripController.get_owned_trip_document(trip_id, current_user)
        await TripRepository.delete(trip)
        return success_response(message="Trip deleted")
