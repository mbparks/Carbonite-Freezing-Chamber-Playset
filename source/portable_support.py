"""Optional renderer dependencies without a machine-specific installation path.

No executable or font is bundled here. The original Linux fonts are preferred
when installed; fallback fonts can change the typography of regenerated art.
Released artwork remains associated with verification/tooling_baseline/.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil


def blender_executable() -> str:
    """Resolve one executable path, without a shell or command-line splitting."""
    override = os.environ.get("BLENDER_EXECUTABLE")
    candidate = os.path.expanduser(override) if override else "blender"
    resolved = shutil.which(candidate)
    if resolved:
        return resolved
    if override:
        raise FileNotFoundError(
            "BLENDER_EXECUTABLE does not identify an executable: " + override
        )
    raise FileNotFoundError(
        "Blender is required for rendering. Install it on PATH or set "
        "BLENDER_EXECUTABLE to its executable file."
    )


def _font_pairs(preferred: str = "dejavu"):
    """Yield installed regular/bold font candidates in a stable order."""
    families = {
        "dejavu": [
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            ("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
             "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"),
            ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
        ],
        "open_sans": [
            ("/usr/share/fonts/truetype/open-sans/OpenSans-Regular.ttf",
             "/usr/share/fonts/truetype/open-sans/OpenSans-Bold.ttf"),
            ("OpenSans-Regular.ttf", "OpenSans-Bold.ttf"),
        ],
        "liberation": [
            ("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
             "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
            ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
            ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
        ],
    }
    order = [preferred] + [name for name in families if name != preferred]
    for name in order:
        yield from families.get(name, ())
    for folder in (
        Path("/System/Library/Fonts/Supplemental"),
        Path("/Library/Fonts"),
        Path.home() / "Library" / "Fonts",
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
    ):
        yield (str(folder / "Arial.ttf"), str(folder / "Arial Bold.ttf"))
        yield (str(folder / "arial.ttf"), str(folder / "arialbd.ttf"))
    # ReportLab ships Vera in its own package; use it only when installed.
    try:
        import reportlab
    except ImportError:
        return
    folder = Path(reportlab.__file__).resolve().parent / "fonts"
    yield (str(folder / "Vera.ttf"), str(folder / "VeraBd.ttf"))


def pillow_font(size: int, bold: bool = False):
    """Find an installed font, then fall back to Pillow's built-in default."""
    from PIL import ImageFont

    for pair in _font_pairs():
        try:
            return ImageFont.truetype(pair[int(bold)], size)
        except (OSError, ValueError):
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow versions before the scalable default font.
        return ImageFont.load_default()


def register_pdf_font_pair(prefix: str = "WiringSans") -> tuple[str, str]:
    """Prefer Open Sans; use system alternatives or ReportLab's bundled Vera."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont, TTFError

    names = (prefix, prefix + "-Bold")
    for regular, bold in _font_pairs(preferred="open_sans"):
        try:
            fonts = (TTFont(names[0], regular), TTFont(names[1], bold))
        except (OSError, ValueError, TTFError):
            continue
        for font in fonts:
            pdfmetrics.registerFont(font)
        return names
    # A minimal ReportLab install still has the standard PDF fonts.
    return ("Helvetica", "Helvetica-Bold")
