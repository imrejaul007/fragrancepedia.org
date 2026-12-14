import unittest
from unittest.mock import Mock, patch
from scripts.editorial_release import changes, release, ACTOR
from record_ops import clean_record


class ReleaseTests(unittest.TestCase):
    def test_scope(self):
        pairs=list(changes())
        self.assertEqual(len(pairs),14)
        for old,new in pairs:
            self.assertEqual(old["slug"],new["slug"])
            self.assertEqual(new,clean_record(new))
            self.assertNotIn(new["kind"],["reviews","rankings","buyers","manufacturers"])
            self.assertGreater(len(new["body"]),360)

    @patch("scripts.editorial_release.transition")
    @patch("scripts.editorial_release.edit_draft")
    def test_changed_or_linked_records_stay_private(self,edit,publish):
        before,after=next(changes())
        c=Mock()
        with patch("scripts.editorial_release.changes",return_value=[(before,after)]):
            for state in [dict(status="withdrawn"),dict(status="draft",title="Changed"),dict(status="draft",public_data={"private":1})]:
                c.execute.return_value.fetchone.return_value=dict(before,id=1,**state)
                self.assertEqual(release(c,True)["held"],[before["slug"]])
            row=dict(before,id=1,status="draft")
            c.execute.return_value.fetchone.side_effect=[row,{'present':True},row,{'present':False},row,{'present':False},dict(after,id=1,status='published')]
            self.assertEqual(release(c,True)["held"],[before["slug"]])
            self.assertEqual(release(c)["eligible"],1)
            edit.assert_not_called()
            publish.assert_not_called()
            self.assertEqual(release(c,True)["published_now"],1)
            self.assertEqual(release(c,True)["unchanged"],1)
            edit.assert_called_once_with(after,ACTOR,connection=c)
            publish.assert_called_once_with(before["slug"],ACTOR,"publish",connection=c)
