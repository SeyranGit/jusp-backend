__all__ = ["router"]

from typing import Literal
from typing import Union
from typing import Optional

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter
from fastapi import Query
from fastapi import Depends
from fastapi.responses import JSONResponse

from app.db.models import Client

from app.rc import sync
from app.api.utils import get_state
from app.api.utils import create_response
from app.api.v1.responses import CHANNEL_NOT_FOUND
from app.api.v1.endpoints.utils import get_channel_by_hash


router = APIRouter()


class SettingsScheme(BaseModel):
  model: str
  chat_types: Optional[
    Union[
      tuple[Literal["u2u"]],
      tuple[Literal["u2i"]],
      tuple[Literal["u2u"], Literal["u2i"]]
    ]
  ] = None


class BodyScheme(BaseModel):
  id: str
  settings: SettingsScheme


@router.get("")
async def get_settings(
    id: str = Query(None),
    client: Client = Depends(get_state("client")),
    session: AsyncSession = Depends(get_state("session"))
) -> JSONResponse:
  channel = await get_channel_by_hash(session, id, client.id)
  if not channel:
    return CHANNEL_NOT_FOUND
  return create_response(
    ok=True,
    settings={
      "model": channel.model,
      "chat_types": channel.chat_types
    }
  )


@router.post("")
@sync("body", fields=["id"])
async def set_settings(
    body: BodyScheme,
    client: Client = Depends(get_state("client")),
    session: AsyncSession = Depends(get_state("session"))
) -> JSONResponse:
  channel = await get_channel_by_hash(session, body.id, client.id)
  if not channel:
    return CHANNEL_NOT_FOUND
  for key in SettingsScheme.model_fields:
    setattr(channel, key, getattr(body.settings, key))
  return create_response(ok=True)
