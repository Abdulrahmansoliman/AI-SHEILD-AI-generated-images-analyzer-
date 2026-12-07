"""Per-browser analysis state; obsolete work must never replace a new upload."""
from __future__ import annotations

import threading


class WorkspaceState:
    def __init__(self):
        self._lock = threading.Lock()
        self.revision = 0
        self.image = None
        self.model = None
        self.result = None

    def __deepcopy__(self, memo):
        # Gradio copies the initial State for each browser session.
        return type(self)()

    def invalidate(self, image, model):
        with self._lock:
            self.revision += 1
            self.image, self.model, self.result = image, model, None
            return self.revision

    def is_current(self, revision):
        with self._lock:
            return self.revision == revision

    def commit(self, revision, result):
        with self._lock:
            if self.revision != revision:
                return False
            self.result = result
            return True

    def snapshot(self):
        with self._lock:
            return self.revision, self.image, self.model, self.result
