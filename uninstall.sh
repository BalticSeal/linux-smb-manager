#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Bitte sudo bash uninstall.sh verwenden'; exit 1; }
rm -f /usr/local/bin/smb-manager
echo 'Programm entfernt. Mounts, fstab und Zugangsdaten bleiben unverändert.'
echo 'Quellen vor der Deinstallation bei Bedarf im Manager entfernen.'
