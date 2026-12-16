from hashlib import sha1, sha256
from importlib.util import find_spec
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import Mock

from tools.hub_upload import check_remote, upload


class HubTests(TestCase):
    def test_public_or_unexpected_destination_is_rejected(self):
        api = Mock()
        info = api.repo_info.return_value
        info.private = False
        with self.assertRaisesRegex(ValueError, "private"):
            check_remote(api, "unit/test", {})
        info.private = True
        info.siblings = [SimpleNamespace(rfilename="unexpected.txt")]
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            check_remote(api, "unit/test", {})

    def test_resume_checks_both_git_and_large_files(self):
        api = Mock()
        api.repo_info.return_value = SimpleNamespace(private=True, sha="fixture", siblings=[
            SimpleNamespace(rfilename=".gitattributes"),
            SimpleNamespace(rfilename="a", lfs=None, blob_id=sha1(b"blob 3\0abc").hexdigest()),
            SimpleNamespace(rfilename="b", lfs=SimpleNamespace(sha256=sha256(b"abc").hexdigest())),
        ])
        files = {"a": b"abc", "b": b"abc", "c": b"new"}
        self.assertEqual(check_remote(api, "unit/test", files), ("fixture", {"c": b"new"}))
        files["b"] = b"bad"
        with self.assertRaisesRegex(ValueError, "differs"):
            check_remote(api, "unit/test", files)

    @skipUnless(find_spec("huggingface_hub"), "install the Hub extra")
    def test_no_commit_after_visibility_change(self):
        api = Mock()
        api.repo_info.side_effect = [SimpleNamespace(private=True, sha="old", siblings=[]),
                                     SimpleNamespace(private=False)]
        with self.assertRaisesRegex(ValueError, "visibility changed"):
            upload(api, "unit/test", {"a": b"abc"})
        api.create_repo.assert_called_once_with(repo_id="unit/test", repo_type="dataset",
                                                private=True, exist_ok=True)
        api.create_commit.assert_not_called()
