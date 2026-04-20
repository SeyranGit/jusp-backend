import asyncio
import aiohttp

from request import Mode
from request import tasks
from request import request
from request import set_base_url
from request import set_mode
from request import update_state
from request import get_session


global_lock = asyncio.Lock()

set_mode(Mode._async)
set_base_url('http://localhost:8080/api/v1')


@request('signup/', method='post')
async def test_signup(response: aiohttp.ClientResponse) -> None:
  # print(await response.json())
  ...


@request('verify/', method='post')
async def test_verify(response: aiohttp.ClientResponse) -> None:
  async with global_lock:
    json = await response.json()
    update_state('tokens', json, rewrite=False)


@request('signin/', method='post')
async def test_singin(response: aiohttp.ClientResponse) -> None:
  # print(await response.json())
  ...


@request(
  'refresh/',
  method='post',
  state={
    'json': {
      'token': 'tokens.data.refresh_token'
    }
  }
)
async def test_refresh(response: aiohttp.ClientResponse) -> None:
  json = await response.json()
  print(json)
  async with global_lock:
    update_state('tokens', json, rewrite=False)


@request(
  'integrations/input/avito/',
  method='post',
  state={
    'headers': {
      'Authorization': 'Bearer {tokens.data.access_token}'
    }
  }
)
async def test_add_avito_integration(response: aiohttp.ClientResponse) -> None:
  print('Location:', response.headers.get('location'))
  ...


@request(
  'integrations/',
  'integrations/?type=input',
  'integrations/?type=output',
  'integrations/?platform=telegram',
  'integrations/?platform=telegram&type=input',
  'integrations/?platform=telegram&type=output',
  'integrations/?platform=avito',
  'integrations/?platform=avito&type=input',
  'integrations/?platform=avito&type=output',
  method='get',
  state={
    'headers': {
      'Authorization': 'Bearer {tokens.data.access_token}'
    }
  }
)
async def test_get_integrations(response: aiohttp.ClientResponse) -> None:
  print(await response.json())
  ...


@request(
  'integrations/toggle',
  method='post',
  state={
    'headers': {
      'Authorization': 'Bearer {tokens.data.access_token}'
    }
  }
)
async def test_toggle_integration(response: aiohttp.ClientResponse) -> None:
  print(await response.json())
  ...


async def close() -> None:
  session = await get_session()
  await session.close()


async def main() -> None:
  # for i in range(300):
  # test_signup(email='...@gmail.com', username='Seyran', password='1010abc1010')
  # test_verify(email='...@gmail.com', code='174578')
  # test_singin(login='Seyran', password='1010abc1010')
  # test_refresh()
  # test_add_avito_integration()
  for i in range(100):
    # test_get_integrations()
    test_toggle_integration(
      action='enable', # enable, disable, reboot
      integration_data={
        'type': 'input',
        'platform': 'avito',
        'index': 0
      }
    )

  #   test_toggle_integration(
  #     action='disable', # enable, disable, reboot
  #     integration_data={
  #       'type': 'input',
  #       'platform': 'avito',
  #       'index': 0
  #     }
  #   )
  # test_toggle_integration(
  #   action='disable', # enable, disable, reboot
  #   integration_data={
  #     'type': 'input',
  #     'platform': 'avito',
  #     'index': 0
  #   }
  # )
  await asyncio.wait(tasks)


asyncio.run(main())
asyncio.run(close())
