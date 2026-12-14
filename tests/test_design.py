import re
import unittest
from unittest.mock import Mock
from server import homepage
from reference_library import GUIDE_DATA
from ui import serve_art, guide_index, illustrate

class DesignTests(unittest.TestCase):
    def test_art_and_navigation(self):
        home = homepage()
        self.assertIn('src="/art/mark.svg"', home)
        self.assertIn('role="search" action="/search"', home)
        self.assertIn('href="/materials/compare?', home)
        library = guide_index(GUIDE_DATA)
        for slug in GUIDE_DATA:
            path = '/guides/' + slug
            self.assertIn('href="' + path + '"', library)
            self.assertIn('<img', illustrate(path, ''))
        for path in set(re.findall(r'/art/[a-z-]+[.](?:webp|svg)', home + library)):
            receiver = Mock()
            self.assertTrue(serve_art(receiver, path))
            status, data, mime = receiver.reply.call_args.args
            self.assertEqual(status, 200, path)
            self.assertTrue(mime.startswith('image/'))
            self.assertGreater(len(data), 100)
        self.assertIn('fragrance-small.webp', home)

    def test_only_image_assets(self):
        receiver = Mock()
        for path in ('/art/../server.py','/art/other.svg','/art/.env','/art/missing.webp'):
            self.assertTrue(serve_art(receiver, path))
            self.assertEqual(receiver.reply.call_args.args[0], 404)
        serve_art(receiver, '/favicon.svg')
        self.assertIn(b'#39786b', receiver.reply.call_args.args[1])
