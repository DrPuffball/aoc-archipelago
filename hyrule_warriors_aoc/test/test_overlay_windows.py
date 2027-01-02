"""The on-screen notices belong on the game window only, never on the PC port's other windows (user, 2027-01-01).
Real Windows windows are made off the screen and never take the focus; only "which window is in front" is pretended."""

import ctypes
import os
import sys
import time
import unittest
from unittest import mock

from ..client import overlay

GAME = "Hyrule Warriors: Age of Calamity  |  60 FPS"


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class OverlayWindowTests(unittest.TestCase):
    def setUp(self):
        from ctypes import wintypes as w
        self.user32 = u = ctypes.WinDLL("user32")
        u.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.DefWindowProcW.restype = ctypes.c_ssize_t
        u.CreateWindowExW.restype = w.HWND
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + \
                                     [w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
        proc = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

        class WNDCLASS(ctypes.Structure):
            _fields_ = [("style", w.UINT), ("proc", proc), ("a", ctypes.c_int), ("b", ctypes.c_int),
                        ("instance", w.HINSTANCE), ("icon", w.HICON), ("cursor", w.HANDLE), ("brush", w.HBRUSH),
                        ("menu", w.LPCWSTR), ("name", w.LPCWSTR)]

        self.proc = proc(lambda *a: u.DefWindowProcW(*a))
        self.classes, self.windows = ("SDL_app", "AoCHostRoom"), []
        for name in self.classes:
            cls = WNDCLASS(proc=self.proc, name=name)
            self.assertTrue(u.RegisterClassW(ctypes.byref(cls)))
        self.native = {os.getpid()}

    def tearDown(self):
        for hwnd in reversed(self.windows):
            self.user32.DestroyWindow(ctypes.c_void_p(hwnd))
        for name in self.classes:
            self.user32.UnregisterClassW(name, None)

    def window(self, cls, title, x=-9000, owner=None, size=(800, 500)):
        # popup + visible, tool window + no activation
        hwnd = self.user32.CreateWindowExW(0x08000080, cls, title, 0x90000000, x, -9000, *size, owner, None, None, None)
        self.assertTrue(hwnd)
        self.windows.append(hwnd)
        return hwnd

    def rect(self, front):
        pids = [time.monotonic(), {os.getpid()}, self.native]
        fake = mock.Mock(wraps=ctypes.windll.user32)
        fake.GetForegroundWindow = lambda: front
        with mock.patch.object(overlay, "_pids", pids), mock.patch.object(ctypes.windll, "user32", fake):
            return overlay._ryujinx_rect()

    def test_game_window(self):
        game = self.window("SDL_app", GAME)
        self.assertEqual(self.rect(game), (-9000, -9000, -8200, -8500))

    def test_port_windows_in_front(self):
        game = self.window("SDL_app", GAME)
        for front in (self.window("AoCHostRoom", "Your online room", owner=game),
                      self.window("AoCHostRoom", "Keyboard and mouse keys"),
                      self.window("AoCHostRoom", "Hyrule Warriors: Age of Calamity"),  # the connect window
                      self.window("SDL_app", "Age of Calamity - Room, player 2"),      # a guest's view
                      self.window("SDL_app", GAME, owner=game)):
            self.assertIsNone(self.rect(front))

    def test_port_window_over_the_game(self):
        game = self.window("SDL_app", GAME)
        room = self.window("AoCHostRoom", "Your online room", x=-8900, owner=game)
        self.assertIsNone(self.rect(game))
        self.user32.ShowWindow(ctypes.c_void_p(room), 0)
        self.assertIsNotNone(self.rect(game))

    def test_port_window_beside_the_game(self):
        game = self.window("SDL_app", GAME)
        self.window("AoCHostRoom", "Your online room", x=-7000, owner=game)
        self.assertIsNotNone(self.rect(game))

    def test_emulators_as_before(self):
        self.native = set()
        game = self.window("AoCHostRoom", "Eden | Hyrule Warriors")
        self.window("AoCHostRoom", "Configure", owner=game)
        self.assertIsNotNone(self.rect(game))
