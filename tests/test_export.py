import json

from gestion_notes.export import exporter_csv, exporter_json


def test_export(tmp_path):
    fichier = tmp_path / "classement.csv"
    exporter_csv([(1, "Carine", 17.0), (2, "Abena", 13.0)], fichier)
    lignes = fichier.read_text(encoding="utf-8").splitlines()
    assert lignes[0] == "rang;nom;moyenne;mention"
    assert lignes[1] == "1;Carine;17.00;Très bien"


def test_export_json(tmp_path):
    fichier = tmp_path / "classement.json"
    exporter_json([(1, "Carine", 17.0), (2, "Abena", 13.0)], fichier)
    donnees = json.loads(fichier.read_text(encoding="utf-8"))
    assert len(donnees) == 2
    assert donnees[0] == {"rang": 1, "nom": "Carine", "moyenne": 17.0, "mention": "Très bien"}
