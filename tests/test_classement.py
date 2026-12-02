from gestion_notes.classement import classer


def test_premier():
    etudiants = {"Abena": [12, 14], "Carine": [16, 18], "Daouda": [9, 8]}
    assert classer(etudiants)[0] == (1, "Carine", 17)


def test_dernier():
    etudiants = {"Abena": [12, 14], "Carine": [16, 18], "Daouda": [9, 8]}
    assert classer(etudiants)[-1][1] == "Daouda"


def test_ex_aequo_par_ordre_alphabetique():
    etudiants = {"Bella": [14, 12, 13], "Abena": [12, 14, 13], "Carine": [17, 17, 17]}
    noms = [nom for _, nom, _ in classer(etudiants)]
    assert noms == ["Carine", "Abena", "Bella"]
