#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# removes everything the program does not need from the bundled runtime
set -e; cd "$(dirname "$0")/rt"; S=site; Q=$S/PySide6
rm -rf $S/bin $S/{certifi,charset_normalizer,idna,requests,tqdm,urllib3,portalocker}* $S/cv2/{data,qt,gapi,misc/__pycache__} $S/ncnn/{model_zoo,utils} 
find $S/numpy -type d -name tests -prune -exec rm -rf {} +; rm -rf $S/numpy/{f2py,distutils,random/lib,_core/include,_core/lib}; mkdir -p $S/numpy/f2py; echo > $S/numpy/f2py/__init__.py; rmdir $S/numpy/f2py 2>/dev/null || rm -rf $S/numpy/f2py
# imagecodecs: lossless JPEG only
find $S/imagecodecs -maxdepth 1 -name '*.so' ! -name '_shared*' ! -name '_jpeg.*' ! -name '_imcd*' -delete; rm -rf $S/imagecodecs/{licenses/__pycache__,__pycache__}
# Qt
rm -rf $Q/{qml,translations,resources,metatypes,include,typesystems,glue,scripts,libexec,doc,support/deploy_lib,assistant,designer,linguist,lrelease,lupdate,qmlformat,qmllint,qmlls,balsam,balsamui,svgtoqml,Qt/qml,Qt/libexec,Qt/translations,Qt/metatypes,Qt/resources} 
find $Q -maxdepth 1 -type f \( -name '*.so' -o -name '*.pyi' -o -name 'lib*' \) ! -name 'QtCore.*' ! -name 'QtGui.*' ! -name 'QtWidgets.*' ! -name 'QtSvg.*' ! -name 'QtDBus.*' ! -name 'libpyside6.abi3*' -delete; find $S -name '*.pyi' -delete
keep='Core|Gui|Widgets|Svg|DBus|XcbQpa|WaylandClient|WaylandEglClientHwIntegration|OpenGL|WlShellIntegration'
for f in $Q/Qt/lib/libQt6*.so*; do [[ $(basename $f) =~ ^libQt6($keep)\.so ]] || rm -f $f; done
for d in $Q/Qt/plugins/*; do case $(basename $d) in platforms|imageformats|iconengines|platformthemes|platforminputcontexts|xcbglintegrations|wayland-*|styles) ;; *) rm -rf $d;; esac; done
rm -rf $Q/Qt/plugins/{wayland-graphics-integration-server,wayland-hardware-layer-integration}
rm -f $Q/Qt/plugins/platforms/libq{eglfs,linuxfb,vnc,minimal,minimalegl,vkkhrdisplay}.so $Q/Qt/plugins/imageformats/lib*{pdf,webp,tiff,tga,wbmp,icns}.so $Q/Qt/plugins/platforminputcontexts/*virtualkeyboard*
# python
P=python/lib/python3.12; rm -f python/lib/libpython3*; rm -rf $P/{test,idlelib,tkinter,turtledemo,ensurepip,lib2to3,site-packages/*,config-3.12*} python/{include,share} python/lib/{tcl*,tk*,itcl*,thread*,pkgconfig,*.a} python/lib/libt{cl,k}*; find python/bin -type f ! -name python3.12 -delete; find python/bin -type l -delete; rm -f $P/lib-dynload/_tkinter*
find . -name __pycache__ -prune -exec rm -rf {} +
# licence-clean: no Berkeley DB, system libgomp instead of copies, own OpenCV build (no Intel IPP, no FFmpeg)
rm -f $P/lib-dynload/{_dbm,_crypt}*
rm -rf $S/cv2 $S/opencv_python_headless*; cp "${CV2_SO:?eigenes OpenCV-Modul angeben, siehe opencv-build.sh}" $S/
for f in $(find $S -name '*.so*' -type f); do for n in $(readelf -d $f | grep NEEDED | grep -oE 'libgomp-[^]]*'); do patchelf --replace-needed $n libgomp.so.1 $f; done; done; find $S -name 'libgomp-*' -delete
# unused shared libraries (repeat until stable)
python3 - <<'PY'
import os,re,subprocess,glob
need=set()
files=[os.path.join(r,f) for r,_,fs in os.walk('.') for f in fs if '.so' in f and not os.path.islink(os.path.join(r,f))]
def nd(p): return re.findall(r'NEEDED.*\[(.*?)\]',subprocess.run(['readelf','-d',p],capture_output=True,text=True).stdout)
while True:
    need={n for f in files for n in nd(f)}; dead=[f for f in files if re.search(r'\.libs/',f) and os.path.basename(f) not in need]
    if not dead: break
    for f in dead: os.remove(f); files.remove(f)
PY
find . -type f -name '*.so*' -exec strip --strip-unneeded {} + 2>/dev/null || true
du -sh python site
