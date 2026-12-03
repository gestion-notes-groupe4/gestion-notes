"""Ligne de commande : python -m gestion_notes donnees/exemple.csv"""
import argparse
import sys

from .classement import classer
from .export import exporter_csv, exporter_json
from .lecture import lire_csv
from .notes import admis, mention
from .stats import resumer_statistiques


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gestion_notes", description="Classement d'une promotion")
    parser.add_argument("fichier", help="fichier CSV de notes (nom;note1;note2;...)")
    parser.add_argument("--export", metavar="FICHIER", help="exporter le classement en CSV")
    parser.add_argument("--json", metavar="FICHIER", help="exporter le classement en JSON")
    parser.add_argument("--tri", choices=["moyenne", "nom"], default="moyenne",
                        help="ordre d'affichage : par moyenne (défaut) ou par nom")
    args = parser.parse_args(argv)

    etudiants = lire_csv(args.fichier)
    for nom in [nom for nom, notes in etudiants.items() if not notes]:
        print(f"Avertissement : {nom} n'a aucune note, il est ignoré.", file=sys.stderr)
        del etudiants[nom]

    lignes = classer(etudiants)
    affichage = sorted(lignes, key=lambda ligne: ligne[1]) if args.tri == "nom" else lignes
    for rang, nom, moy in affichage:
        verdict = "Admis" if admis(moy) else "Ajourné"
        appreciation = mention(moy) if admis(moy) else "—"
        print(f"{rang:>3}  {nom:<12} {moy:6.2f}  {appreciation:<10}  {verdict}")

    if lignes:
        moyennes = [moy for _, _, moy in lignes]
        stats = resumer_statistiques(moyennes)
        print("\nStatistiques de la promotion :")
        print(f"  Moyenne          : {stats['moyenne']:.2f}")
        print(f"  Médiane          : {stats['mediane']:.2f}")
        print(f"  Écart            : {stats['ecart']:.2f}")
        print(f"  Taux de réussite : {stats['taux_reussite']:.1f}%")

    if args.export:
        exporter_csv(lignes, args.export)
        print(f"Classement exporté dans {args.export}")
    if args.json:
        exporter_json(lignes, args.json)
        print(f"Classement exporté dans {args.json}")


if __name__ == "__main__":
    main()
