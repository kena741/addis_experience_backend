from fastapi import APIRouter, status

from app.api.v1.dependency import BookingRepo, CurrentUser, ExperienceRepo, ProviderRepo, ReviewRepo, UserRepo
from app.core.services.review_services import review_services as review_svc
from app.core.services.review_services.schemas import ReviewCreateSchema, ReviewOutputSchema

review_router = APIRouter(prefix="/reviews", tags=["reviews"])


@review_router.post("", response_model=ReviewOutputSchema, status_code=status.HTTP_201_CREATED)
async def create_review(
    data: ReviewCreateSchema,
    user: CurrentUser,
    repo: ReviewRepo,
    booking_repo: BookingRepo,
    experience_repo: ExperienceRepo,
    provider_repo: ProviderRepo,
    user_repo: UserRepo,
):
    review = await review_svc.create_review(repo, booking_repo, experience_repo, provider_repo, user, data)
    return (await review_svc.to_outputs(user_repo, [review]))[0]
