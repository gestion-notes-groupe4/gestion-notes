import pytest

from gestion_notes.stats import ecart, mediane, moyenne, resumer_statistiques, taux_reussite


def test_ecart():
    assert ecart([8, 12, 17]) == 9


def test_mediane():
    assert mediane([12, 8, 17]) == 12
    assert mediane([8, 10, 12, 14]) == 11


def test_moyenne():
    assert moyenne([10.0, 14.0, 18.0]) == 14.0
    with pytest.raises(ValueError):
        moyenne([])


def test_taux_reussite():
    assert taux_reussite([8.0, 10.0, 15.0, 12.0]) == 75.0
    assert taux_reussite([8.0, 9.0]) == 0.0
    with pytest.raises(ValueError):
        taux_reussite([])


def test_resumer_statistiques():
    resume = resumer_statistiques([8.0, 12.0, 16.0])
    assert resume["moyenne"] == 12.0
    assert resume["mediane"] == 12.0
    assert resume["ecart"] == 8.0
    assert resume["taux_reussite"] == pytest.approx(66.666666, rel=1e-4)
