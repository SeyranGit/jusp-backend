__all__ = [
  'Payload',
  'gen_access_token',
  'gen_refresh_token',
  'decode_access_token',
  'create_refresh_token',
  'create_tokens'
]

import secrets
import jwt

from pydantic import BaseModel
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app import settings
from app.utils import get_hash
from app.utils import get_timedelta

from app.db.models import Client
from app.db.models import RefreshToken
from app.db.utils import Cleaner


class Payload(BaseModel):
  client_id: int
  username: str
  iat: float
  exp: float


def gen_access_token(client: Client) -> str:
  payload = {
    'client_id': client.id,
    'username': client.username,
    'iat': datetime.now().timestamp(),
    'exp': get_timedelta(
      days=settings.ACCESS_TOKEN_EXP_DAYS,
      minutes=settings.ACCESS_TOKEN_EXP_MINUTES,
      seconds=settings.ACCESS_TOKEN_EXP_SECONDS
    )
  }
  return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def gen_refresh_token() -> tuple[str, datetime]:
  return (
    secrets.token_hex(64),
    get_timedelta(
      days=settings.REFRESH_TOKEN_EXP_DAYS,
      minutes=settings.REFRESH_TOKEN_EXP_MINUTES,
      seconds=settings.REFRESH_TOKEN_EXP_SECONDS
    )
  )


def decode_access_token(token: str) -> Payload:
  return Payload(
    **
    jwt.decode(
      token,
      settings.SECRET_KEY,
      verify_exp=True,
      algorithms=["HS256"]
    )
  )


def create_refresh_token(
    session: AsyncSession,
    cleaner: Cleaner,
    client_id: int
) -> str:
  refresh_token, expires_at = gen_refresh_token()
  refresh_token_hash = get_hash(refresh_token)
  cleaner.add(RefreshToken, expires_at, refresh_token_hash=refresh_token_hash)
  session.add(
    RefreshToken(
      refresh_token_hash=refresh_token_hash,
      expires_at=expires_at,
      client_id=client_id
    )
  )
  return refresh_token


def create_tokens(
    session: AsyncSession,
    cleaner: Cleaner,
    client: Client
) -> dict[str, str]:
  return {
    'token_type': 'Bearer',
    'access_token': gen_access_token(client),
    'refresh_token': (
      create_refresh_token(
        session,
        cleaner,
        client.id
      )
    )
  }
