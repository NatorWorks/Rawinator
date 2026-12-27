#!/bin/bash
# builds .deb (Mint, Ubuntu, Debian) and .rpm (Fedora) from app/ + bundled runtime
set -e; cd "$(dirname "$0")"; V=1.0.1; ID=io.github.natorworks.Rawinator; R=root; rm -rf $R out; mkdir -p $R/usr/{bin,lib/rawinator/app,share/{applications,metainfo,icons/hicolor/scalable/apps,nemo/actions,man/man1,doc/rawinator}} out
cp -a rt/python rt/site $R/usr/lib/rawinator/; cp -a ../app/rawinator $R/usr/lib/rawinator/app/; find $R -name __pycache__ -prune -exec rm -rf {} +
printf '../../../../site\n../../../../app\n' > $R/usr/lib/rawinator/python/lib/python3.12/site-packages/rawinator.pth
$R/usr/lib/rawinator/python/bin/python3.12 -m compileall -q -j2 --invalidation-mode unchecked-hash -s $PWD/$R $R/usr/lib/rawinator >/dev/null 2>&1 || true
cat > $R/usr/bin/rawinator <<'X'
#!/bin/sh
exec /usr/lib/rawinator/python/bin/python3.12 -I -m rawinator "$@"
X
chmod 755 $R/usr/bin/rawinator
cp files/$ID.desktop $R/usr/share/applications/; cp files/$ID.metainfo.xml $R/usr/share/metainfo/; cp files/rawinator.nemo_action $R/usr/share/nemo/actions/; gzip -9nc files/rawinator.1 > $R/usr/share/man/man1/rawinator.1.gz
cp ../app/rawinator/data/rawinator.svg $R/usr/share/icons/hicolor/scalable/apps/$ID.svg
for s in 48 64 128 256 512; do d=$R/usr/share/icons/hicolor/${s}x$s/apps; mkdir -p $d; QT_QPA_PLATFORM=offscreen $R/usr/lib/rawinator/python/bin/python3.12 -I -c "
from PySide6.QtGui import *;from PySide6.QtSvg import *;from PySide6.QtCore import *
q=QGuiApplication([]);i=QImage($s,$s,QImage.Format_ARGB32);i.fill(0);p=QPainter(i);QSvgRenderer('../app/rawinator/data/rawinator.svg').render(p);p.end();i.save('$d/$ID.png')"; done
{ cat ../app/rawinator/data/CREDITS.txt; } > $R/usr/share/doc/rawinator/copyright; cp -r ../licenses ../THIRD-PARTY-LICENSES.md $R/usr/share/doc/rawinator/
find $R -type d -exec chmod 755 {} +; find $R -type f ! -perm -u+x -exec chmod 644 {} +
# --- deb
mkdir -p $R/DEBIAN; cat > $R/DEBIAN/control <<X
Package: rawinator
Version: $V
Section: graphics
Priority: optional
Architecture: amd64
Installed-Size: $(du -sk $R/usr | cut -f1)
Maintainer: Sascha Pape <noreply@github.com>
Homepage: https://github.com/NatorWorks/Rawinator
Depends: libc6 (>= 2.35), libgomp1, libstdc++6, libgl1, libegl1, libfontconfig1, libfreetype6, libdbus-1-3, libx11-6, libx11-xcb1, libxcb1, libxcb-xkb1, libxcb-shape0, libxcb-randr0, libxcb-xfixes0, libxcb-render0, libxcb-sync1, libxcb-shm0, libxkbcommon0, libxkbcommon-x11-0, libglib2.0-0t64 | libglib2.0-0, zlib1g, libzstd1, libwayland-client0, libwayland-cursor0, libwayland-egl1, libxcb-glx0
Recommends: libvulkan1, mesa-vulkan-drivers
Description: AI denoising and lens corrections for RAW photos
 Rawinator removes noise from RAW photos with a neural network that denoises
 and demosaics in one step on any Vulkan graphics card (Intel, AMD, NVIDIA).
 It writes linear DNG, 16-bit TIFF and JPEG files with full metadata.
X
for s in postinst postrm; do { echo "#!/bin/sh"; cat schreibtisch.sh; } > $R/DEBIAN/$s; chmod 755 $R/DEBIAN/$s; done  # Symbol auf dem Schreibtisch
dpkg-deb --root-owner-group -Zxz -z6 --build $R out/rawinator_${V}_amd64.deb >/dev/null; rm -rf $R/DEBIAN
# --- rpm
mkdir -p rpm; cat > rpm/r.spec <<X
Name: rawinator
Version: $V
Release: 1
Summary: AI denoising and lens corrections for RAW photos
URL: https://github.com/NatorWorks/Rawinator
Summary(de): KI-Entrauschung und Objektivkorrekturen für RAW-Fotos
License: GPL-3.0-only AND CC-BY-SA-3.0 AND LGPL-3.0-only AND LGPL-2.1-only AND GPL-2.0-or-later AND Apache-2.0 AND BSD-3-Clause AND MIT
Group: Applications/Multimedia
AutoReqProv: no
Requires: glibc >= 2.35, libgomp, libstdc++, libglvnd-glx, libglvnd-egl, fontconfig, freetype, dbus-libs, libX11, libX11-xcb, libxcb, libxkbcommon, libxkbcommon-x11, glib2, libzstd, libz.so.1()(64bit), libwayland-client, libwayland-cursor, libwayland-egl
Recommends: vulkan-loader, mesa-vulkan-drivers
%global __os_install_post %{nil}
%global _build_id_links none
%global debug_package %{nil}
%define _binary_payload w6.xzdio
%description
Rawinator removes noise from RAW photos with a neural network that denoises and demosaics in one step on any Vulkan graphics card (Intel, AMD, NVIDIA). It writes linear DNG, 16-bit TIFF and JPEG files with full metadata.
%install
mkdir -p %{buildroot}; cp -a $PWD/$R/usr %{buildroot}/
%files
%defattr(-,root,root,-)
/usr/bin/rawinator
/usr/lib/rawinator
/usr/share/applications/$ID.desktop
/usr/share/metainfo/$ID.metainfo.xml
/usr/share/icons/hicolor/*/apps/$ID.*
/usr/share/nemo/actions/rawinator.nemo_action
/usr/share/man/man1/rawinator.1.gz
/usr/share/doc/rawinator
X
{ echo %post; cat schreibtisch.sh; echo %postun; cat schreibtisch.sh; } >> rpm/r.spec
rpmbuild -bb --target x86_64 --define "_topdir $PWD/rpm" --define "_rpmfilename rawinator-$V-1.x86_64.rpm" rpm/r.spec >rpm/log 2>&1 || { tail -20 rpm/log; exit 1; }
mv rpm/RPMS/*.rpm out/; ls -la out
