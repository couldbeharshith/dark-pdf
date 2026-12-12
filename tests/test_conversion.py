"""Regression tests using temporary inputs. No Office installation required."""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pymupdf

from dark_pdf.cli import main
from dark_pdf.planning import collect_inputs, plan_conversions


class ConversionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.output = self.root / "pdfs"

    def run_cli(self, *args):
        self.errors = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(self.errors):
            return main([str(self.root), "--dpi", "72", *args])

    def make_pdf(self, name):
        with pymupdf.open() as pdf:
            for width in (80, 100, 120):
                page = pdf.new_page(width=width, height=60)
                page.draw_rect((10, 10, 30, 30), fill=(0, 0, 0))
            pdf.save(self.root / name)

    def test_modes_and_same_stem_priority(self):
        inputs = {self.root / f"a.{ext}": self.output for ext in ("pdf", "pptx")}
        for mode, names in {
            "auto": ["a.pdf", "a_dark.pdf"],
            "pdf": ["a.pdf"],
            "dark": ["a_dark.pdf", "a_pdf_dark.pdf"],
            "both": ["a.pdf", "a_dark.pdf", "a_pdf_dark.pdf"],
        }.items():
            with self.subTest(mode=mode):
                jobs = plan_conversions(inputs, mode)
                paths = [p.name for job in jobs for p in (job.standard, job.dark) if p]
                self.assertEqual(paths, names)

    def test_recursive_discovery_skips_output_and_deduplicates(self):
        nested = self.root / "unit"
        nested.mkdir()
        source = nested / "Slides.PPTX"
        source.touch()
        self.output.mkdir()
        (self.output / "old.pdf").touch()
        inputs = collect_inputs([self.root, source], self.output, recursive=True)
        self.assertEqual(inputs, {source: self.output / "unit"})

    def test_output_never_replaces_an_input(self):
        sources = ["x.pptx", "x.pdf", "x_pptx.pdf"]
        inputs = {self.root / name: self.root for name in sources}
        (job,) = plan_conversions(inputs, "pdf")
        self.assertEqual(job.standard, self.root / "x_pptx_2.pdf")

    def test_parallel_render_matches_serial_and_preserves_order(self):
        for name in ("a.pdf", "b.pdf"):
            self.make_pdf(name)
        self.assertEqual(
            self.run_cli("--workers", "1", "-o", str(self.root / "serial")), 0
        )
        self.assertEqual(self.run_cli("--workers", "2"), 0)
        for name in ("a_dark.pdf", "b_dark.pdf"):
            with (
                pymupdf.open(self.root / "serial" / name) as serial,
                pymupdf.open(self.output / name) as parallel,
            ):
                self.assertEqual([p.rect.width for p in parallel], [80, 100, 120])
                for a, b in zip(serial, parallel):
                    pixels = b.get_pixmap()
                    self.assertEqual(a.get_pixmap().samples, pixels.samples)
                    self.assertLess(pixels.pixel(1, 1)[0], 10)
                    self.assertGreater(pixels.pixel(20, 20)[0], 245)

    def test_failure_continues_and_overwrite_is_opt_in(self):
        self.make_pdf("a.pdf")
        self.make_pdf("b.pdf")
        self.output.mkdir()
        existing = self.output / "a_dark.pdf"
        existing.write_bytes(b"existing")
        self.assertEqual(self.run_cli("--workers", "1"), 1)
        self.assertIn("1 of 2 input files failed", self.errors.getvalue())
        self.assertEqual(existing.read_bytes(), b"existing")
        self.assertTrue((self.output / "b_dark.pdf").is_file())
        self.assertEqual(self.run_cli("--workers", "1", "--overwrite"), 0)
        self.assertTrue(existing.read_bytes().startswith(b"%PDF"))

    @patch("dark_pdf.pipeline.powerpoint_session")
    @patch("dark_pdf.pipeline.export_pptx")
    def test_pptx_batch_reuses_one_session(self, export, session):
        for name in ("first.pptx", "second.pptx"):
            (self.root / name).touch()
        export.side_effect = lambda app, source, target: target.write_bytes(b"export")
        self.assertEqual(self.run_cli("-p"), 0)
        session.assert_called_once()
        self.assertEqual(export.call_count, 2)
        self.assertEqual(
            sorted(p.name for p in self.output.iterdir()), ["first.pdf", "second.pdf"]
        )

    @patch("dark_pdf.pipeline.powerpoint_session")
    @patch("dark_pdf.pipeline.export_pptx")
    def test_failed_dark_render_keeps_both_outputs_unpublished(self, export, session):
        (self.root / "deck.pptx").touch()
        export.side_effect = lambda app, source, target: target.write_bytes(b"bad PDF")
        self.assertEqual(self.run_cli("-b"), 1)
        session.assert_called_once()
        export.assert_called_once()
        self.assertEqual(list(self.output.iterdir()), [])
