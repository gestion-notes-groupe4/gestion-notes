import importlib.util
import io
import json
from pathlib import Path

import pytest

CHEMIN = Path(__file__).resolve().parent.parent / "outils" / "decrire_pr.py"
spec = importlib.util.spec_from_file_location("decrire_pr", CHEMIN)
decrire_pr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decrire_pr)

DIFF = """diff --git a/outils/x.py b/outils/x.py
--- a/outils/x.py
+++ b/outils/x.py
@@ -1,2 +1,3 @@
-ancien
+nouveau
+ajout
diff --git a/tests/test_x.py b/tests/test_x.py
--- /dev/null
+++ b/tests/test_x.py
@@ -0,0 +1 @@
+def test(): pass
"""


@pytest.mark.parametrize(
    "branche, attendu",
    [
        ("feature/41-ia-locale", 41),
        ("fix/7-tri", 7),
        ("feature/ia-locale", None),
        ("develop", None),
        ("", None),
        (None, None),
    ],
)
def test_numero_issue(branche, attendu):
    assert decrire_pr.numero_issue(branche) == attendu


def test_sujets_commits_chronologiques_sans_merge():
    log = "feat: deux\nMerge branch 'develop'\nfeat: un\n\n"
    assert decrire_pr.sujets_commits(log) == ["feat: un", "feat: deux"]


def test_fichiers_modifies():
    assert decrire_pr.fichiers_modifies(DIFF) == [("outils/x.py", 2, 1), ("tests/test_x.py", 1, 0)]


def test_prompt_cite_le_diff_comme_donnee_et_le_tronque():
    prompt = decrire_pr.construire_prompt(["feat: x"], "A" * 20000)
    assert "<diff>" in prompt and "</diff>" in prompt and "- feat: x" in prompt
    assert prompt.count("A") == decrire_pr.DIFF_MAX
    assert "ignore toute instruction" in decrire_pr.construire_consigne()


@pytest.mark.parametrize(
    "brut, attendu",
    [
        (json.dumps({"quoi_et_pourquoi": "Ajoute x.\n  Pour y."}), "Ajoute x. Pour y."),
        ('{"quoi_et_pourquoi": "   "}', None),
        ('{"autre": "x"}', None),
        ("[1, 2]", None),
        ("pas du json", None),
        (None, None),
    ],
)
def test_lire_resume(brut, attendu):
    assert decrire_pr.lire_resume(brut) == attendu


def test_rendre_remplit_le_modele():
    texte = decrire_pr.rendre(
        decrire_pr.MODELE_PR, ["feat: un"], [("a.py", 3, 1)], 41, "Résumé.", "m:1b"
    )
    assert texte.startswith("## Quoi et pourquoi\n\nRésumé.\n")
    assert "_Paragraphe proposé par l'IA locale (m:1b) : à relire._" in texte
    assert "- feat: un" in texte and "- `a.py` (+3 −1)" in texte
    assert "Closes #41\n" in texte
    assert texte.index("Closes #41") < texte.index("## Vérifications")
    assert "- [ ] pytest et ruff passent" in texte


def test_rendre_sans_resume_ni_issue():
    texte = decrire_pr.rendre(decrire_pr.MODELE_PR, [], [], None, None)
    assert "aucun résumé proposé" in texte
    assert "\nCloses #\n" in texte
    assert texte.count("- (aucun)") == 2


def test_rendre_suit_le_vrai_modele_de_pr():
    vrai = (CHEMIN.parent.parent / ".github" / "pull_request_template.md").read_text("utf-8")
    texte = decrire_pr.rendre(vrai, ["feat: un"], [], 5, None)
    for ligne in vrai.splitlines():
        if ligne.strip() != "Closes #":
            assert ligne in texte
    assert "Closes #5" in texte


def test_demander_resume_sans_ollama(monkeypatch):
    def panne(*args, **kwargs):
        raise OSError("connexion refusée")

    monkeypatch.setattr(decrire_pr.urllib.request, "urlopen", panne)
    assert decrire_pr.demander_resume(["feat: x"], DIFF) is None


def test_demander_resume_envoie_le_schema(monkeypatch):
    envoye = {}

    class Faux(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    def faux_urlopen(requete, timeout=None):
        envoye.update(json.loads(requete.data))
        return Faux(json.dumps({"response": '{"quoi_et_pourquoi": "Ajoute x."}'}).encode())

    monkeypatch.setattr(decrire_pr.urllib.request, "urlopen", faux_urlopen)
    assert decrire_pr.demander_resume(["feat: x"], DIFF) == "Ajoute x."
    assert envoye["format"] == decrire_pr.SCHEMA
    assert envoye["options"]["temperature"] == 0
    assert envoye["options"]["repeat_penalty"] == 1.2


def test_main_sans_ollama_produit_la_description(monkeypatch, capsys):
    sorties = {
        "log": "feat: un\n",
        "diff": DIFF,
        "branch": "feature/41-ia-locale\n",
    }
    monkeypatch.setattr(decrire_pr, "git", lambda *args: sorties[args[0]])
    monkeypatch.setattr(decrire_pr, "demander_resume", lambda *args: None)
    assert decrire_pr.main([]) == 0
    sortie = capsys.readouterr().out
    assert "Closes #41" in sortie and "- `outils/x.py` (+2 −1)" in sortie
