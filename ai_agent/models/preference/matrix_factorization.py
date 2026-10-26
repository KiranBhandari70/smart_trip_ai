"""Lightweight explicit-feedback matrix factorization using NumPy SGD."""

import numpy as np


class MatrixFactorization:
    def __init__(self, factors=16, learning_rate=0.01, regularization=0.02,
                 epochs=100, random_state=42):
        if factors < 1 or epochs < 1 or learning_rate <= 0 or regularization < 0:
            raise ValueError("Invalid matrix factorization settings.")
        self.factors, self.learning_rate = factors, learning_rate
        self.regularization, self.epochs = regularization, epochs
        self.random_state = random_state
        self.user_factors = self.item_factors = None
        self.global_mean = 0.0

    def fit(self, user_ids, item_ids, ratings):
        users, items, values = np.asarray(user_ids), np.asarray(item_ids), np.asarray(ratings, dtype=float)
        if not (len(users) == len(items) == len(values)) or len(values) == 0:
            raise ValueError("user_ids, item_ids, and ratings must have equal non-zero lengths.")
        if not np.isfinite(values).all():
            raise ValueError("Ratings must be finite.")
        self.user_index = {value: index for index, value in enumerate(dict.fromkeys(users.tolist()))}
        self.item_index = {value: index for index, value in enumerate(dict.fromkeys(items.tolist()))}
        rng = np.random.default_rng(self.random_state)
        self.user_factors = rng.normal(0, 0.1, (len(self.user_index), self.factors))
        self.item_factors = rng.normal(0, 0.1, (len(self.item_index), self.factors))
        self.global_mean = float(values.mean())
        samples = [(self.user_index[u], self.item_index[i], r) for u, i, r in zip(users, items, values)]
        for _ in range(self.epochs):
            rng.shuffle(samples)
            for user, item, rating in samples:
                u = self.user_factors[user].copy()
                v = self.item_factors[item].copy()
                error = rating - self.global_mean - np.dot(u, v)
                self.user_factors[user] += self.learning_rate * (error * v - self.regularization * u)
                self.item_factors[item] += self.learning_rate * (error * u - self.regularization * v)
        return self

    def predict(self, user_id, item_id):
        if self.user_factors is None:
            raise RuntimeError("Call fit() before predict().")
        user, item = self.user_index.get(user_id), self.item_index.get(item_id)
        if user is None or item is None:
            return self.global_mean
        return float(self.global_mean + np.dot(self.user_factors[user], self.item_factors[item]))
