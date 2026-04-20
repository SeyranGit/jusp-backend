__all__ = ["router"]

import hashlib

from typing import Annotated

from pydantic import BaseModel
from pydantic import StringConstraints

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Query
from fastapi.responses import JSONResponse

from app.rc import sync
from app.db.utils import delete
from app.db.models import Client
from app.db.models import Assistant
from app.api.utils import get_state
from app.api.utils import create_response
from app.api.v1.responses import ASSISTANT_ALREADY_EXISTS
from app.api.v1.responses import ASSISTANT_NOT_FOUND
from app.api.v1.endpoints.utils import get_assist_by_hash
from app.api.v1.endpoints.assistant.settings import router as settings_router


class BodyScheme(BaseModel):
  name: Annotated[str, StringConstraints(min_length=1, max_length=30)]


router = APIRouter()
router.include_router(settings_router, prefix="/settings")


@router.get("")
async def get_assistant(client: Client = Depends(get_state("client"))) -> JSONResponse:
  assistants = []
  for assistant in client.assistants:
    assistants.append({
      "id": assistant.hash,
      "name": assistant.name,
      "channels": [
        channel.name
        for channel in assistant.channels
      ]
    })
  return create_response(ok=True, data=assistants)


@router.delete("")
async def delete_assistant(
    id: str = Query(None),
    client: Client = Depends(get_state("client")),
    session: AsyncSession = Depends(get_state("session"))
) -> JSONResponse:
  if id:
    assistant = await get_assist_by_hash(session, id, client.id)
    if assistant:
      await delete(assistant, session)
      return create_response(ok=True)
  return ASSISTANT_NOT_FOUND


@router.post("")
# NOTE: В текущей реализации он блокирует не только в рамках одного клиента,
# ..... а глобально всех кто отправил тело с одинаковым именем.
# ..... Решение номер 1: Добавить возможность указывать несколько arg_name в sync,
# ..... реализовать парсинг fields=["client.id"] или что еще круче,
# ..... реализовать слудующий синтаксис: "name&client.id".
@sync("body", fields=["name"])
async def create_assistant(
    body: BodyScheme,
    client: Client = Depends(get_state("client")),
    session: AsyncSession = Depends(get_state("session"))
) -> JSONResponse:
  if await session.scalar(
    select(Assistant).where(
      (Assistant.name == body.name) & (Assistant.client_id == client.id)
    )
  ):
    return ASSISTANT_ALREADY_EXISTS
  hash = hashlib.sha256(f"{body.name}-:-{client.id}".encode()).hexdigest()
  session.add(
    Assistant(
      hash=hash,
      name=body.name,
      client_id=client.id
    )
  )
  await session.commit()
  return create_response(ok=True, id=hash)
