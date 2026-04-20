__all__ = ['router']

import logging

from typing import Annotated
from typing import Optional

from pydantic import EmailStr
from pydantic import BaseModel
from pydantic import StringConstraints

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter
from fastapi import status
from fastapi import Depends
from fastapi.responses import JSONResponse

from app import settings
from app.rc import sync

from app.email import send_email
from app.email import generate_code

from app.utils import get_hash
from app.utils import get_timedelta

from app.db.models import Client
from app.api.utils import get_state
from app.api.utils import create_response

from app.api.v1.details import USER_ALREADY_EXISTS
from app.api.v1.details import CODE_ALREADY_SENT


logger = logging.getLogger(settings.API_V1_LOGGER)
router = APIRouter()


class BodyScheme(BaseModel):
  username: Annotated[str, StringConstraints(min_length=2, max_length=30)]
  password: Annotated[str, StringConstraints(min_length=8, max_length=100)]
  email: EmailStr

  # @field_validator("username")
  # def validate_username(cls, value: str) -> str:
  #   return validate_username(value) # type: ignore


def check_client(client: Client) -> Optional[JSONResponse]:
  if client.is_verified:
    return create_response(
      ok=False,
      status_code=status.HTTP_409_CONFLICT,
      detail=USER_ALREADY_EXISTS
    )
  if not client.is_expired_vc():
    return create_response(
      ok=False,
      status_code=status.HTTP_400_BAD_REQUEST,
      detail=CODE_ALREADY_SENT
    )
  return None


# NOTE: Также в таком декораторе могут обрабатыватсья ислкючения при помощи ExceptionManager
@router.post("")
@sync('body', fields=['username', 'email'], global_sync=True)
async def signup(
    body: BodyScheme,
    session: AsyncSession = Depends(get_state('session'))
) -> JSONResponse:
  if client := await session.scalar(
    select(Client).where(
      (Client.username == body.username) |
      (Client.email == body.email)
    )
  ):
    if response := check_client(client):
      return response
    await session.delete(client)
    await session.flush()
  code = generate_code(settings.EMAIL_CODE_LENGTH)
  new_client = Client(
    username=body.username,
    email=body.email,
    password_hash=get_hash(body.password),
    auth_delay=get_timedelta(minutes=settings.AUTH_DELAY),
    is_verified=False,
    verification_code=code,
    verification_expires=get_timedelta(minutes=settings.EMAIL_VERIFICATION_MINUTES)
  )
  session.add(new_client)
  await session.commit()
  # await validate_email_domain(email_data.email)
  send_email(body.email, code)
  return create_response(
    ok=True,
    status_code=status.HTTP_201_CREATED,
    detail={
      "ru": "Код подтверждения отправлен на email.",
      "en": "Confirmation code sent by email."
    }
  )
