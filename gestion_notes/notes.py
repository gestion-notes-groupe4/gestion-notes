"""Calcul des moyennes et des mentions."""


def moyenne(notes, coefficients=None):
    """Moyenne d'une liste de notes sur 20, pondérée si des coefficients sont donnés.

    Lève ValueError si la liste est vide : une moyenne n'a alors aucun sens."""
    if not notes:
        raise ValueError("impossible de calculer une moyenne : aucune note")
    if coefficients is None:
        return round(sum(notes) / len(notes), 2)
    if len(coefficients) != len(notes):
        raise ValueError("Il faut un coefficient par note.")
    if any(coef < 0 for coef in coefficients):
        raise ValueError("Un coefficient ne peut pas être négatif.")
    total = sum(coefficients)
    if total == 0:
        raise ValueError("La somme des coefficients ne peut pas être nulle.")
    produits = sum(note * coef for note, coef in zip(notes, coefficients, strict=True))
    return round(produits / total, 2)


def mention(m):
    """Mention correspondant à une moyenne sur 20."""
    if m < 10:
        return "Ajourné"
    if m < 12:
        return "Passable"
    if m < 14:
        return "Assez bien"
    if m < 16:
        return "Bien"
    if m < 18:
        return "Très bien"
    return "Excellent"


def admis(m):
    """Un étudiant est admis à partir de 10 de moyenne."""
    return m >= 10
