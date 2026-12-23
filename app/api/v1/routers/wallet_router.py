from fastapi import APIRouter

from app.api.v1.dependency import CurrentUser, WalletRepo
from app.api.v1.pagination import Limit, Offset
from app.config import MySettings
from app.core.domain.commons.exceptions import ForbiddenError
from app.core.domain.wallet.entities import TxnKind
from app.core.schemas.common import PageSchema
from app.core.services.wallet_services import wallet_services as wallet_svc
from app.core.services.wallet_services.schemas import (
    TopUpSchema,
    WalletOutputSchema,
    WalletTransactionOutputSchema,
)

wallet_router = APIRouter(prefix="/wallet", tags=["wallet"])


@wallet_router.get("", response_model=WalletOutputSchema)
async def get_wallet(user: CurrentUser, repo: WalletRepo):
    return await wallet_svc.get_wallet(repo, user.id)


@wallet_router.get("/transactions", response_model=PageSchema[WalletTransactionOutputSchema])
async def list_transactions(user: CurrentUser, repo: WalletRepo, limit: Limit = 20, offset: Offset = 0):
    items, total = await repo.list_transactions(user.id, limit=limit, offset=offset)
    return PageSchema(
        items=[WalletTransactionOutputSchema.model_validate(t) for t in items], total=total, limit=limit, offset=offset
    )


@wallet_router.post("/top-up", response_model=WalletOutputSchema)
async def top_up(data: TopUpSchema, user: CurrentUser, repo: WalletRepo):
    """Development only: credit the wallet without a payment gateway."""
    if not MySettings.ALLOW_DEV_WALLET_TOPUP:
        raise ForbiddenError("Wallet top-up through a payment provider is not available yet")
    await wallet_svc.credit(repo, user.id, data.amount, title="Wallet top up", kind=TxnKind.TOP_UP)
    return await wallet_svc.get_wallet(repo, user.id)
