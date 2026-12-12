"""Build the single-file module from its parts.

``quantum_revertic.py`` is the deliverable: one self-contained file with no
dependencies beyond numpy.  It is assembled from the numbered parts in this
directory, in this order::

    _p01 .. _p14   the library and the six demos
    _p16           the self-test suite
    _p15           the command line interface (it calls the self-test)

Run ``python build.py`` to regenerate the deliverable.
"""

from __future__ import annotations

import pathlib
import sys

#: The parts, in the order they are concatenated.
PART_ORDER = [
    "_p01.py", "_p02.py", "_p03.py", "_p04.py", "_p05.py", "_p06.py",
    "_p07.py", "_p08.py", "_p09.py", "_p10.py", "_p11.py", "_p12.py",
    "_p13.py", "_p14.py", "_p16.py", "_p15.py",
]

#: The generated file.
OUTPUT = "quantum_revertic.py"


def build(directory: pathlib.Path) -> pathlib.Path:
    """Concatenate the parts and write the deliverable."""
    chunks = []
    for name in PART_ORDER:
        source = directory / name
        if not source.exists():
            raise SystemExit(f"missing part: {source}")
        chunks.append(source.read_text(encoding="utf-8"))
    text = "".join(chunks)
    target = directory / OUTPUT
    target.write_text(text, encoding="utf-8", newline="\n")
    return target


def main() -> int:
    directory = pathlib.Path(__file__).resolve().parent
    target = build(directory)
    print(f"wrote {target} ({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
