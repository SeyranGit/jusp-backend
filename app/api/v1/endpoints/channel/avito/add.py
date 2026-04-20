__all__ = ['router']

import secrets
import logging

from typing import Optional
from typing import Union

from pydantic import BaseModel
from pydantic import HttpUrl

from psycopg.errors import UniqueViolation
from sqlalchemy import select
from sqlalchemy import desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from fastapi import APIRouter
from fastapi import status
from fastapi.responses import JSONResponse
from fastapi.responses import RedirectResponse

from app import settings

from app.utils import get_timedelta
from app.utils import time_is_up

from app.db.models import AvitoOAuthState
from app.db.utils import Cleaner

from app.api.utils import create_response
from app.api.v1.details import UNEXPECTED_ERROR
from app.api.v1.details import AGAIN_LATER


router = APIRouter()
logger = logging.getLogger(settings.API_V1_LOGGER)


class AvitoDataScheme(BaseModel):
  # NOTE: Можно передать несколько URL для разных случаев.
  # ..... Например, для неудачного добавления.
  redirect_url: Optional[HttpUrl] = None


async def add_avito(
    data: Optional[AvitoDataScheme],
    assistant_id: int,
    client_id: int,
    cleaner: Cleaner,
    session: AsyncSession
) -> Union[RedirectResponse, JSONResponse]:
  oauth_state = await session.scalar(
    select(AvitoOAuthState)
    .where(AvitoOAuthState.client_id == client_id)
    .order_by(desc(AvitoOAuthState.id))
    .limit(1)
  )
  if oauth_state and not time_is_up(oauth_state.delay):
    return create_response(
      ok=False,
      status_code=status.HTTP_429_TOO_MANY_REQUESTS,
      detail=AGAIN_LATER
    )

  for index in range(2):
    state = secrets.token_hex(16)
    expires_at = get_timedelta(minutes=settings.AVITO_OAUTH_STATE_LIFE_TIME)
    delay = get_timedelta(minutes=settings.AVITO_OAUTH_STATE_DELAY)
    try:
      redirect_url = str(data.redirect_url) if data and data.redirect_url else None
      session.add(
        AvitoOAuthState(
          state=state,
          expires_at=expires_at,
          assistant_id=assistant_id,
          client_id=client_id, # TODO: replace to assistant_id
          redirect_url=redirect_url,
          delay=delay
        )
      )
      await session.commit()
      cleaner.add(AvitoOAuthState, expires_at, state=state)
      return RedirectResponse(
        settings.AVITO_OAUTH_URL.format(client_id=settings.AVITO["CLIENT_ID"], state=state),
        status_code=status.HTTP_301_MOVED_PERMANENTLY
      )
    except IntegrityError as exc:
      await session.rollback()
      if not isinstance(exc.orig, UniqueViolation):
        raise
  return create_response(
    ok=False,
    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    detail=UNEXPECTED_ERROR
  )
