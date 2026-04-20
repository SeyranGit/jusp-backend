__all__ = ["split"]


def is_separator(char: str) -> bool:
  return char in {".", ",", "\r", "\n", " ", ":", ";"}


def get_sep_index(text: str, max_size: int, search_area: int) -> int:
  index = max_size - 1
  while index >= 0 and not is_separator(text[index]):
    if ((max_size - 1) - index) > search_area:
      return max_size - 1
    index -= 1
  return index


def split_by_separators(text: str, max_size: int, search_area: int) -> list[str]:
  result = []
  while len(text) > max_size:
    index = get_sep_index(text, max_size, search_area)
    result.append(text[:index])
    text = text[index + (0 if text[index] == "." else 1):]
  if text:
    result.append(text)
  return result


def split_by_sentences(text: str) -> list[str]:
  sentences = []
  while True:
    dot_index = text.find(".")
    if dot_index == -1:
      break
    sentences.append(text[:dot_index + 1].strip())
    text = text[dot_index + 1:].lstrip()
  if text:
    sentences.append(text.strip())
  return sentences


def split(text: str, max_size: int, search_area: int) -> list[str]:
  # TODO: В случае, когда перед точкой (.) стоит цифра, не считать это за завершение предложения
  if max_size <= 0:
    raise ValueError("max_size must be a positive number.")
  result = []
  current_chunk = ""
  for sentence in split_by_sentences(text):
    separator = " " if current_chunk else ""
    if max_size > (
      len(current_chunk) + 
      len(sentence) + 
      len(separator)
    ):
      current_chunk = f"{current_chunk}{separator}{sentence}".strip()
    else:
      if current_chunk:
        result.append(current_chunk)
      if len(sentence) > max_size:
        result.extend(split_by_separators(sentence, max_size, search_area))
        current_chunk = ""
      else:
        current_chunk = sentence
  if current_chunk:
    result.append(current_chunk)
  return result
