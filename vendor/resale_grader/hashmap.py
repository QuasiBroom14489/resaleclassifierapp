class HashMap:
    # want to make iterable for search
    def __contains__(self, item):
        return self.get(item) is not None

    # Tombstone for deletion of key if loop hits a TOMBSTONE it keeps searching
    TOMBSTONE = object()

    def __init__(self, capacity=8):
        self.capacity = capacity
        self.size = 0
        self.keys = [None] * capacity
        self.values = [None] * capacity

    # using djb2 hashing algorithm.  Allows us to convert string into integer while accounting for order of chars so "abc" does not just hash to
    # same as "cba"
    # the hexadecimal just keeps the result within 32 bits

    def hash(self, key):
        h = 5381
        # condition stored as ints which messes with ahsh function. convert to string first
        key = str(key)
        for char in key:
            h = (h * 33 + ord(char)) & 0xFFFFFFFF
        return h % self.capacity

    # linear probing and wrap around

    def put(self, key, value):

        if (self.size + 1) / self.capacity > 0.7:
            self.resize()

        index = self.hash(key)

        # make put handle tombstones.
        # reuse deleted indicies
        firstTombstone = None

        while self.keys[index] is not None:
            # Check at every index, so it must be inside loop. Do not automatically stop when found because the key could
            # still exist further down in code
            if self.keys[index] is self.TOMBSTONE:
                if firstTombstone is None:
                    firstTombstone = index

            # account for wrap around and duplicate keys
            if self.keys[index] == key:
                self.values[index] = value
                return

            index = (index + 1) % self.capacity

        if firstTombstone is not None:
            index = firstTombstone

        self.keys[index] = key
        self.values[index] = value
        self.size += 1

    # add __setitem__ magic method so that index works with hashMap and
    # helps with testing
    def __setitem__(self, key, value):
        self.put(key, value)

    # default=None to allow for a parameter for custom
    # return val by default it is none thus default=None
    def get(self, key, default=None):
        # find start
        index = self.hash(key)
        startIndex = index

        # search
        while self.keys[index] is not None:
            if self.keys[index] == key:
                return self.values[index]

            index = (index + 1) % self.capacity
            # prevent infinite loop
            if index == startIndex:
                return default

        return default

    def loadFactor(self) -> float:
        return (self.size + 1) / self.capacity

    # Save existing keys and values
    # Double the capacity
    # Create new empty arrays
    # Reinsert every key-value pair

    def resize(self):
        oldKeys = self.keys
        oldValues = self.values

        self.capacity *= 2
        self.keys = [None] * self.capacity
        self.values = [None] * self.capacity
        self.size = 0

        for i in range(len(oldKeys)):
            if oldKeys[i] is not None:
                self.put(oldKeys[i], oldValues[i])

    def delete(self, key):
        index = self.hash(key)
        startIndex = index

        while self.keys[index] is not None:
            if self.keys[index] == key:
                self.keys[index] = self.TOMBSTONE
                self.values[index] = None
                self.size -= 1
                return

            index = (index + 1) % self.capacity

            if index == startIndex:
                return
