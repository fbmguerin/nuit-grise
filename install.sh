#!/bin/sh
# Installe (ou retire avec --desinstaller) Nuit grise pour l'utilisateur, sans sudo.
set -eu

dossier=$(dirname "$(readlink -f "$0")")
lanceur="${XDG_DATA_HOME:-$HOME/.local/share}/applications/nuit-grise.desktop"
demarrage="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/nuit-grise.desktop"

if [ "${1:-}" = "--desinstaller" ]; then
    /usr/bin/python3 "$dossier/nuit_grise.py" --quitter ||
        echo "Attention : couleurs non rétablies (KWin injoignable)." >&2
    rm -f "$lanceur" "$demarrage"
    echo "Nuit grise désinstallé."
    exit 0
fi

ecrire() { # fichier, options
    mkdir -p "$(dirname "$1")"
    cat > "$1" <<FIN
[Desktop Entry]
Type=Application
Name=Nuit grise
Comment=Bureau en niveaux de gris aux heures choisies
Exec=/usr/bin/python3 "$dossier/nuit_grise.py"$2
Icon=weather-clear-night
Categories=Utility;Qt;KDE;
Terminal=false
FIN
}

ecrire "$lanceur" ""
ecrire "$demarrage" " --cache"
echo "Nuit grise installé : cherchez « Nuit grise » dans le menu."
