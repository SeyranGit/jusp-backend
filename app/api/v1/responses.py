__all__ = [
  "INTEGRATION_NOT_FOUND",
  "ASSISTANT_NOT_FOUND",
  "ASSISTANT_ALREADY_EXISTS",
  "WRONG_CHANNEL_TYPE"
]

from fastapi import status

from app.api.utils import create_response
from app.api.v1.details import CHANNEL_NOT_FOUND as DETAIL_CHANNEL_NOT_FOUND
from app.api.v1.details import ASSISTANT_NOT_FOUND as DETAIL_ASSISTANT_NOT_FOUND
from app.api.v1.details import ASSISTANT_ALREADY_EXISTS as DETAIL_ASSISTANT_ALREADY_EXISTS
from app.api.v1.details import WRONG_CHANNEL_TYPE as DETAIL_WRONG_CHANNEL_TYPE


CHANNEL_NOT_FOUND = create_response(
  ok=False,
  status_code=status.HTTP_404_NOT_FOUND,
  detail=DETAIL_CHANNEL_NOT_FOUND
)
ASSISTANT_NOT_FOUND = create_response(
  ok=False,
  status_code=status.HTTP_404_NOT_FOUND,
  detail=DETAIL_ASSISTANT_NOT_FOUND
)
ASSISTANT_ALREADY_EXISTS = create_response(
  ok=False,
  status_code=status.HTTP_409_CONFLICT,
  detail=DETAIL_ASSISTANT_ALREADY_EXISTS
)
WRONG_CHANNEL_TYPE = create_response(
  ok=False,
  status_code=status.HTTP_400_BAD_REQUEST,
  detail=DETAIL_WRONG_CHANNEL_TYPE
)
