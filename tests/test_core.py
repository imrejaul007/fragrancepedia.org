import unittest
from server import homepage,shell,json_safe,cards
from content import SECTIONS
class CoreTests(unittest.TestCase):
    def test_home(self):
        page=homepage()
        for k in ("suppliers","buyers","countries","fragrances","news"):
            self.assertNotIn('href="/'+k+'"',page)
        self.assertIn('href="/suppliers"',homepage(["suppliers"]))
        self.assertIn('href="/catalogue"',homepage(["fragrances"]))
        self.assertIn('href="/sourcing"',page)
        self.assertIn('href="/research"',page)
        self.assertIn('href="/faq"',page)
        self.assertIn("Free reference project",page)
    def test_safe_html(self):
        self.assertNotIn("<script>alert",shell("<script>alert","test","/",""))
        self.assertNotIn("</script>",json_safe({"x":"</script>"}))
    def test_empty(self):self.assertIn("No published records",cards([]))
if __name__=="__main__":unittest.main()
