"""Stage each conversion beside its outputs and reuse resources across files."""

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from contextlib import ExitStack
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory

from .planning import Conversion
from .powerpoint import export_pptx, powerpoint_session
from .render import invert_pdf


def _publish(staged: Path, output: Path, overwrite: bool) -> None:
    if overwrite:
        staged.replace(output)
    elif os.name == "nt":
        staged.rename(output)
    else:
        # Unlike POSIX rename, link fails if another writer just created the file.
        output.hardlink_to(staged)


class Batch:
    def __init__(self, resources: ExitStack, dpi: int, workers: int, overwrite: bool):
        self.resources = resources
        self.dpi = dpi
        self.workers = workers
        self.overwrite = overwrite
        self._pool: ProcessPoolExecutor | None = None
        self._capacity = 0
        resources.callback(self.close_pool)

    @cached_property
    def powerpoint(self):
        return self.resources.enter_context(powerpoint_session())

    def close_pool(self) -> None:
        if self._pool is not None:
            self._pool.shutdown()
            self._pool = None

    def get_pool(self, size: int) -> ProcessPoolExecutor:
        # Don't start more processes than there are pages, even on fork-based systems.
        if self._pool is None or self._capacity < size:
            self.close_pool()
            self._pool = ProcessPoolExecutor(max_workers=size)
            self._capacity = size
        return self._pool

    def convert(self, conversion: Conversion) -> None:
        source, standard, dark = conversion.source, conversion.standard, conversion.dark
        destination = standard or dark
        assert destination is not None
        destination.parent.mkdir(parents=True, exist_ok=True)
        for output in (standard, dark):
            if output is not None and output.exists() and not self.overwrite:
                raise FileExistsError(
                    f"Output already exists: {output}. Use --overwrite."
                )

        with TemporaryDirectory(prefix=".pptx2pdf-", dir=destination.parent) as temp:
            staging = Path(temp)
            normal_pdf = source
            if source.suffix.lower() == ".pptx":
                normal_pdf = staging / "standard.pdf"
                export_pptx(self.powerpoint, source, normal_pdf)
            dark_pdf = staging / "dark.pdf"
            if dark is not None:
                try:
                    invert_pdf(
                        normal_pdf, dark_pdf, self.dpi, self.workers, self.get_pool
                    )
                except BrokenProcessPool:
                    self.close_pool()
                    raise

            for staged, output in ((normal_pdf, standard), (dark_pdf, dark)):
                if output is not None:
                    _publish(staged, output, self.overwrite)
                    print(f"{source.name} -> {output}", flush=True)


def run_batch(
    conversions: list[Conversion], dpi: int, workers: int, overwrite: bool
) -> int:
    failures = 0
    with ExitStack() as resources:
        batch = Batch(resources, dpi, workers, overwrite)
        for conversion in conversions:
            try:
                batch.convert(conversion)
            except Exception as error:  # noqa: BLE001 - isolate failures to one input
                failures += 1
                print(f"Error converting {conversion.source}: {error}", file=sys.stderr)
    return failures
