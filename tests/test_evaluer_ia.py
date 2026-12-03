import importlib.util
import sys
from pathlib import Path

import pytest

OUTILS = Path(__file__).resolve().parent.parent / "outils"
sys.path.insert(0, str(OUTILS))
spec = importlib.util.spec_from_file_location("evaluer_ia", OUTILS / "evaluer_ia.py")
evaluer_ia = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluer_ia)


def resultat(suggestion, essais, duree=1.0, erreur=None):
    return {"suggestion": suggestion, "essais": essais, "duree": duree, "erreur": erreur}


def test_lire_log():
    texte = "abc123\tfeat(ia): x\ndef456\tfix: tab\tdans le sujet\n\nligne sans tabulation\n"
    assert evaluer_ia.lire_log(texte) == [
        ("abc123", "feat(ia): x"),
        ("def456", "fix: tab\tdans le sujet"),
    ]


def test_evaluer_un_valide_au_premier_essai():
    r = evaluer_ia.evaluer_un("+ diff", "m", suggerer=lambda diff, modele: ("feat: x", 1))
    assert r["suggestion"] == "feat: x" and r["essais"] == 1 and r["erreur"] is None
    assert r["duree"] >= 0


def test_evaluer_un_transmet_le_modele():
    vus = []

    def faux(diff, modele):
        vus.append(modele)
        return None, 2

    evaluer_ia.evaluer_un("+ diff", "qwen2.5-coder:3b", suggerer=faux)
    assert vus == ["qwen2.5-coder:3b"]


def test_evaluer_un_compte_les_erreurs_reseau():
    def panne(diff, modele):
        raise TimeoutError("trop lent")

    r = evaluer_ia.evaluer_un("+ diff", "m", suggerer=panne)
    assert r == {**r, "suggestion": None, "essais": 0, "erreur": "TimeoutError"}


def test_synthese():
    chiffres = evaluer_ia.synthese([
        resultat("feat: a", 1, 2.0),
        resultat("feat: b", 2, 4.0),
        resultat(None, 2, 3.0),
        resultat(None, 0, 3.0, "TimeoutError"),
    ])
    assert chiffres["commits"] == 4
    assert chiffres["valides_premier_essai"] == 1
    assert chiffres["valides_apres_reessai"] == 2
    assert chiffres["erreurs"] == 1
    assert chiffres["pct_premier_essai"] == pytest.approx(25)
    assert chiffres["pct_apres_reessai"] == pytest.approx(50)
    assert chiffres["temps_moyen"] == pytest.approx(3.0)


def test_synthese_vide():
    chiffres = evaluer_ia.synthese([])
    assert chiffres["commits"] == 0 and chiffres["pct_premier_essai"] == 0
    assert chiffres["temps_moyen"] == 0


def test_rendre_tableau():
    lignes = [
        ("feat(a): vrai | sujet", resultat("feat: a", 1, 2.0)),
        ("fix: b", resultat(None, 2, 4.0)),
        ("docs: c", resultat(None, 0, 30.0, "TimeoutError")),
    ]
    texte = evaluer_ia.rendre(lignes, evaluer_ia.synthese([r for _, r in lignes]), "m:1b")
    assert "Modèle : `m:1b`, 3 commits" in texte
    assert "| 1 | feat(a): vrai \\| sujet | feat: a | 1 | 2.0 |" in texte
    assert "| 2 | fix: b | (refusée) | 2 | 4.0 |" in texte
    assert "(erreur : TimeoutError)" in texte
    assert "| Valides au premier essai | 1/3 (33 %) |" in texte
    assert "| Valides après réessai | 1/3 (33 %) |" in texte
    assert "| Temps moyen par commit | 12.0 s |" in texte


def test_main_ignore_les_commits_sans_diff(monkeypatch, capsys):
    sorties = {
        ("log",): "a\tfeat: a\nb\tchore: vide\n",
        ("show", "a"): "diff --git a/x b/x\n+y\n",
        ("show", "b"): "",
    }

    def faux_git(*args):
        return sorties[(args[0], args[-1]) if args[0] == "show" else (args[0],)]

    monkeypatch.setattr(evaluer_ia, "git", faux_git)
    monkeypatch.setattr(evaluer_ia.suggerer_message, "suggerer", lambda d, m: ("feat: a", 1))
    monkeypatch.setattr(evaluer_ia.suggerer_message, "DELAI_REPONSE", 30)
    assert evaluer_ia.main(["--limite", "2"]) == 0
    sortie = capsys.readouterr().out
    assert "1 commits non-merge" in sortie
    assert "| Valides au premier essai | 1/1 (100 %) |" in sortie
