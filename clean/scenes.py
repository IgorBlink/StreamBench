"""Every session has 12 input changes across 180 frames. Repeated frames still count."""
from . import dashboards, workspaces
from .canvas import Canvas

FPS = 30
DWELL = (30, 10, 5, 4, 3, 3, 3, 5, 12, 20, 35, 50)
RENDERERS = {kind: module.render for module in (workspaces, dashboards) for kind in module.KINDS}
SESSIONS = [(kind, v) for kind in RENDERERS for v in range(10)]


def render(kind, variant, step):
    c = Canvas(variant)
    RENDERERS[kind](c, kind, variant, step)
    if not c.words:
        raise ValueError(f"Missing text labels for {kind}-{variant}, step {step}")
    return c
