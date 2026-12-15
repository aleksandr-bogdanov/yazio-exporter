"""Write sensitive files without exposing partial or broadly readable data."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TextIO


@contextmanager
def open_private_output(
    filename: str | os.PathLike[str], *, newline: str | None = None
) -> Iterator[TextIO]:
    """Write in the destination directory and replace the old file on success."""
    destination = Path(filename)
    output = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline=newline, dir=destination.parent, delete=False
    )
    temporary = Path(output.name)
    try:
        with output:
            if os.name == "posix" and os.fstat(output.fileno()).st_mode & 0o077:
                raise PermissionError("Output storage does not support private files. Use your private home directory.")
            yield output
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
