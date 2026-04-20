__all__ = ["ResponseScheme"]

from typing import Any
from typing import Literal
from typing import Optional

from pydantic import BaseModel


class ErrorResponseScheme(BaseModel):
  code: int
  message: str
  metadata: Optional[dict[str, Any]] = None


class FunctionCallScheme(BaseModel):
  name: str
  arguments: str


class ToolCallScheme(BaseModel):
  id: str
  type: Literal["function"]
  function: FunctionCallScheme


class MessageScheme(BaseModel):
  content: Optional[str] = None
  role: str
  tool_calls: Optional[list[ToolCallScheme]] = None


class DeltaScheme(BaseModel):
  content: Optional[str] = None
  role: str
  tool_calls: list[ToolCallScheme]


class ChoiceScheme(BaseModel):
  logprobs: Any = None
  finish_reason: Optional[str] = None
  native_finish_reason: Optional[str] = None
  index: int
  message: MessageScheme


class ResponseUsageScheme(BaseModel):
  prompt_tokens: int
  completion_tokens: int
  total_tokens: int


class ResponseScheme(BaseModel):
  id: str
  choices: list[ChoiceScheme]
  created: int
  model: str
  object: Literal["chat.completion", "chat.completion.chunk"]
  system_fingerprint: Optional[str] = None
  usage: Optional[ResponseUsageScheme] = None
