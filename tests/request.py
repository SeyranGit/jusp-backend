import sys
import asyncio
if sys.platform.startswith('win'):
  asyncio.set_event_loop_policy(
    asyncio.WindowsSelectorEventLoopPolicy()
  )

import requests
import typing
import json
import enum
import aiohttp


class Mode(enum.Enum):
  sync = "sync"
  _async = "async"


BASE_URL: typing.Optional[str] = None
MODE: Mode = Mode.sync
tasks: list[asyncio.Task] = []


def set_mode(mode: Mode) -> None:
  global MODE
  MODE = mode


def set_base_url(base_url: str) -> None:
  global BASE_URL
  BASE_URL = base_url


def _sync_request(endpoint: str, method: str = 'get', headers: dict = {}, json: dict = {}) -> requests.Response:
  if not BASE_URL:
    raise RuntimeError('BASE_URL is not init.')
  requester = getattr(requests, method)
  return requester(
    f'{BASE_URL}/{endpoint}',
    headers=headers,
    json=json,
    allow_redirects=False
  )


session: typing.Optional[aiohttp.ClientSession] = None
async def get_session() -> aiohttp.ClientSession:
  global session
  if not session:
    session = aiohttp.ClientSession()
  return session


type AsyncCallback = typing.Callable[[aiohttp.ClientResponse], typing.Coroutine]
type SyncCallback = typing.Callable[[requests.Response], None]


async def _async_request(
    afn: AsyncCallback,
    endpoint: str,
    method: str = 'get',
    headers: dict = {},
    json: dict = {}
) -> None:
  if not BASE_URL:
    raise RuntimeError('BASE_URL is not init.')
  session = await get_session()
  requester = getattr(session, method)
  async with requester(f'{BASE_URL}/{endpoint}', json=json, headers=headers, allow_redirects=False) as response:
    await afn(response)


def _request(
    fn: typing.Union[SyncCallback, AsyncCallback],
    *args: typing.Any,
    **kwargs: typing.Any
) -> typing.Union[requests.Response, asyncio.Task]:
  if MODE == Mode._async:
    task = asyncio.create_task(_async_request(typing.cast(AsyncCallback, fn), *args, **kwargs))
    tasks.append(task)
    return task
  return _sync_request(*args, **kwargs)


def update_state(key: str, value: typing.Any, rewrite: bool = True) -> None:
  loads: dict = json.load(open('state.json'))
  if not rewrite and loads.get(key, {}).get('ok'):
    return
  loads.update({key: value})
  json.dump(loads, open('state.json', 'w'))


def extract_path(string: str) -> tuple[typing.Optional[str], str]:
  if '{' in string and '}' in string:
    b1_index = string.index('{')
    b2_index = string.index('}')
    return string[:b1_index], string[b1_index + 1:b2_index]
  return None, string


def get_state(fields: dict[str, str]) -> dict:
  state = json.load(open('state.json'))
  result = {}
  for key, string in fields.items():
    deep = None
    before, path = extract_path(string)
    for namespace in path.split('.'):
      if not deep and namespace in state:
        deep = state[namespace]
      elif deep and namespace in deep:
        deep = deep[namespace]
    if isinstance(deep, str):
      result[key] = deep if not before else before + deep
  return result


type RequestReturnType = typing.Callable[[typing.Union[SyncCallback, AsyncCallback]], typing.Callable[..., None]]
def request(
    *endpoints: str,
    method: str,
    echo: bool = True,
    state: dict = {}
) -> RequestReturnType:
  def deco(fn: typing.Union[SyncCallback, AsyncCallback]) -> typing.Callable[..., None]:
    def wrapper(**kwargs: typing.Any) -> None:
      for endpoint in endpoints:
        response = _request(
          fn,
          endpoint,
          method.lower(),
          headers=get_state(state.get('headers', {})),
          json={
            **kwargs,
            **get_state(
              state.get('json', {})
            )
          }
        )        
        if isinstance(response, requests.Response):
          if echo:
            print('Status code:', response.status_code)
          typing.cast(SyncCallback, fn)(response)
    return wrapper
  return deco
