# Working on dark-pdf

Use `uv sync --locked` to prepare the environment. Manage dependencies with `uv add` and `uv remove`. Commit `pyproject.toml` and `uv.lock` together when changing dependencies.

## Code map

- `dark_pdf/cli.py` parses arguments and reports exit codes. Keep `dark-pdf`, `pptx2pdf`, `python -m dark_pdf`, and the root Python launcher consistent.
- `planning.py` discovers inputs and reserves names. Preserve the caller's working directory, skip the output subtree, and reserve all source paths before assigning outputs.
- `pipeline.py` stages files and owns batch resources. Finish both renders before publishing either output. Continue to the next input after a conversion failure.
- `powerpoint.py` handles Windows COM. Keep imports lazy, open decks read-only, and never quit a pre-existing PowerPoint session.
- `render.py` renders inverted grayscale pages. Keep worker functions importable under Windows spawn. Each process must open its own document. Preserve page order, size, 300 DPI default, and JPEG quality 85.

## Verification

```sh
uv run --locked python -m unittest discover -s tests -v
uv run --locked dark-pdf --help
uv build
```

Tests generate inputs in temporary directories. For COM changes, also run `-b` on a disposable PPTX with desktop PowerPoint and check both outputs. For performance changes, compare the same files, DPI, and worker count and check page images as well as elapsed time.

Keep private documents, generated PDFs, local launchers such as batch files, and machine-specific paths out of Git. Keep user-facing documentation in the README.
