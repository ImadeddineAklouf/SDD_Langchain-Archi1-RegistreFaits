# Constitution — Réservation de salles (démo)

## Principes

### I. Simplicité
Une application en ligne de commande (module `argparse` standard) et une base SQLite (module `sqlite3`).
Le moins de fichiers possible.

### II. Stack imposée
- Python 3.11 ou plus récent, bibliothèque standard uniquement.
- Tests avec pytest, lancés par la seule commande `pytest`, sur une base SQLite temporaire.

### III. Traçabilité
Chaque scénario Gherkin reçoit un identifiant (S1, S2…), chaque exigence fonctionnelle un identifiant
(FR-001…). Chaque nom de test commence par l'identifiant de ce qu'il couvre.

### IV. Messages
Les messages d'erreur affichés sont exactement ceux du ticket, sans reformulation.

## Hors cadre
Pas d'authentification. Pas d'envoi d'e-mail ni d'appel à un service externe. Pas d'interface web.

## Gouvernance
En cas de conflit entre une demande et cette constitution, l'IA le signale à l'humain
au lieu de trancher seule.

**Version** : 1.0.0 · **Date** : 2026-12-03
