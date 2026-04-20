__all__ = ['TokensModel']

from typing import Literal
from pydantic import BaseModel


class TokensModel(BaseModel):
  access_token: str
  refresh_token: str
  expires_in: int
  scope: str
  token_type: Literal['Bearer']
