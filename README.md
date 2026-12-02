# gestion-notes

Petit outil en Python qui calcule les moyennes, les mentions et le classement d'une promotion à partir d'un fichier CSV.

Site du projet : <https://gestion-notes-groupe4.github.io/gestion-notes/>

C'est le dépôt de départ du TP final du cours « Versionning avec Git et GitHub » (Bachelor 3, KEYCE). Le code est volontairement simple : ce qui compte dans ce TP, c'est la façon dont votre équipe le fait évoluer avec Git et GitHub.

Site du projet : https://gestion-notes-groupe4.github.io/gestion-notes/

## Installation

Prérequis : **Python 3.10+** et **Git**.

### Windows

Avec **Git Bash** (recommandé) :

```bash
git clone [https://github.com/gestion-notes-groupe4/gestion-notes.git](https://github.com/gestion-notes-groupe4/gestion-notes.git)
cd gestion-notes
python -m venv .venv
source .venv/Scripts/activate
pip install -e ".[dev]"