"""Execute the notebook in its own directory, replacing outputs only on success."""

from pathlib import Path
import nbformat
from nbclient import NotebookClient

file = Path("notebooks/004.ipynb")
book = nbformat.read(file, as_version=4)
NotebookClient(book, timeout=120, kernel_name="python3", record_timing=False).execute(
    cwd=str(file.parent.resolve())
)
nbformat.validate(book)
assert (
    sum(
        "image/png" in out.get("data", {})
        for cell in book.cells
        for out in cell.get("outputs", [])
    )
    == 10
)
nbformat.write(book, file)
