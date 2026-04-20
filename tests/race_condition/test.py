import typing
import asyncio
import aiohttp
import itertools
import sys


if sys.platform.startswith('win'):
  asyncio.set_event_loop_policy(
    asyncio.WindowsSelectorEventLoopPolicy()
  )


BASE_URL = "http://localhost:8080/api/v1"
ACCESS_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJjbGllbnRfaWQiOjE1LCJ1c2VybmFtZSI6IlNleXJhbjM2MCIsImlhdCI6MTc0ODA4MDY2My40NTgyMzMsImV4cCI6MTgxMTE1MjY2M30.5S9iInJl2FWtquDwWSxKT1m7yJUh6INm7LqhfOdMxWg"
REFRESH_TOKEN = "106379b1f3b175c2eec88131fdae4f639a019e7c17fc478af3eef1d212a887f546d4da09d5171c7e61071f748b618c66f53471f9085a7fac7b1946850abb207a"
tasks: list[asyncio.Task] = []


def signup_bodys() -> list:
  return [
    {
      "email": "...@gmail.com",
      "username": "Seyran", 
      "password": "1010abc1010"
    },
    {
      "email": "...@gmail.com",
      "username": "Goga", 
      "password": "1010abc1010"
    }
  ]


def signin_bodys() -> list:
  return [
    {
      "login": "...@gmail.com",
      "password": "1010abc1010"
    }
  ]


def verify_bodys() -> list:
  return [
    {
      "email": "...@gmail.com", 
      "code": "500212"
    },
    {
      "email": "...@gmail.com", 
      "code": "126629"
    }
  ]


def refresh_bodys() -> list:
  return [
    {
      "token": REFRESH_TOKEN
    }
  ]


def toggle_bodys() -> list:
  return [
    {
      "id": "60c37d1cdfd7db453519830e953d015ec779cdfdac36be58ca14179096d3a5c4",
      "action": action,
    }
    for action in ["enable", "disable", "reboot"]
  ]


def create_assistant_body() -> list:
  return [
    {
      "name": "Gugo 8"
    }
  ]


def assistant_settings_body() -> list:
  return [
    {
      "id": "bd18aa891c5f2bf55bf6d4f79058055750c2f17a7e5b1b804ac7fa19000637bb",
      "settings": {
        "read_delay": 10
      }
    },
    {
      "id": "bd18aa891c5f2bf55bf6d4f79058055750c2f17a7e5b1b804ac7fa19000637bb",
      "settings": {
        "read_delay": 15
      }
    },
  ]


def channel_body() -> list:
  return [
    {
      "assistant_id": "7c75ca3bc75753349dcc659537335257cd9c8d85d40289a58d695298a54a8d8b",
      "name": "avito",
      "type": "input",
      "data": {

      }
    }
  ]


def add_avito_callback(
    session: aiohttp.ClientSession,
    response: aiohttp.ClientResponse
) -> None:
  location = response.headers.get('location')
  if location and "state=" in location:
    state = location.split("state=")[1].split("&")[0]
    endpoint = "integrations/input/avito/callback"
    active, method, bodys, get_params, callback = endpoints[endpoint]
    for body in bodys:
      if get_params:
        tasks.append(
          asyncio.create_task(
            req(
              session,
              endpoint + get_params.format(state=state, code='123'),
              method,
              json=body,
            )
          )
        )


endpoints: dict[
  str,
  tuple[
    bool,
    str,
    list[typing.Optional[dict]],
    typing.Optional[str],
    typing.Optional[typing.Callable]
  ]
] = {
  "signup/": (False, 'POST', signup_bodys(), None, None),
  "signin/": (False, 'POST', signin_bodys(), None, None),
  "verify/": (False, 'POST', verify_bodys(), None, None),
  "refresh/": (False, 'POST', refresh_bodys(), None, None),

  # "assistant": (True, "POST", create_assistant_body(), None, None),
  "assistant": (False, "GET", [None], None, None),
  "assistant?id=107afce74d35d2191904c75d787361ff08c039a52450a1af252bc89df68ab515": (False, "DELETE", [None], None, None),

  "assistant/settings": (False, "POST", assistant_settings_body(), None, None),

  "channel": (True, 'POST', channel_body(), None, None),
  "channel/toggle": (False, 'POST', toggle_bodys(), None, None)
}


type Method = typing.Union[
  typing.Literal['POST'],
  typing.Literal['post'],
  typing.Literal['GET'],
  typing.Literal['get'],
  str
]


async def req(
    session: aiohttp.ClientSession,
    endpoint: str,
    method_name: Method,
    state: typing.Optional[str] = None,
    callback: typing.Optional[
      typing.Callable[
        [aiohttp.ClientSession, aiohttp.ClientResponse],
        typing.Any
      ]
    ] = None,
    **kwargs: typing.Any
) -> typing.Any:
  method = getattr(session, method_name.lower())
  async with method(f"{BASE_URL}/{endpoint}", allow_redirects=False, **kwargs) as response:
    response: aiohttp.ClientResponse # type: ignore
    if callback:
      callback(session, response)
    match response.content_type:
      case "application/octet-stream":
        return state, response.headers.get('location')
      case "application/json":
        return state, await response.json()
      case _:
        return state, await response.text()


async def print_results(tasks: list[asyncio.Task]) -> None:
  for task in tasks:
    if not task.done():
      await task
    print(task.result())


async def main() -> None:
  session = aiohttp.ClientSession()
  for i in range(50):
    for endpoint, (active, method, bodys, get_params, callback) in endpoints.items():
      if not active:
        continue
      for body in bodys:
        tasks.append(
          asyncio.create_task(
            req(
              session, endpoint, method,
              state=body["action"] if body and endpoint == "integrations/toggle" else endpoint,
              callback=callback,
              json=body, headers={
                "Authorization": f"Bearer {ACCESS_TOKEN}"
              }
            )
          )
        )
  if tasks:
    await asyncio.wait(tasks)
  await print_results(tasks)
  await session.close()


asyncio.run(main())
