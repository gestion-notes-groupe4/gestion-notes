"""Tests des notes de release : seulement la partie établie par du code (sans modèle)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "outils"))

from notes_release import (  # noqa: E402
    classer,
    construire_prompt,
    main,
    probleme_introduction,
    pull_requests,
    rendre,
    rendre_introduction,
)

SUJETS = [
    "feat(cli): ajoute l'option --tri",
    "fix(classement): ordre des ex aequo",
    "docs(readme): lien du site",
    "test(notes): mention Excellent",
    "ci(release): publier à chaque tag",
    "chore: licence MIT",
    "feat!: nouveau format de fichier",
    "Ajout rapide sans type",
    "",
]

FUSIONS = [
    "Merge pull request #32 from gestion-notes-groupe4/fix/2-ex-aequo",
    "Merge remote-tracking branch 'origin/develop' into release/1.0.0",
    "Merge pull request #17 from gestion-notes-groupe4/feature/7-export-json",
    "Merge pull request #32 from gestion-notes-groupe4/fix/2-ex-aequo",
]


def test_classe_par_type_conventional_commits():
    rangement = classer(SUJETS)
    assert list(rangement) == [
        "Nouveautés", "Corrections", "Documentation", "Maintenance", "Autres changements",
    ]
    assert rangement["Nouveautés"] == ["ajoute l'option --tri (cli)", "nouveau format de fichier"]
    assert rangement["Corrections"] == ["ordre des ex aequo (classement)"]
    assert rangement["Maintenance"] == [
        "mention Excellent (notes)", "publier à chaque tag (release)", "licence MIT",
    ]
    assert rangement["Autres changements"] == ["Ajout rapide sans type"]


def test_sections_vides_omises():
    assert list(classer(["fix: une correction"])) == ["Corrections"]


def test_extrait_les_pr_des_fusions_sans_doublon():
    assert pull_requests(FUSIONS) == [(17, "feature/7-export-json"), (32, "fix/2-ex-aequo")]


def test_introduction_acceptee():
    texte = "Le classement est plus juste. Une nouvelle option permet de trier par nom."
    assert probleme_introduction(texte, "v1.1.0") is None


def test_rejette_une_version_inventee():
    texte = "La version v2.0.0 ajoute le tri par nom."
    assert "inventé" in probleme_introduction(texte, "v1.1.0")
    assert "inventé" in probleme_introduction("Passage en 1.2 du format.", "v1.1.0")


def test_rejette_un_texte_a_trous():
    assert "trous" in probleme_introduction("La version X corrige le tri.", "v1.1.0")


def test_accepte_la_version_du_tag():
    assert probleme_introduction("La version v1.1.0 ajoute le tri.", "v1.1.0") is None


def test_rejette_marqueurs_longueur_et_vide():
    assert probleme_introduction("Voir `notes.py`.", "v1.0.0")
    assert probleme_introduction("<b>Nouveau</b> tri.", "v1.0.0")
    assert probleme_introduction("Une phrase. " * 60, "v1.0.0")
    assert probleme_introduction("Un. Deux. Trois. Quatre.", "v1.0.0")
    assert probleme_introduction("   ", "v1.0.0")
    assert probleme_introduction(None, "v1.0.0")


def test_prompt_sans_maintenance_ni_tag():
    prompt = construire_prompt(classer(SUJETS))
    assert "ajoute l'option --tri" in prompt
    assert "licence MIT" not in prompt
    assert "lien du site" not in prompt
    assert "v1." not in prompt


def test_rendu_sans_ia():
    texte = rendre("v1.1.0", "v1.0.0", classer(SUJETS), pull_requests(FUSIONS))
    assert "modèle local" not in texte
    assert texte.index("### Nouveautés") < texte.index("### Corrections")
    assert "- #17 (feature/7-export-json)" in texte
    assert "depuis v1.0.0 jusqu'à v1.1.0" in texte


def test_rendu_avec_introduction_marquee():
    texte = rendre("v1.0.0", None, classer(SUJETS), [], "Le tri par nom arrive.")
    assert texte.startswith("### Ce que change cette version pour l'utilisateur")
    assert "rédigée par un modèle local" in texte
    assert "relue par l'équipe" in texte
    assert "depuis le début du projet" in texte


def test_bloc_introduction_seul():
    bloc = rendre_introduction("  Le tri par nom arrive.  ")
    assert bloc.startswith("### Ce que change cette version pour l'utilisateur\n\n")
    assert "\nLe tri par nom arrive.\n" in bloc
    assert bloc.endswith("relue par l'équipe._\n")


def test_introduction_seule_sans_ia_ne_produit_rien(capsysbinary):
    # Intervalle vide (HEAD..HEAD) : fonctionne aussi dans un clone superficiel.
    assert main(["--tag", "HEAD", "--precedent", "HEAD", "--sans-ia", "--introduction-seule"]) == 0
    assert capsysbinary.readouterr().out == b""
