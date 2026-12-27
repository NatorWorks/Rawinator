# Lizenzen fremder Bestandteile / Third-party licenses

Rawinator: © 2026 Sascha Pape, **GPL-3.0-only** ([LICENSE](LICENSE)).

**Deutsch:** Diese Liste nennt alle fremden Bestandteile, die in den Paketen (`.deb`, `.rpm`) stecken. Die vollständigen Lizenztexte liegen im Ordner [`licenses`](licenses) und in den Paketen unter `/usr/share/doc/rawinator`. Die Quelltexte der Bibliotheken liegen bei jeder Veröffentlichung als `rawinator-third-party-sources`.
**English:** This list names all third-party components shipped in the packages (`.deb`, `.rpm`). Full license texts are in [`licenses`](licenses) and inside the packages in `/usr/share/doc/rawinator`. The library sources are attached to every release as `rawinator-third-party-sources`.

## 1. Neuronales Netz / Neural network

| Bestandteil / Component | Urheber / Copyright | Lizenz / License | Text |
|---|---|---|---|
| [Okeinla 1.0](https://github.com/AyedaOk/okeinla), Ausgangsgewichte / initial weights | Ayeda Okambawa | GPL-3.0-only | [GPL-3.0](licenses/GPL-3.0.txt) |
| [NAFNet](https://github.com/megvii-research/NAFNet), Architektur / architecture | 2022 megvii-model | MIT | [NAFNet](licenses/NAFNet.txt) |

**Änderungen (Dezember 2026) / Changes (December 2026):** zusätzliche `gate`/`lin`-Schicht, weitertrainiert, zweites Netz für Fuji X-Trans, Umwandlung ins ncnn-Format. / Added `gate`/`lin` layer, further training, second network for Fuji X-Trans, conversion to ncnn format. Die Gewichte stehen unter / The weights are licensed under **GPL-3.0-only**.

## 2. Daten / Data

| Bestandteil / Component | Urheber / Copyright | Lizenz / License | Text |
|---|---|---|---|
| [Lensfun](https://github.com/lensfun/lensfun)-Objektivdaten / lens database | Lensfun-Mitwirkende / contributors | CC BY-SA 3.0 | [CC BY-SA 3.0](licenses/CC-BY-SA-3.0.txt) |

Geändert / Changed: Dateiformat von Version 2 in Version 1 umgewandelt / file format converted from version 2 to version 1. Die Dateien bleiben / The files remain CC BY-SA 3.0.

## 3. Bibliotheken / Libraries

| Bestandteil / Component | Version | Lizenz / License | Text |
|---|---|---|---|
| Qt (qtbase, qtsvg, qtwayland) | 6.12.1 | LGPL-3.0-only | [LGPL-3.0](licenses/LGPL-3.0.txt), [Qt](licenses/Qt) |
| PySide6, Shiboken6 | 6.12.1 | LGPL-3.0-only | [LGPL-3.0](licenses/LGPL-3.0.txt), [Qt](licenses/Qt) |
| ICU | 73.2 | Unicode/ICU | [ICU](licenses/ICU.txt) |
| LibRaw | 0.22.2 | LGPL-2.1-only (Wahl aus / chosen from LGPL-2.1, CDDL-1.0) | [LGPL-2.1](licenses/LibRaw-LGPL-2.1.txt), [Copyright](licenses/LibRaw-COPYRIGHT.txt) |
| rawpy | 0.28.0 | MIT | [rawpy](licenses/rawpy.txt) |
| JasPer | 4.2.5 | JasPer-2.0 | [JasPer](licenses/JasPer.txt) |
| Little CMS | 2.10 | MIT | [LittleCMS](licenses/LittleCMS.txt) |
| Exiv2 | 0.28.9 | GPL-2.0-or-later | [GPL-2.0](licenses/GPL-2.0.txt), [XMP SDK](licenses/Exiv2-XMPSDK.txt) |
| pyexiv2 | 2.16.1 | GPL-3.0 | [GPL-3.0](licenses/GPL-3.0.txt) |
| Brotli, inih (in Exiv2) | | MIT, BSD-3-Clause | [Brotli](licenses/Brotli.txt), [inih](licenses/inih.txt) |
| Lensfun (Programmbibliothek / library) | 0.3.4 | LGPL-3.0 | [LGPL-3.0](licenses/LGPL-3.0.txt) |
| lensfunpy | 1.18.0 | MIT | [lensfunpy](licenses/lensfunpy.txt) |
| ncnn | 20261020 | BSD-3-Clause | [ncnn](licenses/ncnn.txt) |
| glslang (in ncnn) | 16.5.0 | BSD-3-Clause u. a. / and others | [glslang](licenses/glslang.txt) |
| pybind11 | | BSD-3-Clause | [pybind11](licenses/pybind11.txt) |
| OpenCV (core, imgproc, imgcodecs) | 5.1.0 | Apache-2.0 | [OpenCV](licenses/OpenCV.txt) |
| imagecodecs | 2026.11.11 | BSD-3-Clause | [imagecodecs](licenses/imagecodecs.txt) |
| libjpeg-turbo | 3.1.2, 3.1.3, 3.2.1 | IJG, BSD-3-Clause | [libjpeg-turbo](licenses/libjpeg-turbo.txt) |
| libpng | 1.6.x | libpng-2.0 | [libpng](licenses/libpng.txt) |
| NumPy, OpenBLAS, LAPACK | 2.5.5 | BSD-3-Clause u. a. / and others; GCC-Laufzeit / runtime: GPL-3.0 with GCC exception | [NumPy](licenses/NumPy.txt) |
| xcb-util, -cursor, -image, -keysyms, -renderutil, -wm | Ubuntu 22.04 | MIT/X11 | [licenses/libxcb-*.txt](licenses) |

OpenCV ist selbst gebaut, ohne Intel IPP, FFmpeg und weitere Zusatzteile (`pkg/opencv-build.sh`). / OpenCV is a custom build without Intel IPP, FFmpeg and other extras (`pkg/opencv-build.sh`).

## 4. Python 3.12.13

Gebaut von / Built by [python-build-standalone](https://github.com/astral-sh/python-build-standalone) ([Text](licenses/python-build-standalone.txt)).

| Bestandteil / Component | Lizenz / License | Text |
|---|---|---|
| CPython | PSF-2.0 | [cpython](licenses/Python-cpython.txt) |
| OpenSSL 3.5.7 | Apache-2.0 | [openssl](licenses/Python-openssl-3.txt) |
| SQLite 3.53.1 | Public Domain | [sqlite](licenses/Python-sqlite.txt) |
| Expat 2.8.1 | MIT | [expat](licenses/Python-expat.txt) |
| bzip2 1.0.8 | bzip2-1.0.6 | [bzip2](licenses/Python-bzip2.txt) |
| XZ/liblzma | 0BSD / Public Domain | [liblzma](licenses/Python-liblzma.txt) |
| zlib, Zstandard | Zlib, BSD-3-Clause | [zlib](licenses/Python-zlib.txt), [zstd](licenses/Python-zstd.txt) |
| libffi | MIT | [libffi](licenses/Python-libffi.txt) |
| ncurses 6.5, libedit | X11, BSD-3-Clause | [ncurses](licenses/Python-ncurses.txt), [libedit](licenses/Python-libedit.txt) |
| mpdecimal, libuuid | BSD-2-Clause, BSD-3-Clause | [mpdecimal](licenses/Python-mpdecimal.txt), [libuuid](licenses/Python-libuuid.txt) |

## 5. In Qt enthalten / Bundled inside Qt

| Bestandteil / Component | Version | Lizenz / License |
|---|---|---|
| Vulkan Memory Allocator | 3.3.0 | MIT |
| BLAKE2 (reference implementation) | ed1974ea8343 | CC0-1.0 OR Apache-2.0 |
| Efficient Binary-Decimal and Decimal-Binary Conversion Routines for IEEE Doubles | 3.4.0 | BSD-3-Clause |
| Easing Equations by Robert Penner |  | BSD-3-Clause |
| Emoji Segmenter | 0.4.0 | Apache-2.0 |
| forkfd |  | MIT |
| Freetype 2 | 2.15.0 | FTL OR GPL-2.0-only |
| Freetype 2 - zlib |  | Zlib |
| Freetype 2 - Bitmap Distribution Format (BDF) support |  | MIT |
| Freetype 2 - Portable Compiled Format (PCF) support |  | MIT AND MIT-open-group |
| HarfBuzz-NG | 15.1.0 | MIT |
| sRGB color profile icc file |  | LicenseRef-ICC-License |
| LibJPEG-turbo | 3.2.1 | IJG AND BSD-3-Clause |
| LibPNG | 1.6.59 | Libpng AND libpng-2.0 |
| The Public Suffix List | 2026-05-14_08-35-31_UTC | MPL-2.0 |
| libpsl - C library to handle the Public Suffix List | 664f3dc85259 | BSD-3-Clause |
| MD4 |  | CC0-1.0 |
| MD4C | 0.6.0 | MIT |
| MD5 |  | CC0-1.0 |
| PCRE2 | 10.49 | LicenseRef-BSD-3-Clause-with-PCRE2-Binary-Like-Packages-Exception |
| PCRE2 - Stack-less Just-In-Time Compiler | 10.49 | BSD-2-Clause |
| Pixman | 0.17.12 | MIT |
| Secure Hash Algorithms SHA-384 and SHA-512 |  | BSD-3-Clause |
| Secure Hash Algorithm SHA-1 |  | LicenseRef-SHA1-Public-Domain |
| Secure Hash Algorithm SHA-3 - brg_endian | 1.0.0 | BSD-2-Clause |
| Secure Hash Algorithm SHA-3 - Keccak | 3.2 | CC0-1.0 |
| SipHash Algorithm |  | CC0-1.0 |
| SQLite | 3.54.1 | blessing |
| TinyCBOR | 7.1 | MIT |
| Wayland KDE DBus Menu Protocol | 1 | LGPL-2.1-or-later |
| Wayland Color Management Protocol | 1 | MIT |
| Wayland Fractional Scale Protocol | 1 | MIT |
| Wayland Fullscreen Shell Protocol | unstable v1 | MIT |
| Wayland Linux Dmabuf V1 Protocol | v1, version 5 | MIT |
| Wayland Linux Dmabuf Unstable V1 Protocol | unstable v1, version 3 | MIT |
| Wayland Pointer Gestures Protocol | unstable v1, version 2 | MIT |
| Wayland Pointer Warp Protocol | version 1 | MIT |
| Presentation Time Protocol | 1 | MIT |
| Wayland Scaler Protocol | 2 | MIT |
| Wayland Session Management Protocol | experimental V1 | MIT |
| Wayland Tablet Protocol | unstable v2, version 1 | MIT |
| Wayland Text Input Protocol v1 | unstable v1 | MIT |
| Wayland Text Input Protocol v2 | unstable v2 | HPND |
| Wayland Text Input Protocol | unstable v3 | MIT |
| Wayland Viewporter Protocol | 1 | MIT |
| Wayland Protocol | 1.24.0 | MIT |
| Wayland EGLStream Controller Protocol | 1.1.1 | MIT |
| Wlr Data Control Unstable V1 Protocol | 2 | MIT |
| Wayland Primary Selection Protocol | 1 | MIT |
| Wayland xdg-activation Protocol | unstable v1, version 1 | MIT |
| Wayland xdg-decoration Protocol | unstable v1, version 1 | MIT |
| Wayland Dialog Protocol | 1 | MIT |
| Wayland XDG Foreign Protocol | 1 | MIT |
| Wayland XDG Output Protocol | unstable v1, version 3 | MIT |
| Wayland XDG Shell Protocol | 1.18 | MIT |
| Wayland XDG System Bell Protocol | 1.18 | MIT |
| Wayland xdg-toplevel-icon Protocol | version 1 | MIT |
| XCB-XInput |  | MIT |
| Data Compression Library (zlib) | 1.4 | Zlib |

Texte / Texts: [licenses/Qt](licenses/Qt). Die Liste stammt aus dem Qt-Quelltext; einzelne Teile werden unter Linux nicht verwendet. / List taken from the Qt source; some parts are not used on Linux.

## 6. Trainingsdaten (nicht enthalten) / Training data (not included)

- RawNIND, Benoit Brummer & Christophe De Vleeschouwer, und / and Okeinla dataset, Ayeda Okambawa: CC BY-SA 4.0 (Training von / of Okeinla)
- [metadata-extractor-images](https://github.com/drewnoakes/metadata-extractor-images), Drew Noakes: freie Nutzung / free use
- RAW-Testbilder aus / RAW test images from [darktable-tests](https://github.com/darktable-org/darktable-tests), [darktable-ai](https://github.com/darktable-org/darktable-ai), [canon_cr3](https://github.com/lclevy/canon_cr3), [rawpy](https://github.com/letmaik/rawpy)
- Hintergrundbilder aus / Wallpapers from Ubuntu, elementary OS, MATE, Budgie, Lomiri, Edubuntu, GNOME, KDE: CC0, CC BY, CC BY-SA, GPL, Unsplash u. a. / and others
- **Hinweis / Note:** Ein Foto (Canon EOS 5D Mark II, rawsamples.ch) steht unter CC BY-NC-SA 4.0. Es lieferte 36 von 612 Ausschnitten eines Nebendatensatzes und ist hier nicht enthalten. / One photo (Canon EOS 5D Mark II, rawsamples.ch) is CC BY-NC-SA 4.0. It supplied 36 of 612 crops in an auxiliary set and is not included here.

## 7. Bilder der Projektseite / Images on the project page

Fotos / Photos: NASA (ISS030-E-122639, ISS042-E-297200), entrauscht / denoised. Keine Empfehlung durch die NASA. / No endorsement by NASA.

Farbtafel / Colour chart: [raw.pixls.us](https://raw.pixls.us), CC0 1.0.

---
Rawinator steht in keiner Verbindung zu DxO, Adobe, NASA oder einem Kamerahersteller. / Rawinator is not affiliated with DxO, Adobe, NASA or any camera manufacturer.
