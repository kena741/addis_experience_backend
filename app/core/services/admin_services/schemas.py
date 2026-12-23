from pydantic import BaseModel


class AdminStatsSchema(BaseModel):
    users_by_role: dict[str, int]
    bookings_by_status: dict[str, int]
    collected: float
    completed_value: float
    providers_total: int
    providers_pending_verification: int
