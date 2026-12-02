"""Statistiques simples sur une liste de notes."""


def ecart(notes):
    """Écart entre la meilleure et la moins bonne note."""
    return max(notes) - min(notes)


def mediane(notes):
    """Valeur du milieu de la liste triée (moyenne des deux du milieu si la taille est paire)."""
    triees = sorted(notes)
    milieu = len(triees) // 2
    if len(triees) % 2:
        return triees[milieu]
    return (triees[milieu - 1] + triees[milieu]) / 2


def moyenne(notes):
    """Moyenne arithmétique des notes."""
    if not notes:
        raise ValueError("La liste de notes ne peut pas être vide.")
    return sum(notes) / len(notes)


def taux_reussite(notes, seuil=10.0):
    """Pourcentage d'étudiants admis (note >= seuil)."""
    if not notes:
        raise ValueError("La liste de notes ne peut pas être vide.")
    admis = sum(1 for note in notes if note >= seuil)
    return (admis / len(notes)) * 100.0


def resumer_statistiques(notes, seuil=10.0):
    """Retourne moyenne, médiane, écart et taux de réussite."""
    return {
        "moyenne": moyenne(notes),
        "mediane": mediane(notes),
        "ecart": ecart(notes),
        "taux_reussite": taux_reussite(notes, seuil=seuil),
    }
