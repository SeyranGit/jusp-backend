__all__ = [
  'MessageType',
  'ContentModel',
  'MessageModel'
]

from typing import Union
from typing import Annotated
from typing import Literal

from pydantic import BaseModel
from pydantic import StringConstraints


type MessageType = Union[
  Literal['text']
  # ...
]


class ContentModel(BaseModel):
  text: Annotated[str, StringConstraints(min_length=1)]


class MessageModel(BaseModel):
  id: str
  author_id: int
  created: int
  content: ContentModel
  type: MessageType
  direction: Union[Literal['in'], Literal['out']]
