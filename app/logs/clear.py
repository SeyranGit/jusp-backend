import os


def clear() -> None:
  for root, dirs, files in os.walk(os.path.split(__file__)[0]):
    for file in files:
      ext = os.path.splitext(file)
      if len(ext) - 1 and (
        ext[1] == '.log'
        or ext[1].split('.')[1].isdigit()
      ):
        os.remove(os.path.join(root, file))


if __name__ == "__main__":
  clear()
