#!/bin/env python
"""API surface checks for the OpenVR 2.18.4 bindings.

These do not need a running SteamVR; they only check that the
generated bindings expose the expected constants, structs, and
entry points.
"""

import ctypes
import platform
import unittest

import openvr


class TestApiSurface(unittest.TestCase):

    def test_version(self):
        self.assertEqual(openvr.__version__, '2.18.0401')
        self.assertEqual(
            (openvr.k_nSteamVRVersionMajor,
             openvr.k_nSteamVRVersionMinor,
             openvr.k_nSteamVRVersionBuild),
            (2, 18, 4))

    def test_interface_versions(self):
        self.assertEqual(openvr.IVRSystem_Version, 'IVRSystem_026')
        self.assertEqual(openvr.IVRInput_Version, 'IVRInput_012')
        self.assertEqual(openvr.IVROverlay_Version, 'IVROverlay_029')
        self.assertEqual(openvr.IVRApplications_Version, 'IVRApplications_008')
        self.assertEqual(openvr.IVRChaperoneSetup_Version, 'IVRChaperoneSetup_007')
        self.assertEqual(
            openvr.IVRIPCResourceManagerClient_Version,
            'IVRIPCResourceManagerClient_004')
        self.assertEqual(
            openvr.IVRRuntimeInformation_Version, 'IVRRuntimeInformation_001')

    def test_c_functions_present(self):
        # The extern "C" VR_* entry points must survive generation
        # on every platform, not just Windows.
        for name in ('isHmdPresent', 'isRuntimeInstalled', 'getRuntimePath',
                     'getGenericInterface', 'isInterfaceVersionValid',
                     'getInitToken', 'initInternal2', 'shutdownInternal'):
            self.assertTrue(hasattr(openvr, name), name)

    def test_scoped_enum_constants_are_prefixed(self):
        self.assertEqual(openvr.DistortionChannel_Red, 0)
        self.assertEqual(openvr.DistortionChannel_InverseBlue, 5)
        self.assertEqual(openvr.DistortionChannel_Count, 6)
        self.assertFalse(hasattr(openvr, 'Red'))
        self.assertFalse(hasattr(openvr, 'Count'))

    def test_renamed_event_aliases(self):
        self.assertEqual(openvr.VREvent_FocusEnter, openvr.VREvent_MouseEnter)
        self.assertEqual(openvr.VREvent_FocusLeave, openvr.VREvent_MouseLeave)
        self.assertEqual(
            openvr.VREvent_InputFocusChanged, openvr.VREvent_VRInputFocusChanged)
        self.assertEqual(
            openvr.VREvent_MutualSteamCapabilitiesChanged,
            openvr.VREvent_CapabilitiesChanged)
        # Removed upstream, kept as literal values
        self.assertEqual(openvr.VREvent_OverlayGamepadFocusGained, 511)
        self.assertEqual(openvr.VREvent_SwitchGamepadFocus, 519)

    def test_struct_sizes(self):
        # Upstream static_asserts sizeof(VREvent_Data_t) == 48
        self.assertEqual(ctypes.sizeof(openvr.VREvent_Data_t), 48)
        # Upstream packs VREvent_t at 4 bytes on Linux/Apple ("mis-packed
        # on Linux, preserved for compatibility") and 8 elsewhere, so
        # data sits at offset 12 or 16 respectively. This guards the
        # generator's PackHackStructure special case: losing it shifts
        # data by 4 bytes on Linux/Darwin and breaks pollNextEvent.
        expected_offset = 12 if platform.system() in ('Linux', 'Darwin') else 16
        self.assertEqual(openvr.VREvent_t.data.offset, expected_offset)
        self.assertEqual(ctypes.sizeof(openvr.VREvent_t), expected_offset + 48)
        self.assertEqual(ctypes.sizeof(openvr.DistortionCoordinate_t), 8)
        # Eye openness fields were appended in 2.18
        eye = openvr.VREyeTrackingData_t()
        eye.flEyeOpenness[0] = 0.5
        self.assertAlmostEqual(eye.flEyeOpenness[0], 0.5)

    def test_new_entry_points(self):
        self.assertTrue(hasattr(openvr, 'VRRuntimeInformation'))
        self.assertTrue(hasattr(openvr.IVRSystem, 'computeDistortionSet'))
        self.assertTrue(hasattr(openvr.IVRSystem, 'setSDKVersion'))
        self.assertTrue(hasattr(openvr.IVROverlay, 'waitLatchSync'))
        self.assertTrue(hasattr(openvr.IVROverlay, 'getOverlayLatchedTexture'))
        self.assertTrue(hasattr(openvr.IVRInput, 'getEyeTrackingDataRelativeToNow'))
        self.assertTrue(hasattr(openvr.IVRApplications, 'registerSubprocess'))
        self.assertTrue(
            hasattr(openvr.IVRRuntimeInformation,
                    'getRequestedVulkanInstanceExtensions'))


    def test_compute_distortion_set_wrapper(self):
        # Exercise the hand-written wrapper against a stub fn table
        system = object.__new__(openvr.IVRSystem)

        class FakeFnTable:
            @staticmethod
            def computeDistortionSet(eye, channel, ndc, count, p_in, p_out):
                inputs = ctypes.cast(
                    p_in, ctypes.POINTER(openvr.DistortionCoordinate_t * count)
                ).contents
                outputs = ctypes.cast(
                    p_out, ctypes.POINTER(openvr.DistortionCoordinate_t * count)
                ).contents
                for i in range(count):
                    outputs[i].u = inputs[i].u + 1.0
                    outputs[i].v = inputs[i].v + 2.0
                return True

        system.function_table = FakeFnTable()
        result, output = system.computeDistortionSet(
            openvr.Eye_Left, openvr.DistortionChannel_Red, True,
            [(0.25, 0.5), (0.75, 1.0)])
        self.assertTrue(result)
        self.assertEqual(len(output), 2)
        self.assertAlmostEqual(output[1].u, 1.75)
        self.assertAlmostEqual(output[0].v, 2.5)

    def test_runtime_information_wrapper(self):
        info = object.__new__(openvr.IVRRuntimeInformation)
        extensions = b'VK_KHR_surface VK_KHR_xlib_surface'

        class FakeFnTable:
            @staticmethod
            def getRequestedVulkanInstanceExtensions(type_, buffer_size, value, required):
                ctypes.cast(required, ctypes.POINTER(ctypes.c_uint32)
                            ).contents.value = len(extensions) + 1
                if buffer_size:
                    ctypes.memmove(value, extensions, len(extensions) + 1)
                return True

        info.function_table = FakeFnTable()
        result, value = info.getRequestedVulkanInstanceExtensions(
            openvr.VulkanInstanceRequirementType_Required)
        self.assertTrue(result)
        self.assertEqual(value, extensions.decode('utf-8'))


if __name__ == '__main__':
    unittest.main()
