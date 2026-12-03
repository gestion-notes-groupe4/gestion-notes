"""Tests de l'affichage en ligne de commande."""

from gestion_notes.__main__ import main


def test_chaque_ligne_finit_par_admis_ou_ajourne(capsys):
    main(["donnees/exemple.csv"])
    sortie = capsys.readouterr().out.strip().splitlines()
    lignes_etudiants = [ligne for ligne in sortie if ligne.split() and ligne.split()[0].isdigit()]
    assert lignes_etudiants
    for ligne in lignes_etudiants:
        assert ligne.endswith(("Admis", "Ajourné"))
