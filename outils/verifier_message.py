"""Vérifie qu'un message de commit suit le format Conventional Commits.

Une seule règle, deux usages :
- le hook local `.githooks/commit-msg` : python outils/verifier_message.py FICHIER
- la CI (job « messages ») : git log --format=%s ... | python outils/verifier_message.py --sujets

Code de sortie : 0 si tout est valide, 1 sinon (avec une explication sur la sortie d'erreur).
"""
import re
import sys

TYPES = (
    "feat", "fix", "docs", "style", "refactor", "test", "chore", "ci", "build", "perf", "revert",
)
LONGUEUR_MAX = 72
FORMAT = re.compile(rf"^({'|'.join(TYPES)})(\([a-z0-9-]+\))?!?: \S.*$")
# Messages produits par Git lui-même ou par `git rebase -i` : on ne les juge pas.
EXEMPTES = ("Merge ", "Revert ", "fixup! ", "squash! ", "amend! ")

AIDE = (
    "Format attendu : type(portée): description\n"
    f"  types acceptés : {', '.join(TYPES)}\n"
    "  exemples       : feat(notes): moyenne pondérée\n"
    "                   fix(classement): ordre alphabétique des ex aequo\n"
    f"  première ligne : {LONGUEUR_MAX} caractères au maximum"
)


def premiere_ligne(message):
    """Première ligne utile du message : on saute les lignes de commentaire (#) de Git."""
    for ligne in message.splitlines():
        if ligne.strip() and not ligne.startswith("#"):
            return ligne.rstrip()
    return ""


def erreur(sujet):
    """Renvoie None si le sujet est valide, sinon une phrase qui explique le problème."""
    if not sujet:
        return "message vide"
    if sujet.startswith(EXEMPTES):
        return None
    if len(sujet) > LONGUEUR_MAX:
        return f"première ligne trop longue ({len(sujet)} caractères, maximum {LONGUEUR_MAX})"
    if not FORMAT.match(sujet):
        return "ne respecte pas le format Conventional Commits"
    return None


def main(argv):
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stderr.reconfigure(encoding="utf-8")
    if argv == ["--sujets"]:
        sujets = [ligne.rstrip("\n") for ligne in sys.stdin if ligne.strip()]
    elif len(argv) == 1 and not argv[0].startswith("-"):
        with open(argv[0], encoding="utf-8") as f:
            sujets = [premiere_ligne(f.read())]
    else:
        print("Usage : verifier_message.py FICHIER | verifier_message.py --sujets", file=sys.stderr)
        return 2

    invalides = [(s, erreur(s)) for s in sujets if erreur(s)]
    for sujet, probleme in invalides:
        print(f"✗ « {sujet} » : {probleme}", file=sys.stderr)
    if invalides:
        print("\n" + AIDE, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
