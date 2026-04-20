__all__ = [
  'ImageModel',
  'ContextValueModel',
  'ContextModel',
  'LinkModel',
  'LastMessageContentModel',
  'LastMessageModel',
  'AvatarImagesModel',
  'PublicUserProfileModel',
  'UserModel',
  'ChatModel',
  'ChatsModel'
]

from typing import Optional

from pydantic import BaseModel
from pydantic import HttpUrl
from pydantic import field_validator


class ImageModel(BaseModel):
  count: Optional[int] = None
  main: Optional[dict[str, HttpUrl]] = None


class ContextValueModel(BaseModel):
  id: int
  images: Optional[ImageModel] = None
  price_string: Optional[str] = None
  status_id: Optional[int] = None
  title: str
  url: str
  user_id: Optional[int] = None

  @field_validator('url')
  def validate_url(cls, value: str) -> str:
    if value == "":
      return value
    return HttpUrl(value) # type: ignore


class ContextModel(BaseModel):
  type: str
  value: ContextValueModel


class LinkModel(BaseModel):
  text: str
  url: str


class LastMessageContentModel(BaseModel):
  link: Optional[LinkModel] = None


class LastMessageModel(BaseModel):
  author_id: int
  content: LastMessageContentModel
  created: int
  direction: str
  id: str
  type: str


class AvatarImagesModel(BaseModel):
  default: HttpUrl
  images: dict[str, HttpUrl]


class PublicUserProfileModel(BaseModel):
  avatar: AvatarImagesModel
  item_id: int
  url: HttpUrl
  user_id: int


class UserModel(BaseModel):
  id: int
  name: str
  public_user_profile: PublicUserProfileModel


class ChatModel(BaseModel):
  id: str
  context: ContextModel
  created: int
  last_message: LastMessageModel
  updated: int
  users: list[UserModel]


class ChatsModel(BaseModel):
  chats: list[ChatModel]
