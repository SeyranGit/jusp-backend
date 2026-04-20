__all__ = ["LLMClient", "AnswerScheme", "TargetDataScheme"]

import json

from typing import Optional
from pydantic import BaseModel

from app import settings
from app.report import report

from app.llm.split import split
from app.llm.api.client import OpenRouterApiClient

from app.llm.api.schemes.response import FunctionCallScheme
from app.llm.api.schemes.response import MessageScheme as ResponseMessageScheme
from app.llm.api.schemes.response import ResponseScheme

from app.llm.api.schemes.request import MessageScheme as RequestMessageScheme
from app.llm.api.schemes.request import RequestScheme
from app.llm.api.schemes.request import ToolScheme
from app.llm.api.schemes.request import FunctionDescriptionScheme
from app.llm.api.schemes.request import FunctionParametersScheme
from app.llm.api.schemes.request import FunctionPropertyScheme


client = OpenRouterApiClient(settings.OPEN_ROUTER_BASE_URL)


def clean(content: str) -> str:
  chunks = []
  state = 0
  skip = False
  for i, char in enumerate(content):
    if skip:
      skip = False
      continue
    if state == 0 and char == "*" and content[i + 1] == "(":
      state = 1
    elif state == 1 and char == ")" and content[i + 1] == "*":
      state = 0
      skip = True
    elif state == 0:
      chunks.append(char)
  return "".join(chunks)


def get_call(message: ResponseMessageScheme) -> Optional[FunctionCallScheme]:
  if message.tool_calls:
    return message.tool_calls[0].function
  return None


def get_message(response: ResponseScheme) -> Optional[ResponseMessageScheme]:
  if response.choices:
    return response.choices[0].message
  return None


TARGET_DATA_FUNCTION_NAME = "save_user_data"
TARGET_DATA_FUNCTION_DESCRIPTION = "Сохраняет данные пользователя"


class TargetDataScheme(BaseModel):
  # [
  #   {
  #     "required": True,
  #     "target": "Имя",
  #     "description": "Имя пользователя"
  #   },
  #   {
  #     "required": True,
  #     "target": "Номер телефона",
  #     "description": "Номер телефона пользователя"
  #   }
  # ]
  required: bool = True
  target: str
  description: Optional[str] = None


class AnswerScheme(BaseModel):
  is_over: bool = False
  target_data: dict = {}
  messages: list[str] = []


class LLMClient:
  __slots__ = ("tool",)

  def __init__(self, target_data: Optional[list[dict]] = None) -> None:
    self.tool = self.create_tool([TargetDataScheme(**data) for data in target_data]) if target_data else None

  def create_tool(self, target_data: list[TargetDataScheme]) -> ToolScheme:
    parameters = FunctionParametersScheme(required=[], properties={})
    for data in target_data:
      if data.required and data.target not in parameters.required:
        parameters.required.append(data.target)
      parameters.properties[data.target] = FunctionPropertyScheme(description=data.description)
    return ToolScheme(
      function=FunctionDescriptionScheme(
        description=TARGET_DATA_FUNCTION_DESCRIPTION,
        name=TARGET_DATA_FUNCTION_NAME,
        parameters=parameters
      )
    )

  @report()
  async def generate_answer(self, model: str, prompt: str, context: list[RequestMessageScheme]) -> AnswerScheme:
    answer = AnswerScheme()
    request = RequestScheme(model=model, temperature=0.0, tools=[self.tool] if self.tool else None, messages=context)
    for i in range(2):
      response = await client.completions(prompt, request)
      message = get_message(response)
      if not message:
        break
      call = get_call(message)
      if call:
        request.tools = None
        answer.is_over = True
        answer.target_data = json.loads(call.arguments)
      if message.content:
        answer.messages = split(
          clean(message.content),
          max_size=settings.AVITO_MESSAGE_MAX_SIZE,
          search_area=settings.AVITO_MESSAGE_SEP_SEARCH_AREA
        )
        return answer
    # TODO: impl riase
    answer.messages = ["Упс..."]
    return answer
