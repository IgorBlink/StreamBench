from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from streambench import dataset


class DatasetTests(TestCase):
    def test_default_hub_matches_package_metadata(self):
        import tomllib
        project = Path(__file__).resolve().parents[1] / "pyproject.toml"
        links = tomllib.loads(project.read_text())["project"]["urls"]
        self.assertEqual(links["Dataset"], f"https://huggingface.co/datasets/{dataset.DEFAULT_REPO}")

    def test_locked_public_split(self):
        videos, clean, files = dataset.inputs()
        self.assertEqual([len(videos["classic"]), len(videos["street"]), len(clean)], [400, 60, 100])
        self.assertEqual(len({f.name for f in files}), 920)
        self.assertEqual(sum(f.size for f in files), 12_168_085_095)
        self.assertEqual(len(dataset.CATALOG.read_text().splitlines()), 920)
        for f in files:
            self.assertRegex(f.name, r"^(public|irl-public)/\1-[0-9]{4}\.(json|mp4)$")
            self.assertEqual(len(bytes.fromhex(f.digest)), 32)
        _, sessions, small = dataset.inputs(quick=True)
        self.assertEqual((len(sessions), len(small), sum(f.size for f in small)), (10, 4, 8_267_969))
        self.assertEqual(dataset.inputs("clean")[2], [])
        self.assertEqual(dataset.inputs("street")[1], [])

    def test_request_only_missing_and_fail_closed(self):
        self.enterContext(redirect_stdout(StringIO()))
        root = Path(self.enterContext(TemporaryDirectory()))
        args = SimpleNamespace(data_dir=root, track="classic", quick=False, repo="example/test",
                               revision="rev", offline=True, plan=False)
        item = dataset.Asset("public/test.mp4", 4, sha256(b"test").hexdigest())
        folder = root / "public"
        folder.mkdir()
        path = root / item.name
        with patch.object(dataset, "inputs", return_value=({}, [], [item])), patch.object(dataset, "fetch") as fetch:
            with self.assertRaisesRegex(ValueError, "offline"):
                dataset.prepare(args)
            fetch.assert_not_called()
            args.offline = False
            with self.assertRaisesRegex(ValueError, "after download"):
                dataset.prepare(args)
            fetch.assert_called_once_with(root, [item], args.repo, args.revision)
            fetch.reset_mock()
            path.write_bytes(b"test")
            dataset.prepare(args)
            path.write_bytes(b"oops")
            with self.assertRaisesRegex(ValueError, "Checksum"):
                dataset.prepare(args)
            fetch.assert_not_called()
