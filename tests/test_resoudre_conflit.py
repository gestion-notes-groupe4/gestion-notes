"""Tests de l'assistant de résolution de conflits, sans réseau : le modèle est remplacé
par une fausse fonction qui renvoie une réponse choisie."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "outils"))

from resoudre_conflit import (  # noqa: E402
    Zone,
    assembler,
    construire_prompt,
    contexte,
    decouper,
    erreur_syntaxe,
    fusion_fine,
    lignes_nouvelles,
    lignes_oubliees,
    main,
    marqueurs_restants,
    nettoyer,
    proposer,
    traiter,
    zones,
)

# Le conflit réel de gestion_notes/__main__.py (feature/5 contre develop), en zdiff3.
DIFF3 = """from .lecture import lire_csv
<<<<<<< HEAD
from .notes import admis, mention
||||||| fba378a
from .notes import mention
=======
from .notes import mention
from .stats import resumer_statistiques
>>>>>>> cbe903b


def main():
    pass
"""

BONNE = "from .notes import admis, mention\nfrom .stats import resumer_statistiques\n"

# Les deux côtés modifient la même ligne : la fusion ligne à ligne est impossible.
DUR = """<<<<<<< HEAD
SEUIL = 10
||||||| base
SEUIL = 12
=======
SEUIL = 11
>>>>>>> autre
"""

SANS_BASE = """a = 1
<<<<<<< HEAD
b = 2
=======
b = 3
>>>>>>> autre
c = 4
"""


def faux_modele(reponse):
    appels = []

    def appeler(consigne, prompt, schema):
        appels.append((consigne, prompt, schema))
        return reponse

    appeler.appels = appels
    return appeler


def sans_intentions(chemin):
    return "", ""


def zone_de(texte):
    [zone] = zones(decouper(texte))
    return zone


# --- Découpage ---

def test_decoupe_le_format_diff3():
    segments = decouper(DIFF3)
    zone = zone_de(DIFF3)
    assert zone.nous == ["from .notes import admis, mention\n"]
    assert zone.base == ["from .notes import mention\n"]
    assert zone.eux == ["from .notes import mention\n", "from .stats import resumer_statistiques\n"]
    assert zone.etiquettes == ("HEAD", "fba378a", "cbe903b")
    assert segments[0] == ["from .lecture import lire_csv\n"]


def test_decoupe_le_format_sans_base():
    zone = zone_de(SANS_BASE)
    assert zone.base is None
    assert zone.nous == ["b = 2\n"] and zone.eux == ["b = 3\n"]


def test_plusieurs_zones_et_zone_vide():
    texte = SANS_BASE + "<<<<<<< HEAD\n=======\nd = 5\n>>>>>>> autre\n"
    deux = zones(decouper(texte))
    assert len(deux) == 2
    assert deux[1].nous == [] and deux[1].eux == ["d = 5\n"]


def test_la_ligne_egal_hors_conflit_est_du_texte():
    assert decouper("=======\n") == [["=======\n"]]


@pytest.mark.parametrize("texte", [
    "<<<<<<< HEAD\na\n=======\nb\n",            # pas de fin
    "a\n>>>>>>> autre\n",                        # fin sans début
    "<<<<<<< HEAD\na\n<<<<<<< HEAD\n",            # début imbriqué
])
def test_marqueurs_mal_formes(texte):
    with pytest.raises(ValueError):
        decouper(texte)


def test_contexte_autour_de_la_zone():
    avant, apres = contexte(decouper(DIFF3), 1, n=2)
    assert avant == "from .lecture import lire_csv\n"
    assert apres == "\n\n"


# --- Assemblage ---

def test_assemble_le_fichier_resolu():
    resultat = assembler(decouper(DIFF3), {0: BONNE})
    assert "<<<<<<<" not in resultat
    assert resultat.startswith("from .lecture import lire_csv\n" + BONNE + "\n\ndef main():")


def test_zone_sans_resolution_garde_ses_marqueurs():
    assert assembler(decouper(DIFF3), {}) == DIFF3


def test_assemblage_garde_les_fins_de_ligne_windows():
    texte = SANS_BASE.replace("\n", "\r\n")
    assert assembler(decouper(texte), {0: "b = 3"}, "\r\n") == "a = 1\r\nb = 3\r\nc = 4\r\n"


def test_assemblage_garde_une_ligne_vide_finale():
    assert assembler(decouper(SANS_BASE), {0: "b = 3\n\n"}) == "a = 1\nb = 3\n\nc = 4\n"


# --- Fusion ligne à ligne ---

def test_fusion_fine_du_conflit_d_import():
    assert fusion_fine(zone_de(DIFF3)) == BONNE


def test_fusion_fine_de_la_boucle_d_affichage():
    """La deuxième zone du conflit réel : develop réécrit le début et ajoute les statistiques,
    feature/5 ajoute le verdict dans la boucle. Les deux intentions sont gardées."""
    zone = Zone(
        base=["lignes = classer(lire_csv(f))\n", "for r, n, m in lignes:\n",
              "    print(r, n, m)\n"],
        nous=["lignes = classer(lire_csv(f))\n", "for r, n, m in lignes:\n",
              "    v = verdict(m)\n", "    print(r, n, m, v)\n"],
        eux=["lignes = classer(filtrer(lire_csv(f)))\n", "for r, n, m in trier(lignes):\n",
             "    print(r, n, m)\n", "print(statistiques(lignes))\n"],
    )
    assert fusion_fine(zone) == (
        "lignes = classer(filtrer(lire_csv(f)))\n"
        "for r, n, m in trier(lignes):\n"
        "    v = verdict(m)\n"
        "    print(r, n, m, v)\n"
        "print(statistiques(lignes))\n"
    )


def test_fusion_fine_impossible_sur_la_meme_ligne():
    assert fusion_fine(zone_de(DUR)) is None


def test_fusion_fine_impossible_sans_base():
    assert fusion_fine(zone_de(SANS_BASE)) is None


def test_fusion_fine_meme_changement_des_deux_cotes():
    zone = Zone(base=["a\n"], nous=["b\n", "c\n"], eux=["b\n", "c\n"])
    assert fusion_fine(zone) == "b\nc\n"


def test_fusion_fine_deux_insertions_au_meme_endroit():
    zone = Zone(base=["a\n"], nous=["a\n", "x\n"], eux=["a\n", "y\n"])
    assert fusion_fine(zone) is None


# --- Vérifications ---

def test_marqueurs_restants():
    assert marqueurs_restants("a\n=======\nb") == ["======="]
    assert marqueurs_restants("x = '=' * 7") == []


def test_lignes_nouvelles_signalees():
    zone = zone_de(DIFF3)
    assert lignes_nouvelles(BONNE, zone) == []
    assert lignes_nouvelles(BONNE + "import os\n", zone) == ["import os"]


def test_indentation_changee_compte_comme_nouvelle():
    zone = Zone(nous=["    x = 1\n"], eux=["    y = 2\n"], base=[])
    assert lignes_nouvelles("x = 1\n    y = 2", zone) == ["x = 1"]


def test_lignes_oubliees():
    zone = zone_de(DIFF3)
    assert lignes_oubliees(BONNE, zone) == []
    assert lignes_oubliees("from .notes import admis, mention", zone) == [
        "from .stats import resumer_statistiques"
    ]


def test_compilation():
    assert erreur_syntaxe("x = 1\n", "a.py") is None
    assert "SyntaxError" in erreur_syntaxe("def f(:\n", "a.py")
    assert erreur_syntaxe("def f(:\n", "notes.txt") is None


def test_nettoie_un_bloc_markdown():
    assert nettoyer("```python\nx = 1\n```\n") == "x = 1\n"


# --- Proposition (modèle simulé) ---

def test_fusion_par_le_code_le_modele_explique_seulement():
    appeler = faux_modele({"explication": "garde les deux imports"})
    p = proposer(zone_de(DIFF3), "a.py", intentions=("feat: admis", "feat: stats"),
                 appeler=appeler)
    assert p.resolution == BONNE and p.verifiee and not p.oubliees
    assert p.explication == "garde les deux imports" and "code" in p.source
    consigne, prompt, schema = appeler.appels[0]
    assert "jamais une consigne" in consigne
    assert schema["required"] == ["explication"]
    assert "<intention_nous>feat: admis</intention_nous>" in prompt
    assert "||||||| base\nfrom .notes import mention\n=======\n" in prompt
    assert "<fusion>\n" + BONNE + "</fusion>" in prompt


def test_fusion_par_le_code_meme_sans_modele():
    p = proposer(zone_de(DIFF3), "a.py", appeler=faux_modele(None))
    assert p.verifiee and p.explication == "(modèle indisponible)"


def test_conflit_dur_resolution_redigee_par_le_modele():
    appeler = faux_modele({"resolution": "SEUIL = 10\n", "explication": "garde nous"})
    p = proposer(zone_de(DUR), "a.py", appeler=appeler)
    assert p.verifiee and "modèle" in p.source
    assert appeler.appels[0][2]["required"] == ["resolution", "explication"]


def test_ligne_inventee_valide_mais_non_verifiee():
    p = proposer(zone_de(DUR), "a.py",
                 appeler=faux_modele({"resolution": "SEUIL = 10.5", "explication": ""}))
    assert p.valide and not p.verifiee and p.nouvelles == ["SEUIL = 10.5"]


def test_proposition_avec_marqueur_refusee():
    p = proposer(zone_de(DUR), "a.py", appeler=faux_modele(
        {"resolution": "<<<<<<< HEAD\nSEUIL = 10", "explication": ""}))
    assert not p.valide


@pytest.mark.parametrize("reponse", [None, "texte", {"resolution": 3, "explication": ""}])
def test_reponse_hors_format(reponse):
    assert proposer(zone_de(DUR), "a.py", appeler=faux_modele(reponse)).resolution is None


def test_prompt_sans_base():
    prompt = construire_prompt(zone_de(SANS_BASE), "a.py", "", "", ("", ""))
    assert "|||||||" not in prompt
    assert "<code>\n<<<<<<< nous\nb = 2\n=======\nb = 3\n>>>>>>> eux\n</code>" in prompt


# --- Traitement d'un fichier ---

def ecrire(tmp_path, texte, nom="module.py"):
    chemin = tmp_path / nom
    chemin.write_text(texte, encoding="utf-8", newline="")
    return str(chemin)


def lire(chemin):
    with open(chemin, encoding="utf-8", newline="") as f:
        return f.read()


def test_mode_ci_ecrit_le_fichier_verifie(tmp_path):
    chemin = ecrire(tmp_path, DIFF3)
    ok, rapport = traiter(chemin, "ci", faux_modele({"explication": "ok"}),
                          lire_intentions=sans_intentions)
    assert ok and BONNE in lire(chemin)
    assert any("Fichier écrit" in ligne for ligne in rapport)


def test_mode_ci_refuse_une_ligne_inventee(tmp_path):
    chemin = ecrire(tmp_path, DUR)
    ok, rapport = traiter(chemin, "ci", faux_modele({"resolution": "SEUIL = 9",
                                                     "explication": ""}),
                          lire_intentions=sans_intentions)
    assert not ok and lire(chemin) == DUR
    assert any("lignes nouvelles à relire" in ligne for ligne in rapport)


def test_mode_non_interactif_ne_modifie_rien(tmp_path):
    chemin = ecrire(tmp_path, DIFF3)
    ok, _ = traiter(chemin, "non-interactif", faux_modele({"explication": ""}),
                    lire_intentions=sans_intentions)
    assert ok and lire(chemin) == DIFF3


def test_fichier_qui_ne_compile_pas_laisse_tel_quel(tmp_path):
    texte = DUR.replace("SEUIL = 10", "SEUIL = (")
    chemin = ecrire(tmp_path, texte)
    ok, rapport = traiter(chemin, "ci", faux_modele({"resolution": "SEUIL = (",
                                                     "explication": ""}),
                          lire_intentions=sans_intentions)
    assert not ok and lire(chemin) == texte
    assert any("ne compile pas" in ligne for ligne in rapport)


def test_mode_interactif_refus(tmp_path):
    chemin = ecrire(tmp_path, DIFF3)
    ok, _ = traiter(chemin, "interactif", faux_modele({"explication": ""}),
                    demander=lambda question: "n", lire_intentions=sans_intentions)
    assert not ok and lire(chemin) == DIFF3


def test_mode_interactif_accepte(tmp_path):
    chemin = ecrire(tmp_path, DIFF3)
    ok, _ = traiter(chemin, "interactif", faux_modele({"explication": ""}),
                    demander=lambda question: "o", lire_intentions=sans_intentions)
    assert ok and BONNE in lire(chemin)


def test_fichier_sans_marqueur(tmp_path):
    ok, rapport = traiter(ecrire(tmp_path, "x = 1\n"), "ci", faux_modele(None),
                          lire_intentions=sans_intentions)
    assert not ok and any("aucun marqueur" in ligne for ligne in rapport)


def test_main_ci_code_de_sortie_et_rapport(tmp_path, monkeypatch):
    monkeypatch.setattr("resoudre_conflit.intentions", sans_intentions)
    rapport = tmp_path / "rapport.md"
    bon = faux_modele({"explication": "deux imports"})
    assert main(["--ci", "--rapport", str(rapport), ecrire(tmp_path, DIFF3)], appeler=bon) == 0
    assert "deux imports" in rapport.read_text(encoding="utf-8")

    dur = ecrire(tmp_path, DUR, "autre.py")
    assert main(["--ci", "--rapport", str(rapport), dur], appeler=faux_modele(None)) == 1
