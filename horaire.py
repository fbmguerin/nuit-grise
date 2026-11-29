"""Logique de l'horaire, sans Qt ni KWin."""

from dataclasses import dataclass
from datetime import datetime, time, timedelta


@dataclass
class Derogation:
    """État imposé à la place de l'horaire."""

    gris: bool
    jusqua: datetime | None  # None : sans échéance (horaire désactivé)
    report: bool = False


def dans_plage(t: time, debut: time, fin: time) -> bool:
    """Début inclus, fin exclue. La plage peut passer minuit."""
    if debut <= fin:
        return debut <= t < fin
    return t >= debut or t < fin


def prochaine(maintenant: datetime, heure: time) -> datetime:
    """Prochain passage à cette heure, strictement après maintenant."""
    quand = datetime.combine(maintenant.date(), heure)
    return quand if quand > maintenant else quand + timedelta(days=1)


def active(derog: Derogation | None, maintenant: datetime) -> bool:
    return derog is not None and (derog.jusqua is None or maintenant < derog.jusqua)


def veut_gris(maintenant, automatique, debut, fin, derog=None) -> bool:
    if active(derog, maintenant):
        return derog.gris
    return automatique and dans_plage(maintenant.time(), debut, fin)


def bascule(maintenant, automatique, debut, fin, derog=None) -> Derogation:
    """Inverse l'état jusqu'au prochain début ou fin prévu."""
    gris = not veut_gris(maintenant, automatique, debut, fin, derog)
    jusqua = None
    if automatique:
        jusqua = min(prochaine(maintenant, debut), prochaine(maintenant, fin))
    return Derogation(gris, jusqua)


def reporter(maintenant, debut, fin, heures: int | None) -> Derogation:
    """Reporte la session de quelques heures, ou l'annule (heures=None)."""
    if dans_plage(maintenant.time(), debut, fin):
        depart = maintenant
    else:
        depart = prochaine(maintenant, debut)
    jusqua = prochaine(depart, fin)
    if heures is not None:
        jusqua = min(depart + timedelta(hours=heures), jusqua)
    return Derogation(False, jusqua, report=True)


def prochain_changement(maintenant, automatique, debut, fin, derog=None):
    """Prochain moment où l'état change, ou None."""
    bases = [maintenant]
    dates = []
    if active(derog, maintenant) and derog.jusqua:
        bases.append(derog.jusqua)
        dates.append(derog.jusqua)
    for base in bases:
        dates += [prochaine(base, debut), prochaine(base, fin)]
    actuel = veut_gris(maintenant, automatique, debut, fin, derog)
    for date in sorted(dates):
        if veut_gris(date, automatique, debut, fin, derog) != actuel:
            return date
    return None
