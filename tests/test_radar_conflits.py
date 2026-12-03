import importlib.util
from pathlib import Path

CHEMIN = Path(__file__).resolve().parent.parent / "outils" / "radar_conflits.py"
spec = importlib.util.spec_from_file_location("radar_conflits", CHEMIN)
radar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(radar)

# Extraits réels (en-têtes seulement) des PR #28 et #30, qui touchaient toutes deux
# le début de gestion_notes/notes.py.
DIFF_28 = """\
diff --git a/gestion_notes/notes.py b/gestion_notes/notes.py
index 1111111..2222222 100644
--- a/gestion_notes/notes.py
+++ b/gestion_notes/notes.py
@@ -1,9 +1,17 @@
 l1
 l2
 l3
-l4
+n4
+n5
+n6
+n7
+n8
+n9
+n10
+n11
+n12
 l5
 l6
 l7
 l8
 l9
diff --git a/tests/test_notes.py b/tests/test_notes.py
--- a/tests/test_notes.py
+++ b/tests/test_notes.py
@@ -1,3 +1,4 @@
 t1
+t
 t2
 t3
@@ -5,6 +6,6 @@ def test_moyenne_simple():
 t5
 t6
 t7
-t8
+n8
 t9
 t10
"""

DIFF_30 = """\
diff --git a/gestion_notes/notes.py b/gestion_notes/notes.py
--- a/gestion_notes/notes.py
+++ b/gestion_notes/notes.py
@@ -2,7 +2,8 @@
 l2
 l3
 l4
-l5
+n5
+n6
 l6
 l7
 l8
diff --git a/tests/test_notes.py b/tests/test_notes.py
--- a/tests/test_notes.py
+++ b/tests/test_notes.py
@@ -36,3 +36,4 @@ def test_mentions():
 t36
 t37
 t38
+t39
"""


def test_plage_base():
    assert radar.plage_base(10, 16) == (10, 25)
    assert radar.plage_base(7, 1) == (7, 7)
    # Ajout pur : un point à l'endroit de l'insertion ; fichier créé : ligne 1.
    assert radar.plage_base(12, 0) == (12, 12)
    assert radar.plage_base(0, 0) == (1, 1)


def test_fusionner():
    assert radar.fusionner([(5, 9), (1, 3), (4, 4), (20, 22), (21, 30)]) == [(1, 9), (20, 30)]
    assert radar.fusionner([]) == []


def test_plages_par_fichier_pr_28():
    assert radar.plages_par_fichier(DIFF_28) == {
        "gestion_notes/notes.py": [(1, 9)],
        "tests/test_notes.py": [(1, 3), (5, 10)],
    }


def test_entete_sans_nombre():
    diff = "--- a/f.py\n+++ b/f.py\n@@ -3 +3 @@\n-a\n+b\n"
    assert radar.plages_par_fichier(diff) == {"f.py": [(3, 3)]}


def test_ligne_supprimee_qui_ressemble_a_un_entete():
    # « --- x » supprimé dans un bloc : ce n'est pas un nouvel en-tête de fichier.
    diff = (
        "--- a/f.md\n+++ b/f.md\n@@ -1,2 +1,1 @@\n--- x\n y\n"
        "--- a/g.py\n+++ b/g.py\n@@ -8,1 +8,1 @@\n-a\n+b\n"
    )
    assert radar.plages_par_fichier(diff) == {"f.md": [(1, 2)], "g.py": [(8, 8)]}


def test_fichier_cree_et_supprime():
    diff = (
        "diff --git a/neuf.py b/neuf.py\nnew file mode 100644\n"
        "--- /dev/null\n+++ b/neuf.py\n@@ -0,0 +1,2 @@\n+a\n+b\n"
        "diff --git a/vieux.py b/vieux.py\ndeleted file mode 100644\n"
        "--- a/vieux.py\n+++ /dev/null\n@@ -1,2 +0,0 @@\n-a\n-b\n"
    )
    assert radar.plages_par_fichier(diff) == {"neuf.py": [(1, 1)], "vieux.py": [(1, 2)]}


def test_sans_newline_final():
    diff = (
        "--- a/f.py\n+++ b/f.py\n@@ -1,1 +1,1 @@\n-a\n\\ No newline at end of file\n+b\n"
        "\\ No newline at end of file\n--- a/g.py\n+++ b/g.py\n@@ -4,1 +4,1 @@\n-a\n+b\n"
    )
    assert radar.plages_par_fichier(diff) == {"f.py": [(1, 1)], "g.py": [(4, 4)]}


def test_chevauchements_cas_reel_28_30():
    p28 = radar.plages_par_fichier(DIFF_28)
    p30 = radar.plages_par_fichier(DIFF_30)
    assert radar.chevauchements(p30, p28) == [("gestion_notes/notes.py", (1, 9), (2, 8))]


def test_pas_de_chevauchement():
    a = {"f.py": [(1, 5)], "g.py": [(1, 2)]}
    b = {"f.py": [(6, 9)], "h.py": [(1, 2)]}
    assert radar.chevauchements(a, b) == []


def test_analyser_ignore_la_pr_elle_meme():
    trouves = radar.analyser(30, DIFF_30, {28: DIFF_28, 30: DIFF_30, 31: "--- a/x\n"})
    assert list(trouves) == [28]


def test_rediger_alerte():
    texte = radar.rediger(30, {28: [("gestion_notes/notes.py", (10, 25), (12, 20))]})
    assert texte.startswith(radar.MARQUEUR)
    assert "⚠️ #28 modifie aussi `gestion_notes/notes.py` lignes 10–25" in texte
    assert "(cette PR : lignes 12–20)" in texte
    assert "rebaser l'autre sur develop" in texte


def test_rediger_plus_de_chevauchement_et_conflit():
    assert "Plus de chevauchement" in radar.rediger(30, {})
    texte = radar.rediger(30, {}, conflictuel=True, base="main")
    assert "conflit" in texte and "Plus de chevauchement" not in texte


def test_main(tmp_path, capsys):
    (tmp_path / "autres").mkdir()
    (tmp_path / "autres" / "28.diff").write_text(DIFF_28, encoding="utf-8")
    (tmp_path / "cette.diff").write_text(DIFF_30, encoding="utf-8")
    sortie = tmp_path / "avis.md"
    args = ["--pr", "30", "--diff", str(tmp_path / "cette.diff"),
            "--autres", str(tmp_path / "autres"), "--sortie", str(sortie)]
    assert radar.main(args) == 0
    assert capsys.readouterr().out.strip() == "alerte"
    assert "#28" in sortie.read_text(encoding="utf-8")

    (tmp_path / "autres" / "28.diff").write_text("", encoding="utf-8")
    radar.main(args)
    assert capsys.readouterr().out.strip() == "rien"
