"""Integration control. Obscure the top tenth of each screen, regardless of text."""


class System:
    name = "top-band"

    def __init__(self, argv):
        self.metadata = {"version": "top-band-1", "purpose": "test only"}

    def reset(self, width, height, fps):
        self.box = (0, 0, width, height // 10)

    def read(self, frame):
        return [self.box]
