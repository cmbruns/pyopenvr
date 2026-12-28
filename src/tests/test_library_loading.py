#!/bin/env python
"""Checks that the right OpenVR library is chosen for each platform.

These do not need a running SteamVR, and can test every platform
from any platform.
"""

import ctypes
import importlib.util
import os
import struct
import unittest
from unittest import mock

import openvr

PACKAGE_DIR = os.path.dirname(os.path.abspath(openvr.__file__))


def load_error(system, machine, pointer_size, error):
    """
    Run openvr/__init__.py as if on another platform, with a LoadLibrary that
    always raises error. Returns the library name requested, and the exception.
    """
    real_sizeof = ctypes.sizeof

    def sizeof(type_):
        return pointer_size if type_ is ctypes.c_void_p else real_sizeof(type_)

    spec = importlib.util.spec_from_file_location(
        'openvr', openvr.__file__, submodule_search_locations=[PACKAGE_DIR])
    module = importlib.util.module_from_spec(spec)
    with mock.patch('platform.system', return_value=system), \
            mock.patch('platform.machine', return_value=machine), \
            mock.patch('ctypes.sizeof', sizeof), \
            mock.patch.object(ctypes.cdll, 'LoadLibrary', side_effect=error) as load:
        try:
            spec.loader.exec_module(module)
        except Exception as exc:
            return os.path.basename(load.call_args[0][0]), exc
    raise AssertionError('LoadLibrary was not called')


class TestLibraryChoice(unittest.TestCase):

    def check(self, system, machine, pointer_size, expected):
        with self.subTest(system=system, machine=machine, pointer_size=pointer_size):
            name, _ = load_error(system, machine, pointer_size, OSError())
            self.assertEqual(name, expected)
            file_name = name + '.dll' if system == 'Windows' else name
            self.assertTrue(os.path.isfile(os.path.join(PACKAGE_DIR, file_name)))

    def test_linux_arm64(self):
        # 64-bit python reports armv8l when started through linux32
        for machine in ('aarch64', 'arm64', 'armv8l'):
            self.check('Linux', machine, 8, 'libopenvr_api_arm64.so')

    def test_linux_x86(self):
        self.check('Linux', 'x86_64', 8, 'libopenvr_api_64.so')
        self.check('Linux', 'i686', 8, 'libopenvr_api_64.so')
        self.check('Linux', 'x86_64', 4, 'libopenvr_api_32.so')
        self.check('Linux', 'i686', 4, 'libopenvr_api_32.so')

    def test_linux_other(self):
        # Not bundled, but users can put their own build under these names
        self.check('Linux', 'riscv64', 8, 'libopenvr_api_64.so')
        self.check('Linux', 'armv7l', 4, 'libopenvr_api_32.so')
        self.check('Linux', 'aarch64', 4, 'libopenvr_api_32.so')

    def test_windows(self):
        self.check('Windows', 'AMD64', 8, 'libopenvr_api_64')
        self.check('Windows', 'AMD64', 4, 'libopenvr_api_32')
        # x64 python can run under emulation here
        self.check('Windows', 'ARM64', 8, 'libopenvr_api_64')

    def test_macos(self):
        for machine in ('x86_64', 'arm64'):
            self.check('Darwin', machine, 8, 'libopenvr_api_32.dylib')


class TestLoadFailure(unittest.TestCase):

    def test_linux_error_names_library_and_processor(self):
        original = OSError('wrong ELF class')
        _, exc = load_error('Linux', 'riscv64', 8, original)
        self.assertIs(type(exc), OSError)
        for text in ('libopenvr_api_64.so', 'riscv64', '64-bit', 'wrong ELF class'):
            self.assertIn(text, str(exc))
        self.assertIs(exc.__cause__, original)

    def test_other_errors_are_unchanged(self):
        for system in ('Windows', 'Darwin'):
            original = FileNotFoundError('missing')
            _, exc = load_error(system, 'x86_64', 8, original)
            self.assertIs(exc, original)


class TestLinuxLibraries(unittest.TestCase):

    def test_built_for_expected_processor(self):
        # (ELF class: 1 = 32-bit, 2 = 64-bit; ELF machine number)
        expected = {
            'libopenvr_api_32.so': (1, 3),  # EM_386
            'libopenvr_api_64.so': (2, 62),  # EM_X86_64
            'libopenvr_api_arm64.so': (2, 183),  # EM_AARCH64
        }
        for name, class_and_machine in expected.items():
            with self.subTest(name=name):
                with open(os.path.join(PACKAGE_DIR, name), 'rb') as f:
                    header = f.read(20)
                self.assertEqual(header[:4], b'\x7fELF')
                machine, = struct.unpack_from('<H', header, 18)
                self.assertEqual((header[4], machine), class_and_machine)


if __name__ == '__main__':
    unittest.main()
