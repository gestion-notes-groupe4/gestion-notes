"""Mesure la fiabilité de la suggestion de message de commit sur l'historique réel du dépôt.

Pour chacun des derniers commits non-merge, on rejoue `suggerer_message.suggerer` sur le
diff de ce commit (`git show`) et on compte :
- les suggestions valides dès le premier essai ;
- les suggestions valides après le réessai (premier essai + réessai) ;
- le temps moyen par commit (réessai compris) ;
- les échecs réseau ou délais dépassés, à part.

Les chiffres viennent d'une exécution réelle : rien n'est estimé. Le résultat est un
tableau Markdown, prêt à coller dans une PR.

Usage : python outils/evaluer_ia.py [--limite 20] [--modele qwen2.5-coder:1.5b]
"""
import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import suggerer_message  # noqa: E402


def lire_log(texte):
    """Lignes « sha<TAB>sujet » de `git log --format=%H%x09%s` → liste de (sha, sujet)."""
    commits = []
    for ligne in texte.splitlines():
        if "\t" in ligne:
            sha, sujet = ligne.split("\t", 1)
            commits.append((sha.strip(), sujet.strip()))
    return commits


def evaluer_un(diff, modele, suggerer=None):
    """Rejoue le modèle sur un diff : dictionnaire suggestion, essais, durée, erreur."""
    suggerer = suggerer or suggerer_message.suggerer
    debut = time.perf_counter()
    try:
        suggestion, essais = suggerer(diff, modele)
        probleme = None
    except Exception as e:  # Ollama absent ou trop lent : compté à part
        suggestion, essais, probleme = None, 0, type(e).__name__
    return {
        "suggestion": suggestion,
        "essais": essais,
        "duree": time.perf_counter() - debut,
        "erreur": probleme,
    }


def pourcentage(partie, total):
    return 100 * partie / total if total else 0.0


def synthese(resultats):
    """Compteurs et pourcentages sur l'ensemble des commits évalués."""
    n = len(resultats)
    premier = sum(1 for r in resultats if r["suggestion"] and r["essais"] == 1)
    total = sum(1 for r in resultats if r["suggestion"])
    erreurs = sum(1 for r in resultats if r["erreur"])
    return {
        "commits": n,
        "valides_premier_essai": premier,
        "valides_apres_reessai": total,
        "erreurs": erreurs,
        "pct_premier_essai": pourcentage(premier, n),
        "pct_apres_reessai": pourcentage(total, n),
        "temps_moyen": sum(r["duree"] for r in resultats) / n if n else 0.0,
    }


def cellule(texte):
    return (texte or "").replace("|", "\\|")


def rendre(lignes, chiffres, modele):
    """lignes : liste de (sujet réel, résultat). Renvoie un tableau Markdown et la synthèse."""
    sortie = [
        f"Modèle : `{modele}`, {chiffres['commits']} commits non-merge de l'historique",
        "",
        "| # | Message réel | Suggestion | Essais | Temps (s) |",
        "|---|---|---|---|---|",
    ]
    for i, (sujet, r) in enumerate(lignes, 1):
        proposee = r["suggestion"] or (f"(erreur : {r['erreur']})" if r["erreur"] else "(refusée)")
        sortie.append(
            f"| {i} | {cellule(sujet)} | {cellule(proposee)} | {r['essais']} | {r['duree']:.1f} |"
        )
    n = chiffres["commits"]
    sortie += [
        "",
        "| Mesure | Valeur |",
        "|---|---|",
        f"| Valides au premier essai | {chiffres['valides_premier_essai']}/{n} "
        f"({chiffres['pct_premier_essai']:.0f} %) |",
        f"| Valides après réessai | {chiffres['valides_apres_reessai']}/{n} "
        f"({chiffres['pct_apres_reessai']:.0f} %) |",
        f"| Erreurs réseau ou délai | {chiffres['erreurs']}/{n} |",
        f"| Temps moyen par commit | {chiffres['temps_moyen']:.1f} s |",
    ]
    return "\n".join(sortie) + "\n"


def git(*args):
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
        check=True,
    ).stdout


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limite", type=int, default=20, help="nombre de commits (défaut 20)")
    parser.add_argument("--modele", default=suggerer_message.MODELE, help="modèle Ollama")
    parser.add_argument(
        "--delai", type=int, default=suggerer_message.DELAI_REPONSE,
        help="secondes laissées au modèle par appel (défaut : celui du hook)",
    )
    args = parser.parse_args(argv)
    suggerer_message.DELAI_REPONSE = args.delai
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    try:
        commits = lire_log(git("log", "--no-merges", f"-n{args.limite}", "--format=%H%x09%s"))
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"Impossible de lire l'historique Git : {e}", file=sys.stderr)
        return 2

    lignes = []
    for sha, sujet in commits:
        diff = git("show", "--format=", "--no-color", sha)
        if not diff.strip():
            continue
        resultat = evaluer_un(diff, args.modele)
        lignes.append((sujet, resultat))
        print(f"{len(lignes):>3}. {resultat['duree']:5.1f} s  {resultat['suggestion'] or '-'}",
              file=sys.stderr)

    texte = rendre(lignes, synthese([r for _, r in lignes]), args.modele)
    sys.stdout.buffer.write(texte.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
