# gestion-notes

Petit outil en Python qui calcule les moyennes, les mentions et le classement d'une promotion à partir d'un fichier CSV.

Site du projet : <https://gestion-notes-groupe4.github.io/gestion-notes/>

C'est le dépôt de départ du TP final du cours « Versionning avec Git et GitHub » (Bachelor 3, KEYCE). Le code est volontairement simple : ce qui compte dans ce TP, c'est la façon dont votre équipe le fait évoluer avec Git et GitHub.

## Installation

Prérequis : **Python 3.10 ou plus récent** et **Git**.

```bash
git clone https://github.com/gestion-notes-groupe4/gestion-notes.git
cd gestion-notes
python -m venv .venv
```

Activez ensuite l'environnement virtuel selon votre système :

| Système | Commande d'activation |
|---|---|
| Windows (Git Bash) | `source .venv/Scripts/activate` |
| Windows (PowerShell) | `.venv\Scripts\Activate.ps1` |
| Linux / macOS | `source .venv/bin/activate` |

Sous Linux et macOS, la commande peut s'appeler `python3` au lieu de `python`. Sous Windows, `py -3` fonctionne aussi.

Puis installez le projet et ses outils de développement :

```bash
pip install -e ".[dev]"
git config core.hooksPath .githooks
```

La dernière ligne active les hooks de l'équipe (vérification des messages de commit et des fichiers sensibles).

## Utilisation

```bash
python -m gestion_notes donnees/exemple.csv
python -m gestion_notes donnees/exemple.csv --tri nom
python -m gestion_notes donnees/exemple.csv --export classement.csv
python -m gestion_notes donnees/exemple.csv --json classement.json
```

Exemple de sortie :

```text
  1  Carine        17.00  Très bien   Admis
  2  Emmanuel      15.00  Bien        Admis
  3  Abena         13.00  Assez bien  Admis
  4  Bella         13.00  Assez bien  Admis
  5  Fanta         11.00  Passable    Admis
  6  Daouda         9.33  —           Ajourné

Statistiques de la promotion :
  Moyenne          : 13.05
  Médiane          : 13.00
  Écart            : 7.67
  Taux de réussite : 83.3%
```

## Tests

```bash
pytest
ruff check .
```

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `gestion_notes/` | le code (notes, classement, statistiques, lecture et export CSV) |
| `tests/` | les tests pytest |
| `donnees/` | un fichier de notes d'exemple |
| `site/` | le modèle de la page GitHub Pages du projet |
| `outils/` | vérification des messages de commit, radar de conflits entre PR, génération du site, outils d'initialisation |
| `.githooks/` | les hooks Git partagés par l'équipe |
| `.github/` | les workflows GitHub Actions et les modèles d'issue et de pull request |

## Contribuer

Les règles de branches, de commits et de revue sont décrites dans [CONTRIBUTING.md](CONTRIBUTING.md), et l'équipe dans [EQUIPE.md](EQUIPE.md). Le wiki du dépôt contient le guide d'installation, les conventions et le journal des incidents.
