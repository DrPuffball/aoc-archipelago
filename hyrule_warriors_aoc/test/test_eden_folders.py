"""Eden's folder settings and switched-off add-ons (Discord report 2026-12-06: enemy rando never worked)."""
import os
import tempfile
import unittest
from unittest import mock

from ..client import rune_mod, savewatch

CONFIG = r"""[DisabledAddOns]
size=2
1\title_id\default=false
1\title_id=72104873324847104
1\disabled\size=1
1\disabled\1\d\default=false
1\disabled\1\d=AoC Archipelago
2\title_id\default=false
2\title_id=1234
2\disabled\1\d=Other

[Data%20Storage]
nand_directory\default=false
nand_directory={nand}
load_directory\default=false
load_directory={load}
"""


class EdenFolderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "user")
        self.load = os.path.join(self.tmp.name, "mods elsewhere").replace("\\", "/")
        self.nand = os.path.join(self.tmp.name, "nand elsewhere").replace("\\", "/")
        os.makedirs(os.path.join(self.root, "config"))
        os.makedirs(self.nand)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, text: str) -> None:
        with open(os.path.join(self.root, "config", "qt-config.ini"), "w", encoding="utf-8") as f:
            f.write(text)

    def test_custom_directories_are_followed(self) -> None:
        self.write(CONFIG.format(nand=self.nand, load=self.load))
        self.assertEqual(savewatch.eden_directory(self.root, "load"), os.path.normpath(self.load))
        self.assertEqual(savewatch.eden_directory(self.root, "nand"), os.path.normpath(self.nand))
        with mock.patch.object(rune_mod, "eden_data_roots", return_value=[self.root]), \
                mock.patch.object(rune_mod, "ryujinx_data_roots", return_value=[]):
            self.assertEqual(rune_mod.mod_folders(), [os.path.join(os.path.normpath(self.load), savewatch.AOC_TITLE,
                                                                   rune_mod.MOD_NAME, "exefs")])
            self.assertEqual(rune_mod.eden_disabled(), [self.root])
            self.assertIn("switched off in Eden", rune_mod.not_loaded_help())

    def test_default_directories(self) -> None:
        self.write("\n".join([r"[Data%20Storage]", r"load_directory\default=true", "load_directory=C:/somewhere", ""]))
        self.assertEqual(savewatch.eden_directory(self.root, "load"), os.path.join(self.root, "load"))
        with mock.patch.object(rune_mod, "eden_data_roots", return_value=[self.root]):
            self.assertEqual(rune_mod.eden_disabled(), [])

    def test_no_config(self) -> None:
        self.assertEqual(savewatch.eden_directory(self.root, "nand"), os.path.join(self.root, "nand"))


class ExportModTests(unittest.TestCase):
    """The Options tab's "Export game mod" (user, 2026-12-07: a backup for installing the mod by hand)."""

    def test_export_writes_the_patch_and_how_to(self) -> None:
        with tempfile.TemporaryDirectory() as dest:
            path = rune_mod.export(dest)
            self.assertEqual(path, os.path.join(dest, rune_mod.MOD_NAME, "exefs", rune_mod.BUILD_ID + ".ips"))
            with open(path, "rb") as f:
                self.assertEqual(f.read(), rune_mod.emulator_patch_bytes())
            with open(os.path.join(dest, "HOW TO INSTALL.txt"), encoding="utf-8") as f:
                text = f.read()
            self.assertIn(rune_mod.BUILD_ID + ".ips", text)
            self.assertIn("Open Mod Data Location", text)

    def test_button_and_command(self) -> None:
        from ..client.ap_client import AoCCommandProcessor
        from ..client.options_tab import ACTION_HELP
        self.assertTrue(hasattr(AoCCommandProcessor, "_cmd_export_mod"))
        self.assertIn("/export_mod", ACTION_HELP)
