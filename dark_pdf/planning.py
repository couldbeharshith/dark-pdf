"""Discover inputs and reserve output names before writing any files."""

import os
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_SUFFIXES = {".pptx", ".pdf"}


@dataclass
class Conversion:
    source: Path
    standard: Path | None
    dark: Path | None


def _candidates(folder: Path, destination: Path, recursive: bool):
    if not recursive:
        yield from folder.iterdir()
        return
    for root, directories, files in os.walk(folder):
        parent = Path(root)
        if parent == destination.parent:
            directories[:] = [
                name for name in directories if parent / name != destination
            ]
        for name in files:
            yield parent / name


def collect_inputs(
    paths: list[Path], output_dir: Path | None, recursive: bool
) -> dict[Path, Path]:
    inputs = {}
    for path in paths:
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
            inputs.setdefault(path.resolve(), output_dir or path.parent / "pdfs")
        elif path.is_dir():
            destination = (output_dir or path / "pdfs").resolve()
            candidates = _candidates(path, destination, recursive)
            for candidate in sorted(
                p for p in candidates if p.suffix.lower() in SUPPORTED_SUFFIXES
            ):
                if not candidate.is_file():
                    continue
                relative_parent = candidate.parent.relative_to(path)
                inputs.setdefault(candidate.resolve(), destination / relative_parent)
        else:
            raise ValueError(f"Expected an existing PPTX, PDF, or folder: {path}")
    return inputs


def plan_conversions(inputs: dict[Path, Path], mode: str) -> list[Conversion]:
    reserved = set(inputs)

    def output_path(folder: Path, source: Path, suffix: str) -> Path:
        path = folder / f"{source.stem}{suffix}.pdf"
        resolved = path.resolve()
        if resolved in reserved:
            name = f"{source.stem}_{source.suffix[1:].lower()}"
            path = folder / f"{name}{suffix}.pdf"
            index = 2
            while (resolved := path.resolve()) in reserved:
                path = folder / f"{name}_{index}{suffix}.pdf"
                index += 1
        reserved.add(resolved)
        return path

    conversions = []
    # Give PPTX exports first choice of names when a same-stem PDF is also an input.
    for source in sorted(
        inputs, key=lambda path: (path.suffix.lower() == ".pdf", path)
    ):
        folder = inputs[source]
        is_pptx = source.suffix.lower() == ".pptx"
        if not is_pptx and mode == "pdf":
            continue
        standard = None
        dark = None
        if is_pptx and mode in {"auto", "pdf", "both"}:
            standard = output_path(folder, source, "")
        if not is_pptx or mode in {"dark", "both"}:
            dark = output_path(folder, source, "_dark")
        conversions.append(Conversion(source, standard, dark))
    return conversions
