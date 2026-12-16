# OpenCV-Playing-Card-Detector — Blackjack

Speel blackjack met echte kaarten voor de webcam. Een YOLOv8-model herkent elke kaart, bijvoorbeeld `10H` wordt "Tien van harten", en het programma houdt de handen van 1 tot 4 spelers en de dealer bij.

## Gebruik

Installeer de afhankelijkheden en start het spel vanuit deze map:

```
pip install -r requirements.txt
python CardDetector.py
```

Er openen twee vensters:

- **Blackjack camera**: het camerabeeld met de herkende kaarten en een tekstpaneel (alleen op de laptop).
- **Blackjack tafel**: de speltafel met getekende kaarten, dealer boven en de spelers naast elkaar eronder. De dichte dealerkaart ligt als achterkant op tafel tot alle spelers klaar zijn. Wie aan de beurt is, staat in een geel kader. Rechtsboven zie je welke stoelen bezet zijn. Een geel gestippeld vak laat zien waar de volgende kaart komt.

De toetsen werken in beide vensters. Ook de touch-knoppen onderaan de tafel kun je met de muis aanklikken.

## Spelers erbij of weg

Het spel start met 1 speler. Vóór de eerste kaart van een ronde druk je `1`, `2`, `3` of `4` om iemand op die stoel te laten zitten, of om die stoel weer vrij te maken. Er kunnen maximaal 4 spelers meedoen en er blijft altijd minstens 1 over. Komt er tijdens een ronde iemand bij, druk dan eerst `N` en daarna het stoelnummer. Met `START_PLAYERS` bovenin `CardDetector.py` kies je met hoeveel spelers het spel start.

## Zo speel je een ronde

1. **Delen**: laat de kaarten één voor één aan de camera zien: twee keer de tafel rond, eerst alle spelers op volgorde en dan de dealer. De eerste dealerkaart is open, de tweede dicht. Haal elke kaart weg voordat je de volgende laat zien.
2. De **dichte kaart** van de dealer wordt herkend en onthouden, maar het scherm verbergt hem: er staat `[dicht]`, de dealerscore is bijvoorbeeld `9 + ?`, en in het camerabeeld staat bij die kaart `?` in plaats van de naam.
3. **Spelers**, om de beurt op stoelvolgorde: druk `H` (hit) en laat een kaart zien, of druk `S` (stand) als je klaar bent. Boven 21 ben je bust. Met blackjack sla je je beurt over en bij 21 is je beurt vanzelf voorbij.
4. **Dealer**: als alle spelers klaar zijn, draait het scherm de dichte kaart om. Onder 17 laat de dealer nog een kaart zien, tot 17 of meer. Zijn alle spelers bust of hebben ze blackjack, dan trekt de dealer niet.
5. Onder elke speler verschijnt de uitslag tegen de dealer. Druk `N` voor een nieuwe ronde.

Een kaart telt pas als hij een paar frames stil in beeld is. Een balkje laat zien hoe ver de herkenning is. Elke kaart telt één keer per ronde.

| Toets | Actie |
|---|---|
| `H` | hit: nog een kaart voor de speler die aan de beurt is |
| `S` | stand: speler is klaar |
| `U` | laatste kaart of actie ongedaan maken (bij een verkeerd herkende kaart) |
| `N` | nieuwe ronde |
| `1`–`4` | speler erbij op die stoel, of stoel vrijmaken (alleen vóór de eerste kaart) |
| `Q` | stoppen |

De webcam is USB-camera index 0, op 1280×720. Een andere camera kies je via het laatste argument van `VideoStream` in `CardDetector.py`.

## Raspberry Pi

Op de Pi werkt het spel met het 7-inch touchscreen (Waveshare HDMI LCD (H), 1024×600), een USB-webcam en één zwarte (HIT) en één rode (STAND) knop die alle spelers delen. `settings.py` herkent de Pi vanzelf en schakelt dan over:

- de tafel vult het hele scherm;
- het camerabeeld wordt niet getoond, zodat niemand de dichte dealerkaart kan zien;
- de herkenning werkt met kleinere beelden (416 px), en een kaart telt al na 3 frames;
- de knoppen worden uitgelezen via GPIO.

### Bediening

| Wat | Waar |
|---|---|
| **HIT** (nog een kaart) | zwarte knop (werkt voor de speler die aan de beurt is) |
| **STAND** (klaar) | rode knop (werkt voor de speler die aan de beurt is) |
| Spelers erbij of weg | touch-knoppen `STOEL 1`–`4` onderaan (alleen vóór de eerste kaart van een ronde) |
| Ongedaan maken | touch-knop `ONGEDAAN` |
| Nieuwe ronde | touch-knop `NIEUWE RONDE` (tijdens een lopende ronde: twee keer tikken) |
| Stoppen | `X` rechtsboven, twee keer tikken |

Na STAND gaat de beurt naar de volgende speler; de knoppen werken dan voor die speler.

### Aansluiting van de knoppen

Elke knop zit tussen de GPIO-pin en een GND-pin. Er zijn geen weerstanden nodig, want de interne pull-up van de Pi wordt gebruikt. De nummers zijn GPIO-nummers, geen pinnummers op de header.

| Knop | GPIO |
|---|---|
| Zwart = HIT | GPIO21 |
| Rood = STAND | GPIO20 |

Andere pinnen, of zwart en rood omgedraaid, stel je in bij `BUTTON_PINS` in `settings.py`.

### Installatie op de Pi

1. **Flashen** met Raspberry Pi Imager: kies **Raspberry Pi OS (64-bit)**, de versie met bureaublad (Ultralytics heeft 64-bit nodig). Stel bij de instellingen een gebruikersnaam, de wifi en **SSH** in.
2. **Scherm op 1024×600 zetten.** Dit paneel meldt zich niet altijd als aangesloten, en de Pi 4 weigert een zelfgemaakte 1024×600-timing met oneven horizontale getallen. Zonder de regel hieronder blijft de HDMI-uitgang uit en is het scherm zwart. Open na het flashen op je laptop het bestand `cmdline.txt` op de SD-kaart (partitie `bootfs`), en zet aan het eind van de **enige** regel, met een spatie ervoor:

   ```
   vc4.force_hotplug=1 video=HDMI-A-1:1024x600@60D
   ```

   Laat de `M` weg: `1024x600M` laat de kernel een timing berekenen die de Pi 4 afwijst. `HDMI-A-1` is **HDMI0**, de micro-HDMI-poort het dichtst bij de USB-C-stroomaansluiting. Gebruik je HDMI1, schrijf dan `HDMI-A-2` en `vc4.force_hotplug=2`.
3. **Aansluiten**: de HDMI-kabel in HDMI0, de USB-kabel van het scherm (stroom en touch) in de Pi, en de webcam in een USB-poort.
4. **Projectmap naar de Pi kopiëren**, zonder `.venv`, en in die map uitvoeren:

   ```
   bash pi_setup.sh
   ```

   Het script installeert alles en zet het model om naar NCNN. Bij trage internet kan dat een uur duren. Mislukt het halverwege, voer het dan gewoon opnieuw uit.

`pi_setup.sh` neemt deze lessen mee:
- `--system-site-packages`: de venv kan de GPIO-bibliotheken van Raspberry Pi OS gebruiken.
- **CPU-versie van `torch`**: de gewone `torch` voor ARM haalt gigabytes aan NVIDIA/CUDA-pakketten binnen die een Pi niet kan gebruiken.
- `TMPDIR` op de SD-kaart: `/tmp` staat in het werkgeheugen en is te klein voor `torch`.
- `--resume-retries`: een afgebroken download gaat verder waar hij was.

### Testen en starten

`pi_test.py` test elk onderdeel apart. Via SSH zet je `DISPLAY=:0` ervoor, zodat het venster op het touchscreen komt:

```
source .venv/bin/activate
DISPLAY=:0 python pi_test.py scherm    # groen scherm, tikken tekent stippen
DISPLAY=:0 python pi_test.py camera    # webcambeeld
python pi_test.py knoppen              # elke knopdruk in de terminal
python pi_test.py model                # laadtijd en snelheid van het model
```

Het spel zelf:

```
DISPLAY=:0 python CardDetector.py
```

Start je het in een terminal op het bureaublad van de Pi zelf, dan is `DISPLAY=:0` niet nodig.

Tips:
- Controleer de resolutie via SSH met `WAYLAND_DISPLAY=wayland-0 wlr-randr`. Het scherm moet op `1024x600` staan.
- Rechtsonder op de tafel staat hoeveel beelden per seconde de herkenning haalt. Is dat te traag, zet `IMGSZ` in `settings.py` op 320 en exporteer het model opnieuw met `imgsz=320`.
- Wordt de webcam niet gevonden, pas dan `CAMERA_INDEX` in `settings.py` aan.

## Bestanden

- `CardDetector.py` — hoofdprogramma: camera, herkenning en het spelpaneel
- `Blackjack.py` — spelregels (puntentelling, beurten, uitslag)
- `TableView.py` — tekent de speltafel (1024×600) met de kaarten en de touch-knoppen
- `Buttons.py` — leest de hit- en stand-knoppen via GPIO
- `settings.py` — instellingen die verschillen tussen laptop en Pi (scherm, camera, knoppen, snelheid)
- `requirements-pi.txt` — pakketten voor de Pi
- `pi_setup.sh` — installeert alles op de Pi
- `pi_test.py` — test scherm, touch, camera, knoppen en model los van elkaar
- `VideoStream.py` — camerabeeld in een aparte thread
- `models/playing_cards.pt` — YOLOv8-model voor alle 52 kaarten

## Afhankelijkheden

Python 3, plus de pakketten in `requirements.txt` (OpenCV, NumPy, Ultralytics).
