"""Tests de l'affichage en ligne de commande."""

from gestion_notes.__main__ import main


def test_chaque_ligne_finit_par_admis_ou_ajourne(capsys):
    main(["donnees/exemple.csv"])
    sortie = capsys.readouterr().out.strip().splitlines()
    lignes_etudiants = [ligne for ligne in sortie if ligne.split() and ligne.split()[0].isdigit()]
    assert lignes_etudiants
    for ligne in lignes_etudiants:
        assert ligne.endswith(("Admis", "Ajourné"))


def test_ajourne_n_est_pas_affiche_deux_fois(capsys):
    main(["donnees/exemple.csv"])
    for ligne in capsys.readouterr().out.splitlines():
        assert ligne.count("Ajourné") <= 1, ligne
