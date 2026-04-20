__all__ = ['ReadResponseModel']

from pydantic import BaseModel


class ReadResponseModel(BaseModel):
  ok: bool = True
