import importlib.util
from pathlib import Path

import pytest

CHEMIN = Path(__file__).resolve().parent.parent / "outils" / "verifier_message.py"
spec = importlib.util.spec_from_file_location("verifier_message", CHEMIN)
verifier_message = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier_message)


@pytest.mark.parametrize(
    "sujet",
    [
        "feat(notes): moyenne pondérée",
        "fix(classement): ordre alphabétique des ex aequo",
        "docs: installation sous Windows",
        "feat!: nouveau format de fichier",
        "chore(release): version 1.0.0",
        "Merge pull request #3 from groupe4/feature/3-ponderee",
        "fixup! feat(notes): moyenne pondérée",
    ],
)
def test_sujets_valides(sujet):
    assert verifier_message.erreur(sujet) is None


@pytest.mark.parametrize(
    "sujet",
    [
        "",
        "wip",
        "correction typo",
        "Feat: majuscule au type",
        "feat:sans espace",
        "feat(notes) description sans deux-points",
        "feat(Notes): portée en majuscule",
        "machin(notes): type inconnu",
        "feat: " + "x" * 80,
    ],
)
def test_sujets_invalides(sujet):
    assert verifier_message.erreur(sujet) is not None


def test_premiere_ligne_ignore_les_commentaires():
    message = "\n# Please enter the commit message\nfeat(notes): moyenne\n\ncorps"
    assert verifier_message.premiere_ligne(message) == "feat(notes): moyenne"


def test_fichier_valide_et_invalide(tmp_path):
    bon = tmp_path / "bon.txt"
    bon.write_text("feat(notes): moyenne pondérée\n", encoding="utf-8")
    mauvais = tmp_path / "mauvais.txt"
    mauvais.write_text("wip\n", encoding="utf-8")
    assert verifier_message.main([str(bon)]) == 0
    assert verifier_message.main([str(mauvais)]) == 1
