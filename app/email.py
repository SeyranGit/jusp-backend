__all__ = [
  'validate_email_domain',
  'send_email'
]

import logging
import asyncio
import aiodns
import aiosmtplib
import random
import string

from fastapi import HTTPException

from app import settings

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders


logger = logging.getLogger(settings.API_V1_LOGGER)


async def validate_email_domain(email: str) -> None:
  resolver = aiodns.DNSResolver()
  try:
    domain = email.split('@')[1]
    await resolver.query(domain, 'MX')
  except aiodns.error.DNSError as exc:
    match exc.args[0]:
      case 4 | 3:
        raise HTTPException(
          status_code=404,
          detail=[{
            'type': 'value_error',
            'email': email,
            'msg': {
              'ru': 'Указанной электронной почты не существует.',
              'en': 'The specified email address does not exist.'
            }
          }]
        )
      case 11:
        raise HTTPException(
          status_code=503,
          detail=[{
            'type': 'server_error',
            'msg': {
              'ru': 'Превышено время ожидания ответа от почтового сервера.',
              'en': 'Timeout waiting for a response from the mail server.'
            }
          }]
        )
      case _:
        raise HTTPException(
          status_code=500,
          detail=[{
            'type': 'unexpected_error',
            'msg': {
              'ru': 'Произошла непредвиденная ошибка при проверке домена электронной почты.',
              'en': 'An unexpected error occurred while checking the email domain.'
            }
          }]
        )


async def _send_email(
    sender_email: str,
    sender_password: str,
    recipient_email: str,
    subject: str,
    body: str,
    smtp_server: str,
    smtp_port: int
) -> None:
  msg = MIMEMultipart()
  msg['From'] = sender_email
  msg['To'] = recipient_email
  msg['Subject'] = subject
  msg.attach(MIMEText(body, 'plain'))
  async with aiosmtplib.SMTP(
      hostname=smtp_server,
      port=smtp_port,
      use_tls=True
  ) as client:
    await client.login(sender_email, sender_password)
    await client.sendmail(sender_email, recipient_email, msg.as_string())


def generate_code(length: int = settings.EMAIL_CODE_LENGTH) -> str:
  return ''.join(random.choices(string.digits, k=length))


def send_email(email: str, code: str) -> None:
  asyncio.create_task(
    _send_email(
      settings.EMAIL,
      settings.EMAIL_PASSWORD,
      email,
      'Подтверждение', f'Код: {code}',
      'smtp.gmail.com', 465
    )
  )
