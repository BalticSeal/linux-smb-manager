# Linux SMB Manager

**Mount and manage SMB shares with style.**

Version 1.0.0 Beta | BalticSeal | Freeware

Farbige Terminaloberfläche für SMB-Freigaben auf Linux. Kein Desktop erforderlich.

## Funktionen

- Quellen hinzufügen, bearbeiten, entfernen, verbinden und trennen
- Permanente Mounts über fstab, optional beim Systemstart
- Lokale Benutzer- und Gruppenzuordnung, optionaler Schreibschutz
- Geschützte Zugangsdaten und fstab-Sicherungen
- Laufwerksübersicht mit Aktualisierung alle fünf Sekunden, auch für externe SMB-Mounts

## Installation (Ubuntu/Debian mit systemd)

```bash
sudo apt install git -y
git clone https://github.com/BalticSeal/linux-smb-manager.git
cd linux-smb-manager
sudo bash install.sh
sudo smb-manager
```

Navigation: Pfeiltasten, Enter, Esc, Bild auf/ab, F5.
Mountpoints: `/media/nas/QUELLENNAME`. Konfiguration und Zugangsdaten: `/etc/linux-smb-manager/`.
Nur vom Manager angelegte fstab-Einträge werden verwaltet. Beim Bearbeiten müssen die Zugangsdaten erneut eingegeben werden.

## Beta-Hinweis

Root-Rechte erforderlich. Vor Einsatz VM-Snapshot und fstab-Sicherung erstellen. Reale SMB-Verbindungen und Ubuntu 26.04 wurden noch nicht praktisch getestet. Die Statusanzeige erkennt Mounts, prüft aber nicht kontinuierlich die Erreichbarkeit des NAS. Keine Speicherbelegungsanzeige in dieser Version.

## Deinstallation

Quellen bei Bedarf zuerst im Manager entfernen. Danach `sudo bash uninstall.sh`. Der Deinstaller entfernt nur das Programm; Mounts, Zugangsdaten und fstab bleiben erhalten.

## Lizenz

Kostenlose private und gewerbliche Nutzung gemäß [BalticSeal Freeware License](LICENSE). Keine Open-Source-Lizenz.
