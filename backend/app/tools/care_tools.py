INTERIM_CARE_TEMPLATE = """
Recommandations intermédiaires prudentes (non diagnostiques) :

1. Repos : Privilégier le repos et éviter les efforts intenses.
2. Hydratation : Boire suffisamment d'eau (environ 1,5 à 2 litres par jour).
3. Surveillance : Observer l'évolution des symptômes pendant 24 à 48 heures.
4. Consultation rapide si aggravation : Consulter un professionnel de santé en cas de :
   - aggravation des symptômes
   - apparition de signes d'alerte (fièvre élevée, difficultés respiratoires, douleur intense)
   - absence d'amélioration après 48 heures

Ce système ne remplace pas une consultation médicale.
"""


def recommend_interim_care(symptoms_context: str = "") -> str:
    """Retourne des conseils prudents : repos, hydratation, surveillance, consultation rapide."""
    context_line = ""
    if symptoms_context:
        context_line = f"\nContexte symptomatique pris en compte : {symptoms_context}\n"
    return f"{context_line}{INTERIM_CARE_TEMPLATE.strip()}"
