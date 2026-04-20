__all__ = ['AccountModel']

from typing import Optional

from pydantic import BaseModel
from pydantic import EmailStr
from pydantic import HttpUrl


class AccountModel(BaseModel):
  id: int
  name: str
  email: Optional[EmailStr] = None
  phone: int
  phones: list[str]
  profile_url: HttpUrl
