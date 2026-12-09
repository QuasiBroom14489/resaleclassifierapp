import unittest
from resale_grader.hashmap import HashMap

class TestHashMap(unittest.TestCase):
    def testPut(self):
        m = HashMap()
        m.put("nike", 10)
        m.put("nike", 20)

        self.assertEqual(m.size, 1)
        self.assertEqual(m.values.count(20), 1)

    def testGet(self):
        m = HashMap()
        m.put("nike", 100)
        m.put("adidas", 200)

        self.assertEqual(m.get("nike"), 100)
        self.assertEqual(m.get("adidas"), 200)
        self.assertIsNone(m.get("puma"))

    def testCollision(self):
        m = HashMap()
        m.hash = lambda key:0

        m.put("nike", 100)
        m.put("adidas", 200)

        self.assertEqual(m.get("nike"), 100)
        self.assertEqual(m.get("adidas"), 200)

    def testResize(self):
        m = HashMap()

        for i in range(6):
            m.put(str(i), i)

        self.assertEqual(m.capacity, 16)
        self.assertEqual(m.size, 6)
        for i in range(6):
            self.assertEqual(m.get(str(i)), i)

    def testDelete(self):
        m = HashMap()
        m.put("nike", 100)
        m.put("adidas", 200)

        m.delete("nike")

        self.assertEqual(m.get("nike"), None)
        self.assertEqual(m.get("adidas"), 200)
        self.assertEqual(m.size, 1)

    def testDeleteCollision(self):
        m = HashMap()
        m.hash = lambda key:0

        m.put("nike", 100)
        m.put("adidas", 200)
        m.put("puma", 300)

        m.delete("adidas")

        self.assertEqual(m.get("puma"), 300)
        self.assertIsNone(m.get("adidas"))
        self.assertEqual(m.size, 2)

    def testTombstoneReuse(self):
        m = HashMap()
        m.hash = lambda key:0

        m.put("nike", 100)
        m.put("adidas", 200)
        m.put("puma", 300)

        m.delete("adidas")
        m.put("reebok", 400)

        self.assertEqual(m.keys[1], "reebok")
        self.assertEqual(m.get("puma"), 300)
        self.assertEqual(m.size, 3)

    