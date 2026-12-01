from gestion_notes.classement import classer


def test_ex_aequo_classes_par_ordre_alphabetique():
    # Abena et Bella ont toutes deux 13 de moyenne
    etudiants = {"Bella": [13, 13], "Abena": [12, 14]}
    classement = classer(etudiants)
    noms = [nom for _, nom, _ in classement]
    assert noms == ["Abena", "Bella"]
