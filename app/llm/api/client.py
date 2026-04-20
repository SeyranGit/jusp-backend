__all__ = ["OpenRouterApiClient"]

from typing import Any

from app import settings
from app.base_client import validate
from app.base_client import Headers
from app.base_client import BaseAPIClient

from app.llm.api.schemes.response import ResponseScheme
from app.llm.api.schemes.request import MessageScheme
from app.llm.api.schemes.request import RequestScheme


class OpenRouterApiClient(BaseAPIClient):
  def get_headers(self, headers: Headers, endpoint: str) -> Headers:
    headers["Authorization"] = f"Bearer {settings.OPEN_ROUTER_API_KEY}"
    headers["Content-Type"] = "application/json"
    return headers

  @validate(ResponseScheme)
  async def completions(
      self,
      prompt: str,
      request: RequestScheme
  ) -> Any:
    request.messages.append(MessageScheme(role="system", content=prompt))
    return await self.post(
      "api/v1/chat/completions",
      json=request.model_dump(mode="json", exclude_none=True)
    )
