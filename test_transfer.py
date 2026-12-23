from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import transfer_bablu as move


class TransferTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.src = Path(folder.name)/"original"
        self.dst = Path(folder.name)/"destination"
        (self.src/".git").mkdir(parents=True)
        (self.src/".git"/"HEAD").write_text("example")

    def test_copy_verifies_hidden_files_and_refuses_overwrite(self):
        manifest = move.inventory(self.src)
        move.copy_verified(self.src,self.dst,manifest)
        self.assertEqual((self.dst/".git"/"HEAD").read_text(),"example")
        with self.assertRaises(FileExistsError):
            move.copy_verified(self.src,self.dst,manifest)

    def test_failed_junction_restores_original(self):
        def deny(dest,source):
            Path(source).mkdir()
            raise PermissionError("Junction denied")
        self.dst.mkdir()
        with patch("_winapi.CreateJunction",side_effect=deny):
            with self.assertRaises(PermissionError):
                move.redirect(self.src,self.dst)
        self.assertEqual((self.src/".git"/"HEAD").read_text(),"example")

    def test_corruption_is_detected(self):
        manifest = move.inventory(self.src)
        with patch("transfer_bablu.digest",side_effect=[b"a",b"b"]):
            with self.assertRaises(RuntimeError):
                move.copy_verified(self.src,self.dst,manifest)
        self.assertEqual((self.src/".git"/"HEAD").read_text(),"example")
