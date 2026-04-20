__all__ = ["router"]

from typing import Optional
from typing import Literal
from typing import Union
from typing import cast

from pydantic import BaseModel
from pydantic import model_validator

from sqlalchemy import select
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter
from fastapi import Query
from fastapi import Depends
from fastapi.responses import JSONResponse

from app.rc import sync
from app.db.models import Assistant
from app.db.models import Client

from app.llm.client import TargetDataScheme
from app.llm.prompt import PromptContentScheme
from app.llm.prompt import build_prompt

from app.api.utils import get_state
from app.api.utils import create_response
from app.api.v1.endpoints.utils import get_assist_by_hash
from app.api.v1.responses import ASSISTANT_NOT_FOUND
from app.api.v1.responses import ASSISTANT_ALREADY_EXISTS


router = APIRouter()


class PromptSettingsScheme(BaseModel):
  type: Literal["object", "text"]
  content: Union[PromptContentScheme, str]

  @model_validator(mode="after")
  def validate_type_content(self) -> "PromptSettingsScheme":
    if self.type == "object" and not isinstance(self.content, PromptContentScheme):
      raise ValueError('For type "object" content must be a json object')
    elif self.type == "text" and not isinstance(self.content, str):
      raise ValueError('For type "text" content must be a string')
    return self


class SettingsScheme(BaseModel):
  name: Optional[str] = None
  context_size: Optional[int] = None
  read_delay: Optional[int] = None          # TODO: Создать ограничения, наример, 5...10
  answer_delay: Optional[int] = None        # TODO: Создать ограничения, наример, 5...10
  target_data: Optional[list[TargetDataScheme]] = None
  prompt: Optional[PromptSettingsScheme] = None


class BodyScheme(BaseModel):
  id: str
  settings: SettingsScheme


def get_prompt(prompt_settings: PromptSettingsScheme, assistant: Assistant) -> str:
  settings_dump = MutableDict(prompt_settings.model_dump(mode="json", exclude_none=True))
  match prompt_settings.type:
    case "text":
      assistant.raw_prompt = settings_dump
      return cast(str, prompt_settings.content)
    case "object" if not isinstance(prompt_settings.content, str):
      content = prompt_settings.content
      if (assistant.raw_prompt
          and "content" in assistant.raw_prompt
          and isinstance(assistant.raw_prompt["content"], dict)):
        assistant.raw_prompt["content"].update(settings_dump["content"])
        flag_modified(assistant, "raw_prompt")
        content = PromptContentScheme(**(assistant.raw_prompt["content"]))
      else:
        assistant.raw_prompt = settings_dump
      return build_prompt(content)
  assert False, "prompt_settings.type is not valid"


@router.get("")
async def get_settings(
    id: str = Query(None),
    client: Client = Depends(get_state("client")),
    session: AsyncSession = Depends(get_state("session"))
) -> JSONResponse:
  assistant = await get_assist_by_hash(session, id, client.id)
  if not assistant:
    return ASSISTANT_NOT_FOUND
  return create_response(
    ok=True,
    settings={
      "name": assistant.name,
      "read_delay": assistant.read_delay,
      "answer_delay": assistant.answer_delay,
      "context_size": assistant.context_size,
      "prompt": assistant.raw_prompt,
      "target_data": assistant.target_data
    }
  )


@router.post("")
@sync("body", fields=["id"])
async def set_settings(
    body: BodyScheme,
    client: Client = Depends(get_state("client")),
    session: AsyncSession = Depends(get_state("session"))
) -> JSONResponse:
  if body.settings.name is not None and (
    await session.scalar(
      select(Assistant).where(
        (Assistant.name == body.settings.name) & 
        (Assistant.client_id == client.id) & 
        (Assistant.hash != body.id)
      )
    )
  ):
    return ASSISTANT_ALREADY_EXISTS
  assistant = await get_assist_by_hash(session, body.id, client.id)
  if not assistant:
    return ASSISTANT_NOT_FOUND
  for key in SettingsScheme.model_fields:
    value = getattr(body.settings, key)
    if value is not None:
      match key:
        case "target_data":
          value = [target_data.model_dump(mode="json") for target_data in value]
        case "prompt":
          value = get_prompt(value, assistant)
      setattr(assistant, key, value)
  await session.commit()
  return create_response(ok=True)
