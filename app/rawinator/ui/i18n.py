# Copyright (C) 2026 Sascha Pape
# SPDX-License-Identifier: GPL-3.0-only
LANG='de'
EN={'Bilder':'Photos','Ordner':'Folder','Speicherkarte':'Memory card','RAW-Dateien auswählen':'Choose RAW files','Ordner auswählen':'Choose folder',
'RAW-Fotos hierher ziehen':'Drop RAW photos here','oder oben Bilder bzw. einen Ordner hinzufügen':'or add photos or a folder above','KI-Entrauschung':'AI denoising','Luminanz':'Luminance','Details':'Detail',
'100 = Rauschen vollständig entfernen. Kleinere Werte lassen feines Korn stehen.':'100 = remove all noise. Lower values keep some fine grain.','Hebt feine Strukturen nach dem Entrauschen an.':'Lifts fine structure after denoising.',
'Optik':'Optics','Verzeichnung':'Distortion','Farbsäume':'Colour fringes','Vignettierung':'Vignetting','Objektivschärfe':'Lens sharpness','Aus':'Off','Sanft':'Soft','Normal':'Normal','Stark':'Strong',

'Kein Objektiv erkannt':'No lens detected','Objektiv':'Lens','Automatisch':'Automatic','Objektiv wählen':'Choose lens','kein Profil gefunden':'no profile found','Ausgabe':'Output','DNG verlustfrei komprimieren':'Lossless DNG compression','Farbraum':'Colour space','JPEG-Qualität':'JPEG quality',
'Speichern in':'Save to','Unterordner':'Subfolder','Neben dem Original':'Next to original','Fester Ordner':'Fixed folder','Dateiname':'File name','Platzhalter: {name} {date} {time} {camera} {lens} {iso} {nr} {app}':'Placeholders: {name} {date} {time} {camera} {lens} {iso} {nr} {app}',
'Falls vorhanden':'If file exists','Nummer anhängen':'Add number','Überschreiben':'Overwrite','Überspringen':'Skip','Rechnen mit':'Compute on','Prozessor':'Processor','Grafikkarte wird geprüft …':'Checking graphics card …','Voreinstellung':'Preset','Standard':'Default','Speichern …':'Save …','Löschen':'Delete','Name der Voreinstellung':'Preset name',
'Bild verarbeiten':'Process photo','{n} Bilder verarbeiten':'Process {n} photos','Abbrechen':'Cancel','Vorher':'Before','Nachher':'After','Ganzes Bild':'Whole photo','Vorschau wird berechnet …':'Computing preview …','Ins Bild klicken: Vergleich bei 100 %':'Click the photo to compare at 100 %',
'Bild {i} von {n}':'Photo {i} of {n}','Fertig: {n} Bilder':'Done: {n} photos','Fertig: 1 Bild':'Done: 1 photo','{n} fehlgeschlagen':'{n} failed','Abgebrochen':'Cancelled','Ordner öffnen':'Open folder','Öffnen mit':'Open with','Entfernen':'Remove','Alle entfernen':'Remove all','Alle auswählen':'Select all',
'Über Rawinator':'About Rawinator','Ein Projekt von Sascha Pape':'A project by Sascha Pape','Bitte mindestens ein Ausgabeformat wählen.':'Please choose at least one output format.','noch etwa {t}':'about {t} left','Die Grafikkarte hat nicht geantwortet. Es wird mit dem Prozessor weitergerechnet.':'The graphics card did not respond. Continuing on the processor.',
'Nicht lesbar':'Not readable','Zu wenig Arbeitsspeicher':'Not enough memory','bereits vorhanden':'already exists','Keine RAW-Dateien gefunden.':'No RAW files found.','Schließen':'Close','Es wird noch gerechnet. Wirklich beenden?':'Still processing. Really quit?','Beenden':'Quit','Weiterrechnen':'Keep going','Suchen':'Search','Sprache':'Language','Bildinformationen':'Photo details','KI':'AI','Vergleich':'Compare',
'Alle Fotos bleiben auf deinem Rechner. Originale werden nie verändert.':'All photos stay on your computer. Originals are never changed.','Entfernt Rauschen, bevor du dein RAW entwickelst.':'Removes noise before you develop your RAW.','Lizenz und Quellen':'License and credits'}
def tr(s,**k):
    s=EN.get(s,s) if LANG=='en' else s
    for a,b in k.items(): s=s.replace('{'+a+'}',str(b))
    return s
