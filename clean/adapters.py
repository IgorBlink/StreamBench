"""Load a trusted local adapter with the StreamBench System interface."""
from contextlib import contextmanager
import importlib.util
from pathlib import Path

from .run import file_hash


class NoMasks:
    def reset(self, width, height, fps):
        pass

    def read(self, frame):
        return []


@contextmanager
def open_system(path):
    if not path:
        yield NoMasks(), {"name": "no-masks"}
        return
    path = Path(path).resolve()
    spec = importlib.util.spec_from_file_location("streambench_adapter", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    system = module.System([])
    try:
        yield system, {"name": path.stem, "sha256": file_hash(path)}
    finally:
        if hasattr(system, "close"):
            system.close()
