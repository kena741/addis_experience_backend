from app.core.domain.booking.entities import BookingStatus
from app.core.domain.booking.protocols import BookingRepositoryInterface
from app.core.domain.commons.exceptions import ConflictError, NotFoundError
from app.core.domain.experience.protocols import ExperienceRepositoryInterface
from app.core.domain.provider.protocols import ProviderRepositoryInterface
from app.core.domain.review.entities import ReviewEntity
from app.core.domain.review.protocols import ReviewRepositoryInterface
from app.core.domain.user.entities import UserEntity
from app.core.domain.user.protocols import UserRepositoryInterface
from app.core.services.review_services.schemas import ReviewCreateSchema, ReviewOutputSchema


async def create_review(
    review_repo: ReviewRepositoryInterface,
    booking_repo: BookingRepositoryInterface,
    experience_repo: ExperienceRepositoryInterface,
    provider_repo: ProviderRepositoryInterface,
    customer: UserEntity,
    data: ReviewCreateSchema,
) -> ReviewEntity:
    booking = await booking_repo.get_by_id(data.booking_id, for_update=True)
    if not booking or booking.customer_id != customer.id:
        raise NotFoundError("Booking not found")
    if booking.status != BookingStatus.COMPLETED:
        raise ConflictError("You can review an experience once it is completed")
    if booking.reviewed:
        raise ConflictError("You already reviewed this booking")

    review = await review_repo.create(
        ReviewEntity(
            booking_id=booking.id,
            customer_id=customer.id,
            provider_id=booking.provider_id,
            experience_id=booking.experience_id,
            rating=data.rating,
            comment=data.comment.strip(),
        )
    )
    booking.reviewed = True
    await booking_repo.update(booking)

    experience = await experience_repo.get_by_id(booking.experience_id)
    if experience:
        experience.rating, experience.review_count = await review_repo.aggregate_for_experience(experience.id)
        await experience_repo.update(experience)
    provider = await provider_repo.get_by_id(booking.provider_id)
    if provider:
        provider.rating, provider.review_count = await review_repo.aggregate_for_provider(provider.id)
        await provider_repo.update(provider)
    return review


async def to_outputs(user_repo: UserRepositoryInterface, reviews: list[ReviewEntity]) -> list[ReviewOutputSchema]:
    users = {u.id: u for u in await user_repo.find_by_ids([r.customer_id for r in reviews])}
    outputs = []
    for r in reviews:
        out = ReviewOutputSchema.model_validate(r)
        user = users.get(r.customer_id)
        if user:
            # First name and last initial only: reviews are public.
            out.customer_name = f"{user.first_name} {user.last_name[:1]}.".strip()
            out.customer_avatar_url = user.avatar_url
        outputs.append(out)
    return outputs
