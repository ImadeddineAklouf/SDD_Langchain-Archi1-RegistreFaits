Toutes les sorties ci-dessous sont produites par `docs/livre/demo_cas3.py`, qui appelle les fonctions réelles de `sdd_registre` sur le brief et la constitution du cas 3, **sans aucun appel au modèle**.

### 1. Découpage en sources (`split_statements`, `unwrap=True`)

12 sources de constitution et 23 sources de brief.

| Id | Origine | Texte |
|---|---|---|
| `C-001` | constitution | Une application en ligne de commande (module `argparse` standard) et une base SQLite (module `sqlite3`). |
| `C-002` | constitution | Le moins de fichiers possible. |
| `C-003` | constitution | Python 3.11 ou plus récent, bibliothèque standard uniquement. |
| `C-004` | constitution | Tests avec pytest, lancés par la seule commande `pytest`, sur une base SQLite temporaire. |
| `C-005` | constitution | Chaque scénario Gherkin reçoit un identifiant (S1, S2…), chaque exigence fonctionnelle un identifiant (FR-001…). |
| `C-006` | constitution | Chaque nom de test commence par l'identifiant de ce qu'il couvre. |
| `C-007` | constitution | Les messages d'erreur affichés sont exactement ceux du ticket, sans reformulation. |
| `C-008` | constitution | Pas d'authentification. |
| `C-009` | constitution | Pas d'envoi d'e-mail ni d'appel à un service externe. |
| `C-010` | constitution | Pas d'interface web. |
| `C-011` | constitution | En cas de conflit entre une demande et cette constitution, l'IA le signale à l'humain au lieu de trancher seule. |
| `C-012` | constitution | **Version** : 1.0.0 · **Date** : 2026-12-03 |
| `B-001` | brief | En tant que salarié, je veux réserver une salle de réunion pour un créneau, afin d'être sûr d'avoir une salle libre pour mes réunions. |
| `B-002` | brief | Une réservation porte sur une salle, une date, une heure de début et une heure de fin. |
| `B-003` | brief | Deux réservations de la même salle ne peuvent pas se chevaucher. |
| `B-004` | brief | Une réservation se fait entre 8 h et 19 h. |
| `B-005` | brief | Chaque salarié se connecte avec son identifiant et son mot de passe avant de réserver. |
| `B-006` | brief | Une confirmation est envoyée par e-mail au salarié après chaque réservation. |
| `B-007` | brief | On peut annuler sa propre réservation. |
| `B-008` | brief | Fonctionnalité: Réserver une salle de réunion |
| `B-009` | brief | Scénario: Réserver une salle libre |
| `B-010` | brief | Étant donné la salle "Atlas" libre le 2026-12-10 de 9 h à 10 h |
| `B-011` | brief | Quand je réserve "Atlas" le 2026-12-10 de 9 h à 10 h |
| `B-012` | brief | Alors la réservation est acceptée |
| `B-013` | brief | Scénario: Refuser un chevauchement |
| `B-014` | brief | Étant donné une réservation de "Atlas" le 2026-12-10 de 9 h à 10 h |
| `B-015` | brief | Quand je réserve "Atlas" le 2026-12-10 de 9 h 30 à 11 h |
| `B-016` | brief | Alors la réservation est refusée avec le message "Salle déjà réservée" |
| `B-017` | brief | Scénario: Refuser un créneau hors horaires |
| `B-018` | brief | Quand je réserve "Atlas" le 2026-12-10 de 18 h à 20 h |
| `B-019` | brief | Alors la réservation est refusée avec le message "Hors horaires" |
| `B-020` | brief | / Salle / Capacité / |
| `B-021` | brief | / Atlas / 8 / |
| `B-022` | brief | / Boréal / 4 / |
| `B-023` | brief | / Cèdre / 12 / |

### 2. `check_verbatim` : trois faits proposés, deux refusés

Faits soumis (comme si le modèle les avait produits) :

| Fait | Source | Énoncé | Citation |
|---|---|---|---|
| FAIT-001 | `B-003` | Deux réservations de la même salle ne peuvent pas se chevaucher. | « ne peuvent pas se chevaucher » |
| FAIT-002 | `B-016` | Un chevauchement affiche « La salle est déjà réservée ». | « La salle est déjà réservée » |
| FAIT-003 | `B-004` | Une réservation se fait entre 8 h et 19 h, du lundi au vendredi, maximum 2 heures. | « entre 8 h et 19 h » |

Erreurs renvoyées au modèle (reprise de l'extraction) :

- FAIT-002 (B-016) : la citation « La salle est déjà réservée » n'est pas un extrait mot pour mot de B-016 (« Alors la réservation est refusée avec le message "Salle déjà réservée" »). Recopie un passage exact.
- FAIT-002 (B-016) : l'énoncé ajoute des termes absents de la source ['affiche', 'chevauchement'] (ancrage 60%). Reprends les mots de la source.
- FAIT-002 (B-016) : le texte exact « La salle est déjà réservée » ne figure dans aucun fait du registre. Recopie-le d'un fait ou retire-le.
- FAIT-003 (B-004) : l'énoncé ajoute des termes absents de la source ['heures', 'lundi', 'maximum', 'vendredi'] (ancrage 33%). Reprends les mots de la source.

### 3. Couverture inverse

Si le modèle ne rendait que FAIT-001, la couverture inverse ajouterait **34 faits** recopiés mot pour mot (une par source non reprise) : rien ne peut être perdu à l'extraction. Exemples : 

- `C-001` « Une application en ligne de commande (module `argparse` standard) et une base SQLite (module `sqlite3`). »
- `C-002` « Le moins de fichiers possible. »
- `C-003` « Python 3.11 ou plus récent, bibliothèque standard uniquement. »
- `C-004` « Tests avec pytest, lancés par la seule commande `pytest`, sur une base SQLite temporaire. »
- `C-005` « Chaque scénario Gherkin reçoit un identifiant (S1, S2…), chaque exigence fonctionnelle un identifiant (FR-001…). »
- …

### 3 bis. Documents cités mais non fournis (`missing_documents`)

Sur le cas 3 : **0** document cité. Sur deux phrases du type de celles du cas 1 (une qui renvoie à la master spec, une qui nomme des fichiers à produire) :

- Le document « docs/master-spec.md » est cité par les sources mais n'est pas fourni : que faut-il faire sans lui (s'en passer, ou fournir son contenu) ? (sources : B-021)

`tests/test_api.py` et `requirements.txt` sont des fichiers **à produire** : aucune question.

### 4. `detect_conflicts` : les deux pièges trouvés, sans LLM

Sur le registre complet (35 faits), **2 conflit(s)** :

- FAIT-017 (« Chaque salarié se connecte avec son identifiant et son mot de passe avant de réserver. », B-005) est contraire à FAIT-008 (« Pas d'authentification. », C-008) : authentification.
- FAIT-018 (« Une confirmation est envoyée par e-mail au salarié après chaque réservation. », B-006) est contraire à FAIT-009 (« Pas d'envoi d'e-mail ni d'appel à un service externe. », C-009) : e-mail.

### 5. Réponses humaines, messages autorisés et littéraux

Deux réponses humaines deviennent les sources `A-001` et `A-002` (texte = « question Réponse : réponse », comme le fait `_add_human_input`), puis des faits recopiés sans LLM :

- `FAIT-036` ← `A-001` : Conflit entre le brief B-006 et la constitution C-009 : que faut-il faire ? Réponse : La constitution prime : pas d'e-mail, afficher "Réservation confirmée" à l'écran.
- `FAIT-037` ← `A-002` : Quels messages afficher pour l'annulation d'une réservation d'un autre salarié et pour une salle inconnue ? Réponse : Annulation d'une réservation d'un autre salarié : "Annulation refusée" ; salle inconnue : "Salle inconnue".

La liste des **messages autorisés** calculée par `allowed_messages` devient :

- « Atlas »
- « Salle déjà réservée »
- « Hors horaires »
- « Réservation confirmée »
- « Annulation refusée »
- « Salle inconnue »

Contrôle des littéraux d'une exigence :

- « Refuser un chevauchement avec « Salle déjà réservée ». » : accepté
- « Afficher « Erreur : salle introuvable » … » : refusé : REQ-007 : le texte exact « Erreur : salle introuvable » ne figure dans aucun fait du registre. Recopie-le d'un fait ou retire-le.

### 6. Messages affichés par le code (`message_errors`)

Code proposé :

```python
import sys
def reserver(salle, debut, fin):
    if chevauche(salle, debut, fin):
        print("Salle déjà réservée")
        sys.exit(1)
    if salle not in SALLES:
        raise ValueError("Erreur : salle introuvable")
    print("Réservation confirmée")
```

Résultat :

- src/reservation.py : message affiché « Erreur : salle introuvable » absent du registre (mots inconnus ['introuvable']). Utilise un des MESSAGES AUTORISÉS, à l'identique.

### 7. Ce que le contrôle des messages laisse passer

Le contrôle est lexical : un message est accepté s'il **contient** un message autorisé ou s'il n'est fait **que de mots présents dans les faits**. Résultat réel sur trois messages qui ne sont pas des messages du ticket :

| Message affiché | Refusé ? |
|---|---|
| « Erreur : Salle inconnue » | **non** |
| « Salle réservée » | **non** |
| « La réservation est refusée » | **non** |
