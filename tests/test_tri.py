from pathlib import Path

from gestion_notes.__main__ import main

DONNEES = str(Path(__file__).resolve().parent.parent / "donnees" / "exemple.csv")


def noms_affiches(capsys, *options):
    main([DONNEES, *options])
    lignes = capsys.readouterr().out.splitlines()
    return [ligne.split()[1] for ligne in lignes if ligne.split() and ligne.split()[0].isdigit()]


def test_tri_par_moyenne_par_defaut(capsys):
    noms = noms_affiches(capsys)
    assert noms[0] == "Carine"
    assert noms[-1] == "Daouda"


def test_tri_par_nom(capsys):
    noms = noms_affiches(capsys, "--tri", "nom")
    assert noms == sorted(noms)


def test_tri_par_moyenne_explicite(capsys):
    assert noms_affiches(capsys, "--tri", "moyenne") == noms_affiches(capsys)
