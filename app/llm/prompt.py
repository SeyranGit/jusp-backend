__all__ = ["PromptContentScheme"]

from typing import Optional
from pydantic import BaseModel


class PromptContentScheme(BaseModel):
  target: Optional[str] = None
  context: Optional[str] = None
  llm_portrait: Optional[str] = None
  audience_portrait: Optional[str] = None
  facts: Optional[str] = None
  constraints: Optional[str] = None
  tone: Optional[str] = None
  answer_format: Optional[str] = None
  examples: Optional[str] = None


def build_prompt(content: PromptContentScheme) -> str:
  FIELDS_TO_HEADERS = [
    ("target", "ЦЕЛЬ"),
    ("context", "КОНТЕКСТ / ОПИСАНИЕ"),
    ("llm_portrait", "ОПИСАНИЕ LLM (Persona)"),
    ("audience_portrait", "ОПИСАНИЕ АУДИТОРИИ (Audience)"),
    ("facts", "КЛЮЧЕВЫЕ ФАКТЫ И ДАННЫЕ (Facts)"),
    ("constraints", "ОГРАНИЧЕНИЯ / ПРАВИЛА (Constraints)"),
    ("tone", "ТОНАЛЬНОСТЬ И СТИЛЬ (Tone)"),
    ("answer_format", "ЖЕЛАЕМЫЙ ФОРМАТ ОТВЕТА (Answer Format)"),
    ("examples", "ПРИМЕРЫ (Examples)")
  ]
  parts = []
  for field_name, header in FIELDS_TO_HEADERS:
    raw_value: Optional[str] = getattr(content, field_name)
    if raw_value is None:
      continue
    text = raw_value.strip()
    if not text:
      continue
    block = f"{header}:\n{text}\n"
    parts.append(block)
  return "\n".join(parts).strip()
