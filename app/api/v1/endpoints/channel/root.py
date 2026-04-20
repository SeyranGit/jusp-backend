__all__ = ["router"]

from typing import Union
from typing import Literal
from typing import Any
from typing import Sequence
from typing import Generator
from typing import Optional

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter
from fastapi import Query
from fastapi import Depends
from fastapi.responses import JSONResponse
from fastapi.responses import RedirectResponse

from app.rc import sync
from app.db.utils import delete
from app.db.utils import Cleaner
from app.db.models import Channel
from app.db.models import Client

from app.api.utils import get_state
from app.api.utils import create_response
from app.api.v1.responses import CHANNEL_NOT_FOUND
from app.api.v1.responses import ASSISTANT_NOT_FOUND
from app.api.v1.responses import WRONG_CHANNEL_TYPE
from app.api.v1.endpoints.utils import get_assist_by_hash
from app.api.v1.endpoints.utils import get_channel_by_hash
from app.api.v1.endpoints.channel.avito.add import add_avito
from app.api.v1.endpoints.channel.avito.add import AvitoDataScheme
from app.api.v1.endpoints.channel.avito.callback import router as callback_router
from app.api.v1.endpoints.channel.settings import router as settings_router
from app.api.v1.endpoints.channel.toggle import router as toggle_router


router = APIRouter()
router.include_router(toggle_router, prefix="/toggle")
router.include_router(settings_router, prefix="/settings")
router.include_router(callback_router, prefix="/avito/callback")


class TelegramDataScheme(BaseModel):
  token: str


class BodyScheme(BaseModel):
  assistant_id: str
  name: str
  type: Literal["input", "output"]
  data: Optional[Union[AvitoDataScheme, TelegramDataScheme]] = None


async def add_input(channel: str, *args: Any) -> Union[RedirectResponse, JSONResponse]:
  match channel:
    case "avito":
      return await add_avito(*args)
    case "telegram":
      # TODO: impl
      ...
  return create_response(ok=False)


async def add_output(channel: str) -> JSONResponse:
  match channel:
    case "telegram":
      # TODO: impl
      ...
  return create_response(ok=False)


def is_fits(channel: Channel, name: Optional[str], type: Optional[str]) -> bool:
  if not type and not name: return True
  if type and not name: return channel.type.value == type
  if name and not type: return channel.name == name
  if type and name:
    return channel.type.value == type and channel.name == name
  assert False, "in is_fits"


def sorted(
    channels: Sequence,
    name: Optional[str],
    type: Optional[str]
) -> Generator[Channel]:
  return (channel for channel in channels if is_fits(channel, name, type))


@router.delete("")
async def delete_channel(
    id: str = Query(None),
    client: Client = Depends(get_state("client")),
    session: AsyncSession = Depends(get_state("session"))
) -> JSONResponse:
  if id:
    channel = await get_channel_by_hash(session, id, client.id)
    if channel:
      await delete(channel, session)
      return create_response(ok=True)
  return CHANNEL_NOT_FOUND


@router.get("")
async def get_channels(
    name: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    assistant_id: Optional[str] = Query(None),
    client: Client = Depends(get_state("client"))
) -> JSONResponse:
  channels = []
  for assistant in client.assistants:
    if assistant_id is not None and assistant_id != assistant.hash:
      continue
    for channel in sorted(assistant.channels, name, type):
      channels.append({
        "id": channel.hash,
        "name": channel.name,
        "type": channel.type.value,
        "status": channel.status.value,
        "chat_types": channel.chat_types,
        "data": channel.user_data
      })
  return create_response(ok=True, data=channels)


@router.post("", response_model=None)
@sync("client", fields=["id"])
async def add_channel(
    body: BodyScheme,
    client: Client = Depends(get_state("client")),
    cleaner: Cleaner = Depends(get_state("cleaner")),
    session: AsyncSession = Depends(get_state("session"))
) -> Union[RedirectResponse, JSONResponse]:
  assistant = await get_assist_by_hash(session, body.assistant_id, client.id)
  if not assistant:
    return ASSISTANT_NOT_FOUND
  match body.type:
    case "input":
      return await add_input(body.name, body.data, assistant.id, client.id, cleaner, session)
    case "output":
      return await add_output(body.name)
  return WRONG_CHANNEL_TYPE
