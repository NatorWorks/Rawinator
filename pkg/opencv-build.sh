#!/bin/bash
# OpenCV 5.1.0, only core/imgproc/imgcodecs, without Intel IPP and FFmpeg, for glibc >= 2.34
# needs: pip install ziglang cmake ninja ; PY = python-build-standalone 3.12 ; NPINC = numpy/_core/include
set -e; : "${PY:?}" "${NPINC:?}"; W=$PWD/opencv-work; mkdir -p "$W"; cd "$W"
[ -d opencv-5.1.0 ] || tar xzf "${OPENCV_SRC:-../opencv-5.1.0.tar.gz}"
T="-target x86_64-linux-gnu.2.34"
printf '#!/bin/sh\nexec python3 -m ziglang cc %s "$@"\n' "$T" >zcc
printf '#!/bin/bash\na=(); for x in "$@"; do case "$x" in -Wl,--exclude-libs*) ;; *) a+=("$x");; esac; done\nexec python3 -m ziglang c++ %s "${a[@]}"\n' "$T" >zcxx
printf '#!/bin/sh\nexec python3 -m ziglang ar "$@"\n' >zar; printf '#!/bin/sh\nexec python3 -m ziglang ranlib "$@"\n' >zranlib; chmod +x z*
cmake -G Ninja -S opencv-5.1.0 -B b -DCMAKE_C_COMPILER=$W/zcc -DCMAKE_CXX_COMPILER=$W/zcxx -DCMAKE_AR=$W/zar -DCMAKE_RANLIB=$W/zranlib -DCMAKE_BUILD_TYPE=Release \
 -DBUILD_LIST=core,imgproc,imgcodecs,python3 -DBUILD_SHARED_LIBS=OFF -DOPENCV_FORCE_3RDPARTY_BUILD=ON -DBUILD_ITT=OFF -DWITH_JPEG=ON -DBUILD_JPEG=ON -DWITH_PNG=ON -DBUILD_PNG=ON -DBUILD_ZLIB=ON \
 -DWITH_IPP=OFF -DWITH_FFMPEG=OFF -DWITH_GSTREAMER=OFF -DWITH_V4L=OFF -DWITH_LAPACK=OFF -DWITH_OPENCL=OFF -DWITH_ITT=OFF -DWITH_PROTOBUF=OFF -DWITH_WEBP=OFF -DWITH_TIFF=OFF -DWITH_OPENJPEG=OFF -DWITH_JASPER=OFF -DWITH_AVIF=OFF -DWITH_OPENEXR=OFF -DWITH_IMGCODEC_GIF=OFF -DWITH_FREETYPE=OFF -DWITH_HARFBUZZ=OFF -DWITH_GTK=OFF -DWITH_QT=OFF -DWITH_EIGEN=OFF -DWITH_FLATBUFFERS=OFF -DWITH_VA=OFF -DWITH_KLEIDICV=OFF -DWITH_ADE=OFF -DWITH_1394=OFF \
 -DBUILD_TESTS=OFF -DBUILD_PERF_TESTS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_opencv_apps=OFF -DBUILD_JAVA=OFF -DPYTHON3_LIMITED_API=OFF -DCPU_BASELINE=SSE3 -DENABLE_PRECOMPILED_HEADERS=OFF \
 -DPYTHON3_EXECUTABLE=$PY/bin/python3.12 -DPYTHON3_INCLUDE_DIR=$PY/include/python3.12 -DPYTHON3_LIBRARY=$PY/lib/libpython3.12.so -DPYTHON3_NUMPY_INCLUDE_DIRS=$NPINC
ninja -C b opencv_python3; SO=$(find b -name 'cv2.cpython-*.so' | head -1); strip --strip-unneeded "$SO"; echo "CV2_SO=$W/$SO"
