# pyopenvr
### Unofficial python bindings for Valve's OpenVR virtual reality SDK, located at https://github.com/ValveSoftware/openvr

## OpenVR or OpenXR?

Valve recommends OpenXR for new development, and we maintain similar bindings for OpenXR at https://github.com/cmbruns/pyopenxr . OpenVR SDK releases have resumed, however, and pyopenvr tracks them; the current release wraps OpenVR 2.18.4.

## Installation
- [ ] Install Python 3.9+ https://www.python.org/download/
- [ ] Install SteamVR
- [ ] ``pip install openvr`` OR download the installer at https://github.com/cmbruns/pyopenvr/releases

On Linux, the package includes OpenVR libraries for x86 and 64-bit ARM (aarch64, such as the Steam Frame).

## Use

```python
import sys
import time
import openvr

openvr.init(openvr.VRApplication_Scene)
poses = []  # will be populated with proper type after first call
for i in range(100):
    poses, _ = openvr.VRCompositor().waitGetPoses(poses, None)
    hmd_pose = poses[openvr.k_unTrackedDeviceIndex_Hmd]
    print(hmd_pose.mDeviceToAbsoluteTracking)
    sys.stdout.flush()
    time.sleep(0.2)
openvr.shutdown()
```


For more advanced usage, consult the example at https://github.com/cmbruns/pyopenvr/blob/main/src/samples/glfw/hellovr_glfw.py, which is a complete faithful translation into python from the original C++ sample at https://github.com/ValveSoftware/openvr/tree/master/samples/hellovr_opengl
