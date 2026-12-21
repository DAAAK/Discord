class ClipError(Exception):
    """Refus expliqué au membre : clé de traduction (locales, « clip.… ») et ses valeurs."""

    def __init__(self, key: str, **values):
        super().__init__(key)
        self.key, self.values = key, values
