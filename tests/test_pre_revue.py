"""Tests de la pré-revue : seulement la partie établie par du code (sans modèle)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "outils"))

from pre_revue import constats, fichiers_modifies, main, mentions_non_verifiees, rendre  # noqa: E402

DIFF_CODE = """diff --git a/gestion_notes/notes.py b/gestion_notes/notes.py
--- a/gestion_notes/notes.py
+++ b/gestion_notes/notes.py
@@ -1,2 +1,3 @@
-def admis(m):
+def admis(m):
+    breakpoint()
"""

DIFF_TESTE = DIFF_CODE + """diff --git a/tests/test_notes.py b/tests/test_notes.py
--- a/tests/test_notes.py
+++ b/tests/test_notes.py
@@ -1 +1,2 @@
+def test_admis():
"""

TITRE = "feat(notes): seuil d'admission"
CORPS = "Closes #5"


def niveaux(liste):
    return [niveau for niveau, _ in liste]


def test_compte_les_lignes_par_fichier():
    assert fichiers_modifies(DIFF_TESTE) == [
        ("gestion_notes/notes.py", 2, 1),
        ("tests/test_notes.py", 1, 0),
    ]


def test_code_sans_test_est_signale():
    textes = " ".join(t for _, t in constats(DIFF_CODE, TITRE, CORPS))
    assert "aucun test" in textes


def test_code_avec_test_n_est_pas_signale():
    textes = " ".join(t for _, t in constats(DIFF_TESTE, TITRE, CORPS))
    assert "aucun test" not in textes


def test_trace_de_debogage_signalee():
    textes = " ".join(t for _, t in constats(DIFF_TESTE, TITRE, CORPS))
    assert "débogage" in textes


def test_titre_invalide_et_issue_absente():
    textes = " ".join(t for _, t in constats(DIFF_TESTE, "Ajout du seuil", ""))
    assert "Conventional Commits" in textes
    assert "Closes #n" in textes


def test_secret_bloquant():
    # L'en-tête est construit en morceaux pour que notre hook pre-commit ne refuse pas ce test.
    tirets = "-" * 5
    diff = f"diff --git a/cle.pem b/cle.pem\n+{tirets}BEGIN RSA PRIVATE KEY{tirets}\n"
    assert "bloquant" in niveaux(constats(diff, TITRE, CORPS))


def test_tout_va_bien():
    diff = "diff --git a/README.md b/README.md\n+Une ligne\n"
    assert niveaux(constats(diff, "docs: complète le README", CORPS)) == ["ok"]


def test_detecte_les_noms_inventes_par_le_modele():
    texte = "Ajoute `admis` et modifie `calculer_seuil`."
    assert mentions_non_verifiees(texte, DIFF_CODE) == ["calculer_seuil"]


def test_rendu_sans_modele():
    liste = constats(DIFF_TESTE, TITRE, CORPS)
    texte = rendre(fichiers_modifies(DIFF_TESTE), liste, None, DIFF_TESTE)
    assert texte.startswith("<!-- pre-revue-ia -->")
    assert "Modèle indisponible" in texte


def test_rendu_signale_les_inventions():
    resume = {"resume": "Modifie `admis`.", "points_a_verifier": ["Vérifier `seuil_magique`"]}
    texte = rendre([], [("ok", "rien")], resume, DIFF_CODE)
    assert "`seuil_magique`" in texte.split("possibles inventions")[1]


def test_main_sans_ia(tmp_path, capsysbinary):
    fichier = tmp_path / "diff.txt"
    fichier.write_text(DIFF_TESTE, encoding="utf-8")
    assert main(["--diff", str(fichier), "--titre", TITRE, "--sans-ia"]) == 0
    assert "Pré-revue automatique" in capsysbinary.readouterr().out.decode("utf-8")


def test_debogage_dans_un_test_n_est_pas_signale():
    diff = "diff --git a/tests/test_x.py b/tests/test_x.py\n+    breakpoint()\n"
    textes = " ".join(t for _, t in constats(diff, TITRE, CORPS))
    assert "débogage" not in textes
