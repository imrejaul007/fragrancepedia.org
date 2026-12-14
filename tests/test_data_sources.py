import unittest
from data_sources import reviewed_rows
class TradeSourceTests(unittest.TestCase):
    def fixture(self):
        return dict(cmdCode="330290",partnerCode=0,flowCode="M",freqCode="A",reporterISO="ARE",classificationCode="H6",primaryValue=1000,netWgt=100,reporterCode=784,refYear=2024,isReported=True,isAggregate=False)
    def test_valid(self):self.assertEqual(len(reviewed_rows({"data":[self.fixture()]})),1)
    def test_wrong_code(self):
        x=self.fixture();x["cmdCode"]="330210"
        self.assertEqual(reviewed_rows({"data":[x]}),[])
    def test_duplicate(self):
        with self.assertRaises(ValueError):reviewed_rows({"data":[self.fixture(),self.fixture()]})
