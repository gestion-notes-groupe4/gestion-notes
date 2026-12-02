# Contribuer à gestion-notes

## Installation

1. Cloner le dépôt puis créer un environnement virtuel Python.
2. Installer le projet : python -m pip install -e . pytest ruff build
3. Activer les hooks partagés (une fois par clone) :
   git config core.hooksPath .githooks

## Branches (GitFlow)

- feature/<issue>-<sujet> ou fix/<issue>-<sujet>, créées depuis develop
- release/<version>, créée depuis develop
- hotfix/<version>, créée depuis main
- Aucun commit direct sur main ni sur develop

## Commits

Format Conventional Commits : type(portée): description
Types : feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert
Exemple : feat(notes): moyenne pondérée
Un commit = une modification logique.

## Pull requests

- Viser develop (main pour une release ou un hotfix)
- Nettoyer l'historique avant la revue : git rebase -i
- Contenir « Closes #<issue> »
- Signaler tout usage d'une IA dans la description

## Revue

- Toute pull request est relue par un autre membre que son auteur.
- Le relecteur commente des lignes précises : une question, un cas limite, un test manquant. Un simple « OK » ne suffit pas.
- Il choisit « Approve » ou « Request changes ».
- L'auteur répond et corrige, puis la PR est fusionnée (merge commit) une fois la CI verte.
- On supprime ensuite la branche de la fonctionnalité.

## Règles

- Pas de git push --force sur une branche partagée
- Aucun secret dans le dépôt
- pytest et ruff doivent passer avant d'ouvrir la PR
