from typing import Optional

from beanie import PydanticObjectId

from app.models.budget import Budget


class BudgetRepository:
    @staticmethod
    async def get_by_id(budget_id: str) -> Optional[Budget]:
        return await Budget.get(PydanticObjectId(budget_id))

    @staticmethod
    async def create(budget: Budget) -> Budget:
        return await budget.insert()

    @staticmethod
    async def list_for_user(user_id: str) -> list[Budget]:
        return await Budget.find(Budget.user_id == user_id).sort("-created_at").to_list()

    @staticmethod
    async def delete(budget: Budget) -> None:
        await budget.delete()
