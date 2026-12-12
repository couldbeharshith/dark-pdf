# dark-pdf

Turn a PDF into a dark grayscale copy, or export a PowerPoint presentation as a standard PDF, a dark PDF, or both.

Dark copies use inverted page images. They keep the page size and order, but text is no longer searchable or selectable. Keep the original for links, text selection, and color.

## Quick start

Use Python 3.10 or newer. On Windows, run these commands in a terminal. On macOS or Linux, replace `py` with `python3`.

```sh
git clone https://github.com/couldbeharshith/dark-pdf.git
cd dark-pdf
py -m pip install .
py main.py --help
```

PDF conversion works without Office. PPTX conversion requires Windows and the desktop version of Microsoft PowerPoint.

If you use [uv](https://docs.astral.sh/uv/), run `uv sync --locked` instead of the pip install step. You can then use `uv run main.py` or `uv run dark-pdf`.

## Examples

```sh
py main.py "lecture notes.pdf"
py main.py slides.pptx -b
py main.py "course notes" -dr -o converted
py main.py notes.pdf --dpi 150 --workers 2 --overwrite
```

Pass any mix of files and folders. With no paths, the command scans the current folder. By default, outputs go in `pdfs/` beside each input file or inside each input folder. For example, `slides.pptx -b` creates `pdfs/slides.pdf` and `pdfs/slides_dark.pdf`.

| Mode | PPTX input | PDF input |
| --- | --- | --- |
| `-a` or `--mode auto` (default) | Standard | Dark |
| `-p` or `--mode pdf` | Standard | Skip |
| `-d` or `--mode dark` | Dark | Dark |
| `-b` or `--mode both` | Standard and dark | Dark |

Use `-r` to include subfolders and preserve their layout. Choose another output folder with `-o PATH`. Existing outputs are protected unless you pass `--overwrite`.

Dark pages render at 300 DPI using up to four processes by default. Lower `--dpi` for faster, smaller copies or use `--workers 1` to reduce memory use.

The pip install also provides `dark-pdf` and `pptx2pdf` commands. Both accept the same arguments.
