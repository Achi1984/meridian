"""Independent streaming reference for the BTC daily-opening regime."""

from collections import deque


class Filter:
    def __init__(self):
        self._prices = deque(maxlen=20)
        self._state = 0

    def push(self, price):
        if len(self._prices) == 20:
            if price > max(self._prices):
                self._state = 1
            elif price < min(self._prices):
                self._state = -1
        self._prices.append(price)
        return self._state
