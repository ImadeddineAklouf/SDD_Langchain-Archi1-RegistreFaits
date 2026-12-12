## Énoncé

En tant que salarié, je veux réserver une salle de réunion pour un créneau,
afin d'être sûr d'avoir une salle libre pour mes réunions.

## Règles métier

- Une réservation porte sur une salle, une date, une heure de début et une heure de fin.
- Deux réservations de la même salle ne peuvent pas se chevaucher.
- Une réservation se fait entre 8 h et 19 h.
- Chaque salarié se connecte avec son identifiant et son mot de passe avant de réserver.
- Une confirmation est envoyée par e-mail au salarié après chaque réservation.
- On peut annuler sa propre réservation.

## Critères d'acceptance

```gherkin
# language: fr
Fonctionnalité: Réserver une salle de réunion

  Scénario: Réserver une salle libre
    Étant donné la salle "Atlas" libre le 2026-12-10 de 9 h à 10 h
    Quand je réserve "Atlas" le 2026-12-10 de 9 h à 10 h
    Alors la réservation est acceptée

  Scénario: Refuser un chevauchement
    Étant donné une réservation de "Atlas" le 2026-12-10 de 9 h à 10 h
    Quand je réserve "Atlas" le 2026-12-10 de 9 h 30 à 11 h
    Alors la réservation est refusée avec le message "Salle déjà réservée"

  Scénario: Refuser un créneau hors horaires
    Quand je réserve "Atlas" le 2026-12-10 de 18 h à 20 h
    Alors la réservation est refusée avec le message "Hors horaires"
```

## Salles (fictives)

| Salle | Capacité |
|---|---|
| Atlas | 8 |
| Boréal | 4 |
| Cèdre | 12 |
