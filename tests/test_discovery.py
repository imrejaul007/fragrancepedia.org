import unittest
from discovery import pagination,graph,robots
class DiscoveryTests(unittest.TestCase):
    def test_pagination(self):
        self.assertEqual(pagination("/suppliers",2,"","",True),("/suppliers?page=2",False))
        self.assertTrue(pagination("/suppliers",1,"oud","AE",True)[1])
    def test_graph(self):
        g=graph("/","Home","Description")
        self.assertEqual({n["@type"] for n in g["@graph"]},{"Organization","WebSite","WebPage"})
        self.assertNotIn("aggregateRating",str(g))
    def test_robots(self):
        self.assertIn("OAI-SearchBot",robots())
