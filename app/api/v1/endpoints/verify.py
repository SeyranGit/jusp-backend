__all__ = ['router']

import logging

from pydantic import BaseModel
from pydantic import EmailStr
from pydantic import StringConstraints

from typing import Annotated

from fastapi import APIRouter
from fastapi import status
from fastapi import Depends
from fastapi.responses import JSONResponse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import settings
from app.rc import sync

from app.db.models import Client
from app.db.utils import Cleaner

from app.api.utils import get_state
from app.api.utils import create_response
from app.api.v1.tokens import create_tokens
from app.api.v1.details import EMAIL_VERIFICATION_ERROR


logger = logging.getLogger(settings.API_V1_LOGGER)
router = APIRouter()


class BodyScheme(BaseModel):
  email: EmailStr
  code: Annotated[
    str,
    StringConstraints(
      min_length=settings.EMAIL_CODE_LENGTH,
      max_length=settings.EMAIL_CODE_LENGTH
    )
  ]


@router.post("")
@sync('body', fields=['email'], global_sync=True)
async def verify(
    body: BodyScheme,
    cleaner: Cleaner = Depends(get_state('cleaner')),
    session: AsyncSession = Depends(get_state('session'))
) -> JSONResponse:
  client = await session.scalar(select(Client).where(Client.email == body.email))
  exp = None
  if not client or (
    client and (
      client.is_verified
      or client.verification_code != body.code
      or (exp := client.is_expired_vc())
    )
  ):
    if exp:
      await session.delete(client)
    return create_response(
      ok=False,
      status_code=status.HTTP_400_BAD_REQUEST,
      detail=EMAIL_VERIFICATION_ERROR
    )
  client.is_verified = True
  client.verification_code = None
  client.verification_expires = None
  await session.flush()
  # await session.commit()
  return create_response(
    ok=True,
    data=create_tokens(session, cleaner, client)
  )
