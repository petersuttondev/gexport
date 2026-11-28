import os
import textwrap

type StrPathLike = os.PathLike[str] | str


def if_none[T, U](value: T | None, default: U) -> T | U:
    return default if value is None else value


def heredoc(text: str) -> str:
    return textwrap.dedent(text).strip()
