"""Render ordered page ranges in separate processes, each with its own document."""

from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, wait
from io import BytesIO
from pathlib import Path


def render_dark_pages(
    source: Path, destination: Path, start: int, stop: int, dpi: int, *, final: bool
) -> None:
    import pymupdf
    from PIL import Image, ImageOps

    with pymupdf.open(source) as original, pymupdf.open() as result:
        for index in range(start, stop):
            page = original[index]
            pixmap = page.get_pixmap(dpi=dpi, alpha=False)
            # Keep the pixmap alive while Pillow reads its buffer without a bytes copy.
            size = (pixmap.width, pixmap.height)
            gray = Image.frombytes("RGB", size, pixmap.samples_mv).convert("L")
            del pixmap
            with BytesIO() as jpeg:
                ImageOps.invert(gray).save(
                    jpeg, format="JPEG", quality=85, optimize=True
                )
                dark_page = result.new_page(
                    width=page.rect.width, height=page.rect.height
                )
                dark_page.insert_image(dark_page.rect, stream=jpeg.getvalue())
        # Deduplicate and compress once, when writing the final document.
        result.save(destination, garbage=4 if final else 0, deflate=final)


def _page_count(source: Path) -> int:
    import pymupdf

    try:
        with pymupdf.open(source) as doc:
            if doc.needs_pass:
                raise ValueError("The PDF requires a password.")
            if not len(doc):
                raise ValueError("The PDF has no pages.")
            return len(doc)
    except pymupdf.FileDataError as error:
        # Release the failed open's traceback and file handle before Windows cleanup.
        message = str(error)
    raise ValueError(message)


def invert_pdf(
    source: Path,
    destination: Path,
    dpi: int,
    workers: int,
    get_pool: Callable[[int], ProcessPoolExecutor],
) -> None:
    import pymupdf

    page_count = _page_count(source)
    workers = min(workers, page_count)
    if workers == 1:
        render_dark_pages(source, destination, 0, page_count, dpi, final=True)
        return

    pool = get_pool(workers)
    chunks = [destination.with_name(f"chunk-{i}.pdf") for i in range(workers)]
    futures = []
    try:
        for i, chunk in enumerate(chunks):
            start = i * page_count // workers
            stop = (i + 1) * page_count // workers
            futures.append(
                pool.submit(
                    render_dark_pages, source, chunk, start, stop, dpi, final=False
                )
            )
    finally:
        # Even on failure, no worker may still be writing when staging is removed.
        wait(futures)
    for future in futures:
        future.result()

    with pymupdf.open() as result:
        for chunk in chunks:
            with pymupdf.open(chunk) as part:
                result.insert_pdf(part)
        result.save(destination, garbage=4, deflate=True)
