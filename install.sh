#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
[[ $EUID == 0 ]] || { echo 'Bitte sudo bash install.sh verwenden'; exit 1; }
apt-get update
apt-get install -y python3 cifs-utils
install -m 755 smb-manager.py /usr/local/bin/smb-manager
echo 'Start: sudo smb-manager'
