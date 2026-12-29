from app.models.user import User
from app.schemas.budget_schema import BudgetEstimateRequest
from app.services.budget_service import BudgetService
from app.utils.response import success_response


class BudgetController:
    @staticmethod
    async def estimate(current_user: User, payload: BudgetEstimateRequest) -> dict:
        budget = await BudgetService.estimate_and_save(str(current_user.id), payload)
        return success_response(budget.model_dump(mode="json"), message="Budget estimated")

    @staticmethod
    async def list_my_budgets(current_user: User) -> dict:
        budgets = await BudgetService.list_for_user(str(current_user.id))
        return success_response([b.model_dump(mode="json") for b in budgets])

    @staticmethod
    async def get_budget(budget_id: str, current_user: User) -> dict:
        budget = await BudgetService.get_owned_budget(budget_id, str(current_user.id))
        return success_response(budget.model_dump(mode="json"))

    @staticmethod
    async def delete_budget(budget_id: str, current_user: User) -> dict:
        await BudgetService.delete(budget_id, str(current_user.id))
        return success_response(message="Budget deleted")
