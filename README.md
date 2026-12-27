**English** | [Deutsch](README.de.md)

# <img src="app/rawinator/data/rawinator.svg" width="40" alt=""> Rawinator

Rawinator removes noise from RAW photos before you develop them. A neural network denoises and demosaics the sensor data in one step. The result is a DNG that you can keep editing in darktable, RawTherapee and other programs.

![Rawinator with an open photo](docs/images/1-hauptfenster-en.jpg)

## Before and after

![Comparison at 100 %](docs/images/vergleich-en.jpg)

*Photos on this page: NASA (ISS030-E-122639, ISS042-E-297200), colour chart from raw.pixls.us (CC0). Crops from them were also part of an auxiliary training set.*

## Screenshots

| | |
|---|---|
| <img src="docs/images/2-vergleich-raumstation-en.jpg" alt="Comparison at 100 %, Nikon D4, ISO 6400"><br>Comparison at 100 %, Nikon D4, ISO 6400 | <img src="docs/images/3-vergleich-polarlicht-en.jpg" alt="Aurora, Nikon D3S, ISO 3200"><br>Aurora, Nikon D3S, ISO 3200 |
| <img src="docs/images/4-stapelverarbeitung-en.jpg" alt="Batch processing"><br>Batch processing | <img src="docs/images/5-ausgabe-einstellungen-en.jpg" alt="Output settings"><br>Output settings |

## Features

- AI denoising for Bayer and Fuji X-Trans sensors, with luminance and detail controls
- Before/after comparison at 100 %
- Distortion, colour fringe and vignetting correction for more than 1,500 lenses, plus lens sharpness
- Removes hot and dead pixels while keeping bright stars
- DNG, 16-bit TIFF and JPEG output with metadata
- Batch processing, presets, memory card detection, command line
- Runs on Vulkan graphics cards from Intel, AMD and NVIDIA, otherwise on the processor
- X11 and Wayland, English and German
- Works entirely on your computer. Originals are never changed.

## Installation

Download the package for your system from [Releases](https://github.com/NatorWorks/Rawinator/releases).

**Windows 10 and 11** (64 bit): download and run `Rawinator-1.0.1-Setup.exe`. The setup is not signed: if Windows shows “Windows protected your PC”, choose “More info” and then “Run anyway”.

**Linux Mint, Ubuntu, Debian** (Mint 21+, Ubuntu 22.04+, Debian 12+)

```
sudo apt install ./rawinator_1.0.1_amd64.deb
```

**Fedora**

```
sudo dnf install ./rawinator-1.0.1-1.x86_64.rpm
```

Uninstall: `sudo apt remove rawinator` or `sudo dnf remove rawinator`

## Command line

```
rawinator --cli -f dng,jpg -o ~/Pictures/denoised *.CR3
rawinator --cli --gpu-list
```

## Known limits

- Version 1.0.0 was tested on the processor and on a simulated Vulkan device. Reports from real graphics cards are [welcome](https://github.com/NatorWorks/Rawinator/issues).
- Not supported: Sigma Quattro and Merrill, pure monochrome sensors.
- Stack astrophotos first, then denoise. Very faint stars can disappear otherwise.

## Network quality

The network is a further trained version of [Okeinla 1.0](https://github.com/AyedaOk/okeinla). PSNR on 32 held-out RAW crops with synthetic noise, higher is better:

| ISO | Okeinla 1.0 | Rawinator |
|---|---|---|
| 100 | 39.1 dB | 42.8 dB |
| 3,200 | 37.4 dB | 39.0 dB |
| 51,200 | 31.9 dB | 32.5 dB |

Synthetic noise is no substitute for comparisons on real photos. Training scripts are in [`training`](training/src) (instructions in German).

## Building

1. Put [python-build-standalone](https://github.com/astral-sh/python-build-standalone) 3.12 into `pkg/rt/python`
2. `pkg/rt/python/bin/python3.12 -m pip install --target pkg/rt/site numpy opencv-python-headless rawpy ncnn lensfunpy pyexiv2 imagecodecs PySide6-Essentials`
3. Build OpenCV without its non-free parts: `pkg/opencv-build.sh`
4. Copy the xcb-util libraries to `pkg/rt/site/PySide6/Qt/lib`
5. `CV2_SO=… bash pkg/trim.sh`, then `bash pkg/build.sh`

## License

© 2026 Sascha Pape. Program and network weights are licensed under the [GPL-3.0](LICENSE) (version 3 only). You may use, share and modify Rawinator as long as the source code stays available. The Lensfun data is CC BY-SA 3.0. All third-party components: [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md).

Rawinator is not affiliated with DxO, Adobe, NASA or any camera manufacturer.
