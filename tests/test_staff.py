import unittest
from staff import password_hash,verify,may_write
class StaffTests(unittest.TestCase):
    def test_password_hash(self):
        a=password_hash("long-ci-password-only")
        self.assertTrue(verify("long-ci-password-only",a))
        self.assertFalse(verify("incorrect-password",a))
        self.assertNotEqual(a,password_hash("long-ci-password-only"))
    def test_roles(self):
        self.assertTrue(may_write("editor","/admin/import",{}))
        self.assertFalse(may_write("editor","/admin/transition",{}))
        self.assertFalse(may_write("editor","/admin/document",{"verification":"issuer-confirmed"}))
        self.assertTrue(may_write("reviewer","/admin/transition",{}))
