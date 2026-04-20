__all__ = ['router']

from fastapi import APIRouter

from app.api.v1.endpoints.verify import router as verify_router
from app.api.v1.endpoints.signin import router as signin_router
from app.api.v1.endpoints.signup import router as signup_router
from app.api.v1.endpoints.refresh import router as refresh_router
from app.api.v1.endpoints.assistant.root import router as assistant_router
from app.api.v1.endpoints.channel.root import router as channel_router


router = APIRouter()
router.include_router(signin_router, prefix="/signin")
router.include_router(signup_router, prefix="/signup")
router.include_router(verify_router, prefix="/verify")
router.include_router(refresh_router, prefix="/refresh")
router.include_router(assistant_router, prefix="/assistant")
router.include_router(channel_router, prefix="/channel")
