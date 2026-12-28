import os
import shutil
import sys

# Copy libraries from openvr project. Pass the path to an openvr
# checkout as the first argument, or set OPENVR_PATH.
openvr_path = (
    sys.argv[1] if len(sys.argv) > 1
    else os.environ.get('OPENVR_PATH', 'C:/Users/cmbruns/Documents/git/openvr')
)

this_path = os.path.dirname(os.path.abspath(__file__))
pyopenvr_path = os.path.dirname(this_path)

conversions = {
    'bin/win32/openvr_api.dll': 'openvr/libopenvr_api_32.dll',
    'bin/win64/openvr_api.dll': 'openvr/libopenvr_api_64.dll',
    'bin/osx32/libopenvr_api.dylib': 'openvr/libopenvr_api_32.dylib',
    'bin/linux32/libopenvr_api.so': 'openvr/libopenvr_api_32.so',
    'bin/linux64/libopenvr_api.so': 'openvr/libopenvr_api_64.so',
    'bin/linuxarm64/libopenvr_api.so': 'openvr/libopenvr_api_arm64.so',
    'headers/openvr.h': 'translate/openvr.h',
    'headers/openvr_capi.h': 'translate/openvr_capi.h',
}

for olib, polib in conversions.items():
    src = f'{openvr_path}/{olib}'
    dst = os.path.join(pyopenvr_path, polib)
    print(src, dst)
    if not os.path.isfile(src):
        raise Exception(f'File does not exist {src}')
    if dst.endswith('.h'):
        # The copied headers are committed with CRLF endings; normalize
        # so the copy does not depend on the checkout's line endings.
        with open(src, 'rb') as f:
            contents = f.read().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        with open(dst, 'wb') as f:
            f.write(contents)
    else:
        shutil.copyfile(src, dst)
