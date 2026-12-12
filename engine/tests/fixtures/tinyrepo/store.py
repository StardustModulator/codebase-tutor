import time


class Store:
    def __init__(self):
        self.data = {}
        self.deadlines = {}

    def get(self, key):
        self.expire(key)
        return self.data.get(key)

    def set(self, key, value, ttl=None):
        self.data[key] = value
        if ttl is not None:
            self.deadlines[key] = time.time() + ttl

    def expire(self, key):
        deadline = self.deadlines.get(key)
        if deadline is not None and deadline <= time.time():
            self.data.pop(key, None)
            self.deadlines.pop(key, None)
