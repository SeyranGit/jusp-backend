__all__ = ['run']

import uvicorn
import logging

from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import settings
from app.cm import ChannelManager
from app.db.utils import Cleaner

from app.api.router import router
from app.api.v1.middlewares import TokenMiddleware
from app.api.v1.middlewares import BaseMiddleware
from app.api.v1.middlewares import ExceptionMiddleware


app = FastAPI(title="InaAPI")
app.include_router(router)


async def run(
    db_session_maker: async_sessionmaker[AsyncSession],
    imanager: ChannelManager,
    cleaner: Cleaner
) -> None:
  app.add_middleware(
    TokenMiddleware,
    paths={
      '/api/v1/assistant',
      '/api/v1/assistant/settings',
      '/api/v1/channel',
      '/api/v1/channel/settings',
      '/api/v1/channel/toggle',
      '/api/v1/integrations',
      '/api/v1/integrations/config',
      '/api/v1/integrations/toggle',
      '/api/v1/integrations/add/input/avito',
      '/api/v1/integrations/add/input/telegram',
    }
  )
  app.add_middleware(
    BaseMiddleware,
    session_maker=db_session_maker,
    imanager=imanager,
    cleaner=cleaner
  )
  app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*']
  )
  app.add_middleware(ExceptionMiddleware)
  logging.info("Server Ready") # TODO:log
  return await uvicorn.Server(
    uvicorn.Config(
      app,
      host=settings.SERVER_HOST,
      port=settings.SERVER_PORT,
      # access_log=False,
      # reload=False,
      # lifespan="off",
    )
  ).serve()
