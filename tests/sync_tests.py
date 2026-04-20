import requests

from request import request
from request import Mode
from request import set_base_url
from request import set_mode
from request import update_state


set_mode(Mode.sync)
set_base_url('http://localhost:8080/api/v1')


@request('signup/', method='POST')
def test_signup(response: requests.Response) -> None:
  print(response.json())


@request('verify/', method='POST')
def test_verify(response: requests.Response) -> None:
  print(response.json())


@request('signin/', method='POST')
def test_singin(response: requests.Response) -> None:
  print(response.json())


@request(
  'refresh/',
  method='POST',
  state={
    'json': {
      'token': 'tokens.data.refresh_token'
    }
  }
)
def test_refresh(response: requests.Response) -> None:
  json = response.json()
  print(json)
  update_state('tokens', json)


@request(
  'integrations/input/avito/',
  method='POST',
  state={
    'headers': {
      'Authorization': 'Bearer {data.access_token}'
    }
  }
)
def test_add_avito_integration(response: requests.Response) -> None:
  print(response.headers.get('location'))


@request(
  'integrations/',
  'integrations/?type=input',
  'integrations/?type=output',
  'integrations/?platform=telegram',
  'integrations/?platform=avito',
  'integrations/?platform=telegram&type=input',
  'integrations/?platform=telegram&type=output',
  'integrations/?platform=avito&type=input',
  'integrations/?platform=avito&type=output',
  method='GET',
  state={
    'headers': {
      'Authorization': 'Bearer {tokens.data.access_token}'
    }
  }
)
def test_get_integrations(response: requests.Response) -> None:
  print(response.json())


@request('integrations/input/avito/callback?code=abc&state=abc', method='GET')
def test_avito_callback(response: requests.Response) -> None:
  print(response.text)


@request(
  'integrations/toggle',
  method='POST',
  state={
    'headers': {
      'Authorization': 'Bearer {tokens.data.access_token}'
    }
  }
)
def test_toggle_integration(response: requests.Response) -> None:
  print(response.json())


def main() -> None:
  # test_signup(email='...@gmail.com', username='Seyran', password='1010abc1010')
  # test_verify(email='...@gmail.com', code='563897')
  # test_singin(login='Seyran', password='1010abc1010')
  test_refresh()
  # test_add_avito_integration()
  # test_get_integrations()
  # test_toggle_integration(
  #   action='enable', # enable, disable, reboot
  #   integration_data={
  #     'type': 'input',
  #     'platform': 'avito',
  #     'index': 0
  #   }
  # )

# TODO: Запуск через аргументы командной строки
main()
