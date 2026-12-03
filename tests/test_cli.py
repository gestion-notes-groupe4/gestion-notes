"""Tests de l'affichage en ligne de commande."""

import json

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


def test_verdicts_alignes_dans_la_meme_colonne(capsys):
    main(["donnees/exemple.csv"])
    lignes = [
        ligne for ligne in capsys.readouterr().out.splitlines()
        if ligne.endswith(("Admis", "Ajourné"))
    ]
    colonnes = {max(ligne.rfind("Admis"), ligne.rfind("Ajourné")) for ligne in lignes}
    assert len(colonnes) == 1, colonnes


def test_option_json_ecrit_le_classement(tmp_path, capsys):
    fichier = tmp_path / "classement.json"
    main(["donnees/exemple.csv", "--json", str(fichier)])
    donnees = json.loads(fichier.read_text(encoding="utf-8"))
    assert len(donnees) == 6
    assert donnees[0] == {"rang": 1, "nom": "Carine", "moyenne": 17.0, "mention": "Très bien"}
    assert f"Classement exporté dans {fichier}" in capsys.readouterr().out
