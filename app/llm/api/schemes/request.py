__all__ = [
  "MessageScheme",
  "TextContentScheme",
  "ImageContentScheme",
  "ImageUrlScheme",
  "FunctionDescriptionScheme",
  "ToolScheme",
  "RequestScheme",
  "FunctionPropertyScheme",
  "FunctionParametersScheme"
]

from typing import Literal
from typing import Optional
from typing import Union

from pydantic import BaseModel


class ImageUrlScheme(BaseModel):
  url: str
  detail: Optional[str] = None


class ImageContentScheme(BaseModel):
  type: str = "image_url"
  image_url: ImageUrlScheme


class TextContentScheme(BaseModel):
  type: str = "text"
  text: str


class MessageScheme(BaseModel):
  role: Literal["user", "assistant", "system", "tool"]
  content: Union[str, TextContentScheme, ImageContentScheme]
  name: Optional[str] = None
  tool_call_id: Optional[str] = None


class FunctionPropertyScheme(BaseModel):
  type: str = "string"
  description: Optional[str] = None


class FunctionParametersScheme(BaseModel):
  type: str = "object"
  required: list[str]
  properties: dict[str, FunctionPropertyScheme]


class FunctionDescriptionScheme(BaseModel):
  description: Optional[str] = None
  name: str
  parameters: FunctionParametersScheme


class ToolScheme(BaseModel):
  type: str = "function"
  function: FunctionDescriptionScheme


class RequestScheme(BaseModel):
  messages: list[MessageScheme]
  model: str
  temperature: Optional[float] = None
  tools: Optional[list[ToolScheme]] = None
