from fastapi import APIRouter, Depends, Response

from app.authentication.dependencies import get_current_user
from app.controllers.budget_controller import BudgetController
from app.models.user import User
from app.schemas.budget_schema import BudgetEstimateRequest
from app.services.budget_service import BudgetService
from app.utils.pdf_generator import generate_budget_pdf

router = APIRouter(prefix="/budgets", tags=["Budget Planner"])


@router.post("/estimate", summary="Estimate trip cost breakdown and save it")
async def estimate(payload: BudgetEstimateRequest, current_user: User = Depends(get_current_user)):
    return await BudgetController.estimate(current_user, payload)


@router.get("", summary="List the current user's saved budgets")
async def list_my_budgets(current_user: User = Depends(get_current_user)):
    return await BudgetController.list_my_budgets(current_user)


@router.get("/{budget_id}", summary="Get a single budget by ID")
async def get_budget(budget_id: str, current_user: User = Depends(get_current_user)):
    return await BudgetController.get_budget(budget_id, current_user)


@router.get("/{budget_id}/export", summary="Export the budget report as a PDF")
async def export_budget(budget_id: str, current_user: User = Depends(get_current_user)):
    budget = await BudgetService.get_owned_budget(budget_id, str(current_user.id))
    pdf_bytes = generate_budget_pdf(budget)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="budget-{budget_id}.pdf"'},
    )


@router.delete("/{budget_id}", summary="Delete a budget")
async def delete_budget(budget_id: str, current_user: User = Depends(get_current_user)):
    return await BudgetController.delete_budget(budget_id, current_user)
