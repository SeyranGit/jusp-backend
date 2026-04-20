__all__ = ['router']

import logging

from typing import Annotated
from typing import Optional

from pydantic import BaseModel
from pydantic import StringConstraints

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter
from fastapi import status
from fastapi import Depends
from fastapi.responses import JSONResponse

from app import settings
from app.rc import LockManager
from app.rc import sync

from app.utils import get_hash
from app.utils import time_is_up
from app.utils import get_timedelta

from app.db.models import Client
from app.db.utils import Cleaner

from app.api.v1.tokens import create_tokens
from app.api.v1.details import INVALID_CREDENTIALS
from app.api.v1.details import AGAIN_LATER

from app.api.utils import get_state
from app.api.utils import validate_email
from app.api.utils import validate_username
from app.api.utils import create_response


logger = logging.getLogger(settings.API_V1_LOGGER)
router = APIRouter()


class BodyScheme(BaseModel):
  login: str
  password: Annotated[str, StringConstraints(min_length=8, max_length=100)]


def get_login(credentials: BodyScheme) -> Optional[str]:
  if login := validate_email(credentials.login, raise_=False):
    return login
  if login := validate_username(credentials.login, raise_=False):
    return login
  return None


@router.post("")
@sync('body', fields=['login'], global_sync=True)
# @sync(
#   'credentials',
#   # global_sync=False,
#   models={
#     Client: {
#       'username': 'login',
#       'email': 'login'
#     }
#   }
# )
async def signin(
    body: BodyScheme,
    lock_manager: LockManager = Depends(get_state('lock_manager')),
    cleaner: Cleaner = Depends(get_state('cleaner')),
    session: AsyncSession = Depends(get_state('session'))
) -> JSONResponse:
  response = create_response(ok=False, status_code=status.HTTP_401_UNAUTHORIZED, detail=INVALID_CREDENTIALS)
  login = get_login(body)
  if not login:
    return response
  client = await session.scalar(
    select(Client).where(
      (Client.username == login) |
      (Client.email == login)
    )
  )
  if not client:
    return response
  if not client.is_verified:
    return response
  if not time_is_up(client.auth_delay):
    return create_response(ok=False, status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=AGAIN_LATER)
  if client.password_hash != get_hash(body.password):
    return response
  client.auth_delay = get_timedelta(minutes=settings.AUTH_DELAY)
  await session.commit()
  async with lock_manager.get_lock(client.email):
    return create_response(
      ok=True,
      status_code=status.HTTP_200_OK,
      data={
        'username': client.username,
        'email': client.email,
        'tokens': create_tokens(
          session, cleaner, client
        )
      }
    )
