"""Native C++ compiler discovery for cross-platform firmware parity tests."""

import os
from pathlib import Path
import shutil


def cpp_compiler() -> str:
    """Resolve CXX, PATH compilers, or standard MSYS2 installs; fail with setup guidance."""
    configured = os.getenv("CXX")
    if configured:
        resolved = shutil.which(configured)
        if resolved:
            return resolved
        candidate = Path(configured).expanduser()
        if candidate.is_file():
            return str(candidate.resolve())
        raise RuntimeError(f"CXX is set to {configured!r}, but that compiler was not found.")

    for command in ("g++", "clang++", "c++"):
        resolved = shutil.which(command)
        if resolved:
            return resolved
    if os.name == "nt":
        for candidate in (
            Path("C:/msys64/ucrt64/bin/g++.exe"),
            Path("C:/msys64/mingw64/bin/g++.exe"),
        ):
            if candidate.is_file():
                return str(candidate)
    raise RuntimeError(
        "No native C++ compiler found. Install a C++17 toolchain or set CXX to its executable path."
    )
