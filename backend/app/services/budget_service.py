from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.budget import Budget
from app.models.notification import NotificationType
from app.repositories.budget_repository import BudgetRepository
from app.schemas.budget_schema import BudgetEstimateRequest
from app.services.budget_calculator_service import BudgetCalculatorService
from app.services.notification_service import NotificationService


class BudgetService:
    @staticmethod
    def _build_suggestions(estimate: dict, total_budget_inr: float, tier_used: str) -> list[str]:
        suggestions: list[str] = []
        remaining = total_budget_inr - estimate["estimated_total_cost_inr"]

        if remaining < 0:
            over_by = abs(remaining)
            suggestions.append(f"You're over budget by ₹{over_by:.0f}. Consider a lower accommodation tier or trimming trip length.")
            if tier_used != "budget":
                suggestions.append("Switching to budget-tier stays would meaningfully cut the hotel line item, the largest share of the total.")
            if estimate["shopping_cost_inr"] > 0:
                suggestions.append("Trim the shopping allowance first — it's the most flexible category.")
        else:
            suggestions.append(f"You're within budget with ₹{remaining:.0f} to spare — consider allocating it to a special experience or upgrading your stay.")

        if estimate["entry_tickets_cost_inr"] > estimate["food_cost_inr"]:
            suggestions.append("Entry tickets are a big share of your costs — look for combo passes or free entry days at monuments.")

        suggestions.append("Booking hotels and transport in advance typically costs less than last-minute booking.")
        return suggestions

    @staticmethod
    async def estimate_and_save(user_id: str, payload: BudgetEstimateRequest) -> Budget:
        if payload.tier:
            estimate = BudgetCalculatorService.estimate(payload.destination, payload.days, payload.travelers, payload.tier)
        else:
            estimate = BudgetCalculatorService.suggest_tier_for_budget(
                payload.destination, payload.days, payload.travelers, payload.total_budget_inr
            )

        remaining = round(payload.total_budget_inr - estimate["estimated_total_cost_inr"], 2)
        suggestions = BudgetService._build_suggestions(estimate, payload.total_budget_inr, estimate["tier_used"])

        budget = Budget(
            user_id=user_id,
            trip_id=payload.trip_id,
            destination=payload.destination.title(),
            days=payload.days,
            travelers=payload.travelers,
            total_budget_inr=payload.total_budget_inr,
            hotel_cost_inr=estimate["hotel_cost_inr"],
            food_cost_inr=estimate["food_cost_inr"],
            transport_cost_inr=estimate["transport_cost_inr"],
            entry_tickets_cost_inr=estimate["entry_tickets_cost_inr"],
            shopping_cost_inr=estimate["shopping_cost_inr"],
            miscellaneous_cost_inr=estimate["miscellaneous_cost_inr"],
            estimated_total_cost_inr=estimate["estimated_total_cost_inr"],
            remaining_budget_inr=remaining,
            suggestions=suggestions,
        )
        saved = await BudgetRepository.create(budget)

        if remaining < 0:
            await NotificationService.create(
                user_id=user_id,
                type_=NotificationType.BUDGET_ALERT,
                title=f"Over budget for {saved.destination}",
                message=f"Your estimated cost (₹{estimate['estimated_total_cost_inr']:.0f}) exceeds your budget by ₹{abs(remaining):.0f}.",
                related_entity_id=str(saved.id),
            )

        return saved

    @staticmethod
    async def get_owned_budget(budget_id: str, user_id: str) -> Budget:
        budget = await BudgetRepository.get_by_id(budget_id)
        if budget is None:
            raise NotFoundException("Budget not found")
        if budget.user_id != user_id:
            raise ForbiddenException("This budget does not belong to you")
        return budget

    @staticmethod
    async def list_for_user(user_id: str) -> list[Budget]:
        return await BudgetRepository.list_for_user(user_id)

    @staticmethod
    async def delete(budget_id: str, user_id: str) -> None:
        budget = await BudgetService.get_owned_budget(budget_id, user_id)
        await BudgetRepository.delete(budget)
