__all__ = [
  'CallModel',
  'ImageSizesModel',
  'ImageModel',
  'ItemModel',
  'LinkPreviewModel',
  'LinkModel',
  'LocationModel',
  'VoiceModel',
  'ContentModel',
  'QuoteModel',
  'MessageModel',
  'MetaModel',
  'ContextModel'
]

from typing import Optional
from typing import Union
from typing import Literal

from pydantic import BaseModel
from pydantic import HttpUrl
from pydantic import Field


class CallModel(BaseModel):
  status: str
  target_user_id: int


class ImageSizesModel(BaseModel):
  size_1280x960: Optional[HttpUrl] = Field(alias="1280x960")
  size_140x105: Optional[HttpUrl] = Field(alias="140x105")
  size_32x32: Optional[HttpUrl] = Field(alias="32x32")
  size_640x480: Optional[HttpUrl] = Field(alias="640x480")


class ImageModel(BaseModel):
  sizes: ImageSizesModel


class ItemModel(BaseModel):
  image_url: Optional[HttpUrl] = None
  item_url: Optional[HttpUrl] = None
  price_string: Optional[str] = None
  title: Optional[str] = None


class LinkPreviewModel(BaseModel):
  description: Optional[str] = None
  domain: Optional[str] = None
  images: Optional[ImageSizesModel] = None
  title: Optional[str] = None
  url: Optional[HttpUrl] = None


class LinkModel(BaseModel):
  preview: Optional[LinkPreviewModel] = None
  text: Optional[str] = None
  url: Optional[str] = None


class LocationModel(BaseModel):
  kind: Optional[str] = None
  lat: Optional[float] = None
  lon: Optional[float] = None
  text: Optional[str] = None
  title: Optional[str] = None


class VoiceModel(BaseModel):
  voice_id: Optional[str] = None


class ContentModel(BaseModel):
  call: Optional[CallModel] = None
  flow_id: Optional[str] = None
  image: Optional[ImageModel] = None
  item: Optional[ItemModel] = None
  link: Optional[LinkModel] = None
  location: Optional[LocationModel] = None
  text: Optional[str] = None
  voice: Optional[VoiceModel] = None


class QuoteModel(BaseModel):
  author_id: int
  content: Optional[ContentModel] = None
  created: Optional[int] = None
  id: Optional[str] = None
  type: Optional[str] = None


class MessageModel(BaseModel):
  author_id: int
  content: ContentModel
  created: int
  direction: str
  id: str
  is_read: bool = Field(alias="isRead")
  quote: Optional[QuoteModel] = None
  read: Optional[int] = None
  type: Union[
    Literal["text"],
    Literal["image"],
    Literal["link"],
    Literal["item"],
    Literal["location"],
    Literal["call"],
    Literal["deleted"],
    Literal["voice"],
    Literal["system"]
  ]


class MetaModel(BaseModel):
  has_more: bool 


class ContextModel(BaseModel):
  messages: list[MessageModel]
  meta: MetaModel
