__all__ = ["router"]

from enum import Enum
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter
from fastapi import status
from fastapi import Depends
from fastapi.responses import JSONResponse

from app.db.models import Channel
from app.db.models import Client

from app.cm import ChannelManager
from app.cm import Result
from app.rc import sync

from app.api.utils import get_state
from app.api.utils import create_response
from app.api.v1.responses import CHANNEL_NOT_FOUND
from app.api.v1.endpoints.utils import get_channel_by_hash


router = APIRouter()


class ActionEnum(Enum):
  enable = "enable"
  disable = "disable"
  reboot = "reboot"


class BodyScheme(BaseModel):
  id: str
  action: ActionEnum


def get_response(result: Result) -> JSONResponse:
  match result:
    case Result.OK:
      return create_response(ok=True)
    case Result.ALREADY_ACTIVE:
      return create_response(
        ok=True,
        detail={
          'ru': 'Канал уже активирована.',
          'en': 'The channel is already activated.'
        }
      )
    case Result.WAS_NOT_ACTIVE:
      return create_response(
        ok=True,
        detail={
          'ru': 'Канал уже находится в неактивном состоянии.',
          'en': 'The channel is already in inactive state.'
        }
      )
    case Result.PLATFORM_NOT_FOUND:
      return create_response(
        ok=False,
        status_code=status.HTTP_404_NOT_FOUND,
        detail={
          'ru': 'Канал не найдена.',
          'en': 'Channel not found.'
        }
      )
    case Result.NO_PROMPT:
      return create_response(
        ok=False,
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={
          'ru': 'Нейронная сеть еще не обучена.',
          'en': 'The neural network has not yet been trained.'
        }
      )
    case Result.ERROR:
      return create_response(
        ok=False,
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail={
          'ru': 'Произошла неизвестная ошибка.',
          'en': 'An unknown error occurred.'
        }
      )


async def _toggle(
    session: AsyncSession,
    action: ActionEnum,
    imanager: ChannelManager,
    channel: Channel
) -> JSONResponse:
  result = None
  match action:
    case ActionEnum.enable:
      result = await imanager.enable(session, channel)
    case ActionEnum.disable:
      result = await imanager.disable(session, channel)
    case ActionEnum.reboot:
      result = await imanager.reboot(session, channel)
    case _:
      assert result, "Result is None."
  return get_response(result)


@router.post("")
@sync("body", fields=["id"])
async def toggle(
    body: BodyScheme,
    client: Client = Depends(get_state("client")),
    imanager: ChannelManager = Depends(get_state("imanager")),
    session: AsyncSession = Depends(get_state("session"))
) -> JSONResponse:
  channel = await get_channel_by_hash(session, body.id, client.id)
  if channel:
    return await _toggle(session, body.action, imanager, channel)  
  return CHANNEL_NOT_FOUND
