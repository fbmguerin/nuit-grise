#!/usr/bin/python3
"""Nuit grise : le bureau KDE Plasma en niveaux de gris, aux heures choisies."""

import json
import os
import subprocess
import sys
from datetime import datetime, time
from pathlib import Path

from PySide6.QtCore import Property, QObject, QSettings, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

import horaire

NOM = "nuit-grise"
EFFET = "colorblindnesscorrection"


def commande(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True,
                          timeout=5).stdout.strip()


def effet(methode):
    return commande("busctl", "--user", "call", "org.kde.KWin", "/Effects",
                    "org.kde.kwin.Effects", methode, "s", EFFET)


def est_gris():
    return effet("isEffectLoaded") == "b true"


def regler_gris(gris):
    def ecrire(groupe, cle, valeur, *options):
        commande("kwriteconfig6", "--file", "kwinrc", "--group", groupe,
                 "--key", cle, *options, valeur)

    if gris:
        ecrire(f"Effect-{EFFET}", "Mode", "3")  # 3 = niveaux de gris
        ecrire(f"Effect-{EFFET}", "Intensity", "1.0")
    ecrire("Plugins", f"{EFFET}Enabled", "true" if gris else "false", "--type", "bool")
    if gris:
        if effet("loadEffect") != "b true" and not est_gris():
            raise RuntimeError("KWin a refusé de charger l'effet.")
        # Sans cela, l'effet garde les anciens réglages de KWin (couleurs délavées).
        effet("reconfigureEffect")
    else:
        effet("unloadEffect")


def moment(date):
    """« à 22:45 » ou « demain à 07:00 »."""
    jours = (date.date() - datetime.now().date()).days
    prefixe = {0: "", 1: "demain "}.get(jours, f"le {date:%d/%m} ")
    return f"{prefixe}à {date:%H:%M}"


class Nuit(QObject):
    change = Signal()

    def __init__(self):
        super().__init__()
        self.reglages = QSettings(NOM, NOM)
        self._automatique = self.reglages.value("automatique", True, type=bool)
        self._debut = self._heure("debut", "22:45")
        self._fin = self._heure("fin", "07:00")
        self._derog = self._lire_derogation()
        self._gris = False
        self._erreur = ""
        self.minuteur = QTimer(self, interval=20_000)
        self.minuteur.timeout.connect(self.appliquer)
        self.minuteur.start()
        # Laisse finir la saisie des heures avant de toucher à l'écran.
        self.delai = QTimer(self, interval=1000, singleShot=True)
        self.delai.timeout.connect(self.appliquer)

    def _heure(self, cle, defaut):
        try:
            return time.fromisoformat(self.reglages.value(cle, defaut))
        except (TypeError, ValueError):
            return time.fromisoformat(defaut)

    def _lire_derogation(self):
        try:
            d = json.loads(self.reglages.value("derogation", ""))
            jusqua = d["jusqua"] and datetime.fromisoformat(d["jusqua"])
            return horaire.Derogation(d["gris"], jusqua, d["report"])
        except (TypeError, ValueError, KeyError):
            return None

    def _enregistrer(self):
        self.reglages.setValue("automatique", self._automatique)
        self.reglages.setValue("debut", f"{self._debut:%H:%M}")
        self.reglages.setValue("fin", f"{self._fin:%H:%M}")
        d = self._derog
        self.reglages.setValue("derogation", "" if d is None else json.dumps({
            "gris": d.gris, "report": d.report,
            "jusqua": d.jusqua and d.jusqua.isoformat()}))
        self.reglages.sync()

    def _plage(self):
        return self._automatique, self._debut, self._fin

    @Slot()
    def appliquer(self):
        maintenant = datetime.now()
        if self._derog and not horaire.active(self._derog, maintenant):
            self._derog = None
            self._enregistrer()
        voulu = horaire.veut_gris(maintenant, *self._plage(), self._derog)
        try:
            if est_gris() != voulu:
                regler_gris(voulu)
            self._gris = est_gris()
            self._erreur = ""
        except (OSError, subprocess.SubprocessError, RuntimeError) as e:
            self._erreur = getattr(e, "stderr", "") or str(e)
        self.change.emit()

    def _modifier(self):
        self._enregistrer()
        self.appliquer()

    @Slot(bool)
    def reglerAutomatique(self, valeur):
        self._automatique = valeur
        self._derog = None
        self._modifier()

    @Slot(int, int, int, int)
    def reglerHeures(self, debut_h, debut_m, fin_h, fin_m):
        self._debut = time(debut_h, debut_m)
        self._fin = time(fin_h, fin_m)
        self._derog = None
        self._enregistrer()
        self.change.emit()
        self.delai.start()

    @Slot()
    def basculer(self):
        self._derog = horaire.bascule(datetime.now(), *self._plage(), self._derog)
        self._modifier()

    @Slot(int)
    def reporter(self, heures):
        """heures = 0 : pas ce soir."""
        if self._automatique:
            self._derog = horaire.reporter(
                datetime.now(), self._debut, self._fin, heures or None)
            self._modifier()

    @Slot()
    def reprendre(self):
        self._derog = None
        self._modifier()

    def _detail(self):
        maintenant = datetime.now()
        d = self._derog if horaire.active(self._derog, maintenant) else None
        date = horaire.prochain_changement(maintenant, *self._plage(), d)
        if date is None:
            suite = "Aucun changement prévu."
        else:
            etat = "Retour des couleurs" if self._gris else "Passage en gris"
            suite = f"{etat} {moment(date)}."
        if d and d.report:
            return f"Gris retardé. {suite}"
        if d and self._automatique:
            return f"Modifié à la main. {suite}"
        if not self._automatique:
            return "Programmation désactivée."
        return suite

    automatique = Property(bool, lambda s: s._automatique, notify=change)
    debutH = Property(int, lambda s: s._debut.hour, notify=change)
    debutM = Property(int, lambda s: s._debut.minute, notify=change)
    finH = Property(int, lambda s: s._fin.hour, notify=change)
    finM = Property(int, lambda s: s._fin.minute, notify=change)
    gris = Property(bool, lambda s: s._gris, notify=change)
    derogation = Property(bool, lambda s: s._automatique and s._derog is not None,
                          notify=change)
    detail = Property(str, _detail, notify=change)
    erreur = Property(str, lambda s: s._erreur, notify=change)


def envoyer(adresse, message):
    """Transmet un ordre à l'instance déjà lancée, s'il y en a une."""
    prise = QLocalSocket()
    prise.connectToServer(adresse)
    if not prise.waitForConnected(500):
        return False
    prise.write(message.encode())
    prise.waitForBytesWritten(500)
    # L'instance ferme la connexion une fois l'ordre exécuté.
    prise.waitForDisconnected(5000)
    return True


def creer_icone(app, nuit, ouvrir, quitter):
    icone = QSystemTrayIcon(app)
    menu = QMenu()
    menu.addAction("Ouvrir").triggered.connect(ouvrir)
    bascule = menu.addAction("")
    bascule.triggered.connect(nuit.basculer)
    menu.addSeparator()
    reports = []
    for texte, heures in (("Retarder le gris d’une heure", 1),
                          ("Retarder le gris de deux heures", 2),
                          ("Pas de gris ce soir", 0)):
        action = menu.addAction(texte)
        action.triggered.connect(lambda _=False, h=heures: nuit.reporter(h))
        reports.append(action)
    reprendre = menu.addAction("Revenir à la programmation")
    reprendre.triggered.connect(nuit.reprendre)
    menu.addSeparator()
    menu.addAction("Quitter (remet les couleurs)").triggered.connect(quitter)

    def actualiser():
        bascule.setText("Remettre les couleurs" if nuit.gris else "Passer en gris")
        for action in reports:
            action.setEnabled(nuit.automatique)
        reprendre.setVisible(nuit.derogation)
        icone.setIcon(QIcon.fromTheme(
            "redshift-status-on" if nuit.gris else "redshift-status-day"))
        icone.setToolTip(f"Nuit grise — {nuit.detail}")

    nuit.change.connect(actualiser)
    icone.activated.connect(
        lambda raison: raison == QSystemTrayIcon.ActivationReason.Trigger and ouvrir())
    icone.setContextMenu(menu)
    icone.menu = menu  # garde le menu en vie
    actualiser()
    icone.show()
    return icone


def main():
    options = sys.argv[1:]
    app = QApplication(sys.argv)
    app.setApplicationName(NOM)
    app.setApplicationDisplayName("Nuit grise")
    app.setDesktopFileName(NOM)
    app.setWindowIcon(QIcon.fromTheme("weather-clear-night"))
    app.setQuitOnLastWindowClosed(False)

    adresse = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), NOM)
    if "--quitter" in options:
        if not envoyer(adresse, "quitter") and est_gris():
            regler_gris(False)
        return 0
    if envoyer(adresse, "rien" if "--cache" in options else "ouvrir"):
        return 0
    QLocalServer.removeServer(adresse)  # reste d'un arrêt brutal
    serveur = QLocalServer(app)
    if not serveur.listen(adresse):
        print(serveur.errorString(), file=sys.stderr)
        return 1

    QQuickStyle.setStyle("org.kde.desktop")
    nuit = Nuit()
    moteur = QQmlApplicationEngine()
    moteur.setInitialProperties({"nuit": nuit})
    moteur.load(QUrl.fromLocalFile(str(Path(__file__).resolve().parent / "Main.qml")))
    if not moteur.rootObjects():
        return 1
    fenetre = moteur.rootObjects()[0]

    def ouvrir():
        fenetre.show()
        fenetre.raise_()
        fenetre.requestActivate()

    def quitter():
        nuit.minuteur.stop()
        nuit.delai.stop()
        try:
            if est_gris():
                regler_gris(False)
        finally:
            app.exit(0)

    def recevoir():
        prise = serveur.nextPendingConnection()

        def lire():
            ordre = bytes(prise.readAll()).decode()
            if ordre == "ouvrir":
                ouvrir()
            elif ordre == "quitter":
                quitter()
            prise.disconnectFromServer()

        prise.readyRead.connect(lire)

    serveur.newConnection.connect(recevoir)
    creer_icone(app, nuit, ouvrir, quitter)
    nuit.appliquer()
    if "--cache" not in options:
        ouvrir()
    code = app.exec()
    del moteur  # avant « nuit », que le QML utilise
    return code


if __name__ == "__main__":
    sys.exit(main())
