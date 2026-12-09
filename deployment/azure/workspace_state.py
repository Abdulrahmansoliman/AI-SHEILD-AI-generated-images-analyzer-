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
        self.photo = None
        self.photo_digest = None

    def __deepcopy__(self, memo):
        # Gradio copies the initial State for each browser session.
        return type(self)()

    def invalidate(self, image, model, *, clear_photo=False):
        with self._lock:
            if clear_photo or image != self.image or image is None:
                self.photo = self.photo_digest = None
            self.revision += 1
            self.image, self.model, self.result = image, model, None
            return self.revision

    def cached_photo(self, revision, digest):
        with self._lock:
            return self.photo if self.revision == revision and self.photo_digest == digest else None

    def cache_photo(self, revision, digest, photo):
        with self._lock:
            if self.revision == revision:
                self.photo_digest, self.photo = digest, photo

    def current_photo(self, revision):
        with self._lock:
            return self.photo if self.revision == revision else None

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
