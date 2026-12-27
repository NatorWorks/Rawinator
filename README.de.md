[English](README.md) | **Deutsch**

# <img src="app/rawinator/data/rawinator.svg" width="40" alt=""> Rawinator

Rawinator entfernt Rauschen aus RAW-Fotos, bevor du sie entwickelst. Ein neuronales Netz entrauscht und setzt die Sensordaten in einem Schritt zum Farbbild zusammen. Das Ergebnis ist ein DNG, das du in darktable, RawTherapee und anderen Programmen weiterbearbeitest.

![Rawinator mit geöffnetem Foto](docs/images/1-hauptfenster-de.jpg)

## Vorher und nachher

![Vergleich bei 100 %](docs/images/vergleich-de.jpg)

*Fotos auf dieser Seite: NASA (ISS030-E-122639, ISS042-E-297200), Farbtafel von raw.pixls.us (CC0). Ausschnitte daraus gehörten auch zu einem Nebendatensatz des Trainings.*

## Screenshots

| | |
|---|---|
| <img src="docs/images/2-vergleich-raumstation-de.jpg" alt="Vergleich bei 100 %, Nikon D4, ISO 6400"><br>Vergleich bei 100 %, Nikon D4, ISO 6400 | <img src="docs/images/3-vergleich-polarlicht-de.jpg" alt="Polarlicht, Nikon D3S, ISO 3200"><br>Polarlicht, Nikon D3S, ISO 3200 |
| <img src="docs/images/4-stapelverarbeitung-de.jpg" alt="Stapelverarbeitung"><br>Stapelverarbeitung | <img src="docs/images/5-ausgabe-einstellungen-de.jpg" alt="Ausgabe-Einstellungen"><br>Ausgabe-Einstellungen |

## Funktionen

- KI-Entrauschung für Bayer-Sensoren und Fuji X-Trans, mit Reglern für Luminanz und Details
- Vergleich vorher/nachher bei 100 %
- Korrektur von Verzeichnung, Farbsäumen und Vignettierung für über 1.500 Objektive, dazu Objektivschärfe
- Entfernt Hot- und Deadpixel und erhält dabei helle Sterne
- Ausgabe als DNG, TIFF (16 Bit) und JPEG mit Metadaten
- Stapelverarbeitung, Voreinstellungen, Speicherkarten-Erkennung, Kommandozeile
- Rechnet auf Vulkan-Grafikkarten von Intel, AMD und NVIDIA, sonst auf dem Prozessor
- X11 und Wayland, Deutsch und Englisch
- Arbeitet nur auf deinem Rechner. Originale werden nie verändert.

## Installation

Lade das passende Paket unter [Releases](https://github.com/NatorWorks/Rawinator/releases) herunter.

**Windows 10 und 11** (64 Bit): `Rawinator-1.0.1-Setup.exe` herunterladen und starten. Meldet sich Windows mit „Der Computer wurde durch Windows geschützt“, auf „Weitere Informationen“ und dann „Trotzdem ausführen“ klicken. Das Setup ist nicht signiert.

**Linux Mint, Ubuntu, Debian** (Mint ab 21, Ubuntu ab 22.04, Debian ab 12)

```
sudo apt install ./rawinator_1.0.1_amd64.deb
```

**Fedora**

```
sudo dnf install ./rawinator-1.0.1-1.x86_64.rpm
```

Entfernen: `sudo apt remove rawinator` oder `sudo dnf remove rawinator`

## Kommandozeile

```
rawinator --cli -f dng,jpg -o ~/Bilder/entrauscht *.CR3
rawinator --cli --gpu-list
```

## Bekannte Grenzen

- Version 1.0.0 wurde mit einem simulierten Vulkan-Gerät und auf dem Prozessor geprüft. Rückmeldungen zu echten Grafikkarten sind [willkommen](https://github.com/NatorWorks/Rawinator/issues).
- Nicht unterstützt: Sigma Quattro und Merrill, reine Schwarzweiß-Sensoren.
- Astrofotos erst stacken, dann entrauschen. Sehr schwache Sterne können sonst verschwinden.

## Qualität des Netzes

Das Netz ist eine weitertrainierte Fassung von [Okeinla 1.0](https://github.com/AyedaOk/okeinla). PSNR auf 32 zurückgehaltenen RAW-Ausschnitten mit künstlichem Rauschen, höher ist besser:

| ISO | Okeinla 1.0 | Rawinator |
|---|---|---|
| 100 | 39,1 dB | 42,8 dB |
| 3.200 | 37,4 dB | 39,0 dB |
| 51.200 | 31,9 dB | 32,5 dB |

Künstliches Rauschen ersetzt keinen Vergleich mit echten Aufnahmen. Skripte zum Weitertrainieren liegen in [`training`](training/src/LIESMICH.txt).

## Selbst bauen

1. [python-build-standalone](https://github.com/astral-sh/python-build-standalone) 3.12 nach `pkg/rt/python` legen
2. `pkg/rt/python/bin/python3.12 -m pip install --target pkg/rt/site numpy opencv-python-headless rawpy ncnn lensfunpy pyexiv2 imagecodecs PySide6-Essentials`
3. OpenCV ohne unfreie Teile bauen: `pkg/opencv-build.sh`
4. xcb-util-Bibliotheken nach `pkg/rt/site/PySide6/Qt/lib` kopieren
5. `CV2_SO=… bash pkg/trim.sh`, danach `bash pkg/build.sh`

## Lizenz

© 2026 Sascha Pape. Programm und Netzgewichte stehen unter der [GPL-3.0](LICENSE) (nur Version 3). Du darfst Rawinator nutzen, weitergeben und ändern, wenn der Quellcode dabei verfügbar bleibt. Die Lensfun-Daten stehen unter CC BY-SA 3.0. Alle fremden Bestandteile: [THIRD-PARTY-LICENSES.md](THIRD-PARTY-LICENSES.md).

Rawinator steht in keiner Verbindung zu DxO, Adobe, NASA oder einem Kamerahersteller.
