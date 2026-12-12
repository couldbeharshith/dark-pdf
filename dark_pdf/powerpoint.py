"""Manage one PowerPoint COM session on the main thread of a batch."""

from contextlib import contextmanager
from pathlib import Path

PP_SAVE_AS_PDF = 32


@contextmanager
def powerpoint_session():
    try:
        import pythoncom
        from win32com.client import DispatchEx, GetActiveObject
    except ImportError as error:
        raise RuntimeError(
            "PPTX export requires Windows, Microsoft PowerPoint and pywin32."
        ) from error

    pythoncom.CoInitialize()
    try:
        try:
            app = GetActiveObject("PowerPoint.Application")
            started_here = False
        except pythoncom.com_error:
            app = DispatchEx("PowerPoint.Application")
            started_here = True

        try:
            yield app
        finally:
            if started_here and app.Presentations.Count == 0:
                app.Quit()
    finally:
        pythoncom.CoUninitialize()


def export_pptx(app, source: Path, destination: Path) -> None:
    presentation = app.Presentations.Open(str(source), ReadOnly=True, WithWindow=False)
    try:
        presentation.SaveAs(str(destination), PP_SAVE_AS_PDF)
    finally:
        presentation.Close()
