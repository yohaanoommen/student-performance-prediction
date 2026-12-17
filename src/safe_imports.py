"""Resilient loading of compiled libraries on machines with Windows Smart App Control.

Smart App Control (Windows Application Control) sometimes refuses to load an unsigned
compiled extension such as ``pandas/_libs/internals.pyd`` while it checks the file's
reputation, and then allows it a moment later. Python already discards the module whose
import failed; we additionally drop this project's own half-imported modules (never compiled
extensions, which cannot be loaded twice in one process) and retry.
"""

import importlib
import sys
import time

HEAVY_MODULES = ("numpy", "pandas", "pyarrow", "plotly.express", "plotly.graph_objects")
_PURGE_PREFIXES = ("src.",)
_KEEP = {"src.config", "src.ui", "src.safe_imports"}


def is_policy_block(error: BaseException) -> bool:
    text = str(error).lower()
    return "application control" in text or "dll load failed" in text


def _purge_partial_modules() -> None:
    for name in list(sys.modules):
        if name in _KEEP:
            continue
        if name.startswith(_PURGE_PREFIXES):
            sys.modules.pop(name, None)
    importlib.invalidate_caches()


def preload(attempts: int = 6, delay: float = 1.5) -> None:
    """Import the compiled libraries, retrying through transient policy blocks.

    Raises the last ImportError if every attempt is refused.
    """
    last_error = None
    for attempt in range(attempts):
        try:
            for name in HEAVY_MODULES:
                importlib.import_module(name)
            return
        except ImportError as error:
            if not is_policy_block(error):
                raise
            last_error = error
            _purge_partial_modules()
            time.sleep(delay * (attempt + 1))
    raise last_error
