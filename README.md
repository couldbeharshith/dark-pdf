# dark-pdf

Turn a PDF into a dark grayscale copy, or export a PowerPoint presentation as a standard PDF, a dark PDF, or both.

Dark copies use inverted page images. They keep the page size and order, but text is no longer searchable or selectable. Keep the original for links, text selection, and color.

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands in a terminal.

```sh
git clone https://github.com/couldbeharshith/dark-pdf.git
cd dark-pdf
uv sync --locked
uv run dark-pdf --help
```

PDF conversion works without Office. PPTX conversion requires Windows and the desktop version of Microsoft PowerPoint.

## Examples

```sh
uv run dark-pdf "lecture notes.pdf"
uv run dark-pdf slides.pptx -b
uv run dark-pdf "course notes" -dr -o converted
uv run dark-pdf notes.pdf --dpi 150 --workers 2 --overwrite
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

To run from any folder, install the command once with `uv tool install .` in the checkout. Both `dark-pdf` and `pptx2pdf` accept the same arguments.
