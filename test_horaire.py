import unittest
from datetime import datetime, time

from horaire import bascule, prochain_changement, reporter, veut_gris

DEBUT, FIN = time(22, 45), time(7, 0)


def le(jour, h, m=0):
    return datetime(2026, 11, jour, h, m)


def gris(quand, derog=None, automatique=True):
    return veut_gris(quand, automatique, DEBUT, FIN, derog)


class Horaire(unittest.TestCase):
    def test_plage(self):
        self.assertFalse(gris(le(1, 22, 44)))
        self.assertTrue(gris(le(1, 22, 45)))
        self.assertTrue(gris(le(2, 0)))
        self.assertTrue(gris(le(2, 6, 59)))
        self.assertFalse(gris(le(2, 7)))
        self.assertFalse(gris(le(2, 0), automatique=False))

    def test_bascule_jusqu_au_prochain_horaire(self):
        d = bascule(le(1, 23), True, DEBUT, FIN)
        self.assertFalse(gris(le(2, 6), d))
        self.assertFalse(gris(le(2, 7), d))
        self.assertTrue(gris(le(2, 22, 45), d))
        d = bascule(le(1, 20), True, DEBUT, FIN)
        self.assertTrue(gris(le(1, 20), d))
        self.assertEqual(d.jusqua, le(1, 22, 45))

    def test_bascule_sans_horaire(self):
        d = bascule(le(1, 12), False, DEBUT, FIN)
        self.assertTrue(gris(le(20, 12), d, automatique=False))
        d = bascule(le(20, 12), False, DEBUT, FIN, d)
        self.assertFalse(gris(le(20, 12), d, automatique=False))

    def test_report_avant_la_session(self):
        d = reporter(le(1, 20), DEBUT, FIN, 1)
        self.assertFalse(gris(le(1, 23, 44), d))
        self.assertTrue(gris(le(1, 23, 45), d))

    def test_report_pendant_la_session(self):
        d = reporter(le(2, 1), DEBUT, FIN, 2)
        self.assertFalse(gris(le(2, 2, 59), d))
        self.assertTrue(gris(le(2, 3), d))
        self.assertEqual(reporter(le(2, 6), DEBUT, FIN, 2).jusqua, le(2, 7))

    def test_pas_ce_soir(self):
        for quand in (le(1, 20), le(1, 23), le(2, 3)):
            d = reporter(quand, DEBUT, FIN, None)
            self.assertEqual(d.jusqua, le(2, 7))
            self.assertTrue(gris(le(2, 22, 45), d))
        self.assertEqual(
            prochain_changement(le(1, 20), True, DEBUT, FIN, d), le(2, 22, 45))

    def test_prochain_changement(self):
        self.assertEqual(prochain_changement(le(1, 20), True, DEBUT, FIN), le(1, 22, 45))
        self.assertEqual(prochain_changement(le(1, 23), True, DEBUT, FIN), le(2, 7))
        self.assertIsNone(prochain_changement(le(1, 23), False, DEBUT, FIN))


if __name__ == "__main__":
    unittest.main()
