# Nuit grise

Passe le bureau KDE Plasma en niveaux de gris aux heures choisies (22:45 → 07:00 par défaut).

S'appuie sur l'effet KWin « Correction du daltonisme », mode niveaux de gris.

## Installation

    ./install.sh                  # lanceur + démarrage automatique, sans sudo
    ./install.sh --desinstaller

Dépendances (Fedora) : `python3-pyside6`, `kf6-kirigami`, `kf6-qqc2-desktop-style`.

## Utilisation

- Fenêtre ou icône de notification : passer en gris ou en couleurs, retarder le
  gris (une heure, deux heures, pas ce soir), choisir les heures.
- Un changement manuel dure jusqu'au prochain début ou fin prévu.
- Fermer la fenêtre laisse le programme tourner. « Quitter » remet les couleurs.
- Tant qu'il tourne, le programme impose son état : une activation faite dans les
  Paramètres système est annulée en moins de 20 secondes.

## Tests

    python3 -m unittest
