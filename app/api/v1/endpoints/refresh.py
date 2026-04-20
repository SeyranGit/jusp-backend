__all__ = ['router']

from pydantic import BaseModel

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter
from fastapi import status
from fastapi import Depends
from fastapi.responses import JSONResponse

from app.utils import get_hash

from app.db.models import RefreshToken
from app.db.utils import Cleaner

from app.rc import sync
from app.rc import LockManager
from app.api.utils import get_state
from app.api.utils import create_response

from app.api.v1.tokens import create_tokens
from app.api.v1.details import INVALID_TOKENS
from app.api.v1.details import EXP_REFRESH_TOKEN


router = APIRouter()


class BodyScheme(BaseModel):
  token: str


@router.post("")
@sync('body', fields=['token'])
# @sync(
#   'rt',
#   models={
#     ClientTokens: {
#       'refresh_token_hash': 'token'
#     }
#   }
# )
async def refresh(
    body: BodyScheme,
    cleaner: Cleaner = Depends(get_state('cleaner')),
    session: AsyncSession = Depends(get_state('session')),
    lock_manager: LockManager = Depends(get_state('lock_manager'))
) -> JSONResponse:
  model = await session.scalar(
    select(RefreshToken)
    .options(selectinload(RefreshToken.client))
    .where(RefreshToken.refresh_token_hash == get_hash(body.token))
  )
  if not model:
    return create_response(
      ok=False,
      status_code=status.HTTP_401_UNAUTHORIZED, 
      error="invalid_token",
      detail=INVALID_TOKENS
    )
  if model.is_expired():
    await session.delete(model)
    await session.commit()
    return create_response(
      ok=False,
      status_code=status.HTTP_401_UNAUTHORIZED,
      error="token_expired",
      detail=EXP_REFRESH_TOKEN
    )
  # NOTE: Имеет ли смысл?
  # if not time_is_up(client_tokens.access_expires_at):
  #   return 'Срок действия токена еще не вышел'
  async with lock_manager.get_lock(model.client.email):
    await session.delete(model)
    await session.commit()
    return create_response(
      ok=True,
      data=create_tokens(session, cleaner, model.client)
    )
