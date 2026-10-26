"""Content-based interest profile built from user feedback."""

from collections import defaultdict


class PreferenceModel:
    def __init__(self, initial=None):
        self._weights = defaultdict(float)
        for interest, weight in (initial or {}).items():
            self.set_interest(interest, weight)

    def set_interest(self, interest, weight):
        key = str(interest).strip().lower()
        if not key:
            raise ValueError("Interest cannot be empty.")
        value = float(weight)
        if not 0 <= value <= 1:
            raise ValueError("Interest weight must be between 0 and 1.")
        self._weights[key] = value

    def update(self, interests, signal=1.0, learning_rate=0.2):
        signal, learning_rate = float(signal), float(learning_rate)
        if not -1 <= signal <= 1 or not 0 < learning_rate <= 1:
            raise ValueError("signal must be -1..1 and learning_rate must be 0..1.")
        for interest in interests:
            key = str(interest).strip().lower()
            if key:
                self._weights[key] = min(1.0, max(0.0, self._weights[key] + learning_rate * signal))
        return self

    def as_dict(self):
        return dict(sorted(self._weights.items(), key=lambda pair: (-pair[1], pair[0])))

    def top_interests(self, limit=5):
        return list(self.as_dict().items())[:max(0, int(limit))]
