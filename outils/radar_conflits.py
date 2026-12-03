"""Radar de conflits : repère les autres PR ouvertes qui touchent les mêmes lignes.

Chaque diff unifié est réduit à ses en-têtes de bloc `@@ -a,b +c,d @@` : on garde la plage
de lignes côté base (lignes a à a+b-1), contexte compris, comme Git qui refuse de fusionner
deux modifications collées l'une à l'autre. Deux PR « se chevauchent » si, dans un même
fichier, une plage de l'une recoupe une plage de l'autre.

Le script ne fait que lire des fichiers texte : le workflow récupère les diffs avec `gh`
et ne lance jamais le code des PR.

Usage (dans le workflow) :
    python3 outils/radar_conflits.py --pr 42 --diff cette.diff --autres autres/ \
        [--conflictuel] --sortie avis.md
`autres/` contient un fichier `<numéro>.diff` par autre PR ouverte vers la même branche.
Le script écrit le commentaire dans --sortie et affiche « alerte » ou « rien ».
"""
import argparse
import re
import sys
from pathlib import Path

MARQUEUR = "<!-- radar-conflits -->"
ENTETE_BLOC = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _chemin(ligne, prefixe):
    """Chemin d'une ligne `--- a/x` ou `+++ b/x` ; None pour /dev/null."""
    chemin = ligne[4:].split("\t")[0].strip()
    if chemin == "/dev/null":
        return None
    if chemin.startswith('"') and chemin.endswith('"'):
        chemin = chemin[1:-1]
    return chemin[2:] if chemin.startswith(prefixe) else chemin


def plage_base(debut, nombre):
    """Plage (début, fin) côté base d'un bloc ; un ajout pur (nombre 0) devient un point."""
    if nombre == 0:
        point = max(debut, 1)
        return (point, point)
    return (debut, debut + nombre - 1)


def fusionner(plages):
    """Trie les plages et fusionne celles qui se recoupent ou se touchent."""
    resultat = []
    for debut, fin in sorted(plages):
        if resultat and debut <= resultat[-1][1] + 1:
            resultat[-1] = (resultat[-1][0], max(resultat[-1][1], fin))
        else:
            resultat.append((debut, fin))
    return resultat


def plages_par_fichier(diff):
    """Lit un diff unifié et renvoie {fichier (côté base): [(début, fin), ...]}.

    Les lignes du corps d'un bloc sont comptées pour ne pas prendre une ligne supprimée
    commençant par « -- » pour un nouvel en-tête de fichier.
    """
    plages = {}
    ancien = nouveau = None
    reste_base = reste_nouveau = 0
    for ligne in diff.splitlines():
        if reste_base > 0 or reste_nouveau > 0:
            if ligne.startswith("\\"):  # « \ No newline at end of file »
                continue
            marque = ligne[:1]
            if marque in (" ", ""):
                reste_base -= 1
                reste_nouveau -= 1
            elif marque == "-":
                reste_base -= 1
            elif marque == "+":
                reste_nouveau -= 1
            continue
        if ligne.startswith("--- "):
            ancien = _chemin(ligne, "a/")
        elif ligne.startswith("+++ "):
            nouveau = _chemin(ligne, "b/")
        elif ligne.startswith("diff --git "):
            ancien = nouveau = None
        else:
            entete = ENTETE_BLOC.match(ligne)
            if entete:
                debut = int(entete.group(1))
                nb_base = int(entete.group(2) or 1)
                nb_nouveau = int(entete.group(4) or 1)
                fichier = ancien or nouveau
                if fichier:
                    plages.setdefault(fichier, []).append(plage_base(debut, nb_base))
                reste_base, reste_nouveau = nb_base, nb_nouveau
    return {fichier: fusionner(liste) for fichier, liste in plages.items()}


def se_recoupent(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def chevauchements(cette_pr, autre_pr):
    """Compare deux résultats de plages_par_fichier.

    Renvoie une liste triée de (fichier, plage de l'autre PR, plage de cette PR).
    """
    resultat = []
    for fichier in sorted(set(cette_pr) & set(autre_pr)):
        for plage_autre in autre_pr[fichier]:
            for plage_cette in cette_pr[fichier]:
                if se_recoupent(plage_autre, plage_cette):
                    resultat.append((fichier, plage_autre, plage_cette))
    return resultat


def lignes(plage):
    debut, fin = plage
    return f"ligne {debut}" if debut == fin else f"lignes {debut}–{fin}"


def rediger(numero, trouves, conflictuel=False, base="develop"):
    """Texte du commentaire. trouves : {numéro d'une autre PR: liste de chevauchements}."""
    morceaux = [MARQUEUR, "## Radar de conflits", ""]
    if conflictuel:
        morceaux += [
            "❌ GitHub signale déjà un conflit entre cette PR et sa branche cible : "
            "rebaser sur la branche cible et résoudre le conflit.",
            "",
        ]
    if trouves:
        for autre in sorted(trouves):
            for fichier, plage_autre, plage_cette in trouves[autre]:
                morceaux.append(
                    f"- ⚠️ #{autre} modifie aussi `{fichier}` {lignes(plage_autre)} "
                    f"(cette PR : {lignes(plage_cette)})."
                )
        morceaux += ["", f"Conseil : fusionner l'une, puis rebaser l'autre sur {base}."]
    elif not conflictuel:
        morceaux.append(
            f"✅ Plus de chevauchement détecté entre #{numero} et les autres PR ouvertes."
        )
    morceaux += [
        "",
        "<sub>Plages côté base, lues dans les en-têtes `@@` des diffs (contexte compris). "
        "Commentaire mis à jour à chaque poussée.</sub>",
    ]
    return "\n".join(morceaux) + "\n"


def analyser(numero, diff, autres_diffs):
    """autres_diffs : {numéro: texte du diff}. Renvoie {numéro: chevauchements} non vides."""
    cette_pr = plages_par_fichier(diff)
    trouves = {}
    for autre, texte in autres_diffs.items():
        if autre == numero:
            continue
        communs = chevauchements(cette_pr, plages_par_fichier(texte))
        if communs:
            trouves[autre] = communs
    return trouves


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pr", type=int, required=True, help="numéro de cette PR")
    parser.add_argument("--diff", type=Path, required=True, help="diff de cette PR")
    parser.add_argument("--autres", type=Path, required=True, help="dossier des <n>.diff")
    parser.add_argument("--base", default="develop", help="branche cible de la PR")
    parser.add_argument("--conflictuel", action="store_true", help="GitHub dit CONFLICTING")
    parser.add_argument("--sortie", type=Path, required=True, help="fichier du commentaire")
    args = parser.parse_args(argv)

    autres = {}
    for chemin in sorted(args.autres.glob("*.diff")):
        if chemin.stem.isdigit():
            autres[int(chemin.stem)] = chemin.read_text(encoding="utf-8", errors="replace")
    diff = args.diff.read_text(encoding="utf-8", errors="replace")

    trouves = analyser(args.pr, diff, autres)
    args.sortie.write_text(rediger(args.pr, trouves, args.conflictuel, args.base), encoding="utf-8")
    print("alerte" if trouves or args.conflictuel else "rien")
    return 0


if __name__ == "__main__":
    sys.exit(main())
