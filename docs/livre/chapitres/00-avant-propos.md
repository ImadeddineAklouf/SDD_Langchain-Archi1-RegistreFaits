---
title: "Le SDD à registre de faits"
subtitle: "Architecture 1 du pipeline Spec-Driven Development déterministe avec LangChain et LangGraph : extraire une fois, vérifier en code, ne plus rien inventer"
author: "Livre de l'architecture 1, de A à Z"
date: "12 décembre 2026"
lang: fr
---

# Avant-propos : comment lire ce livre

Ce livre explique **en détail l'architecture 1** du projet, dite « **à registre de faits** ». Il part du
problème, décrit chaque nœud du graphe LangGraph et chaque contrôle écrit en Python, montre ce que ces contrôles
font réellement sur un cas de test, compare l'architecture à la référence (archi 0) et termine par la façon de
l'installer et de la lancer. L'annexe contient **tout le code source** du dépôt.

Le projet compare quatre façons de construire un même outil : un pipeline qui déroule le workflow
**Spec-Driven Development** (SDD) de spec-kit, de la constitution jusqu'au code testé, **sans que l'IA invente,
hallucine ou complète d'elle-même**. L'archi 0 (Producteur, Gardien, Correcteur et porte humaine) est la
référence ; elle a son propre livre. L'archi 1, objet de celui-ci, vit dans son propre dépôt :
[SDD_Langchain-Archi1-RegistreFaits](https://github.com/ImadeddineAklouf/SDD_Langchain-Archi1-RegistreFaits).

- **Partie I (chapitres 1 et 2)** : le problème, l'idée de l'architecture et sa place dans le workflow SDD.
- **Partie II (chapitre 3)** : les briques LangChain et LangGraph utilisées, toutes standards.
- **Partie III (chapitres 4 à 10)** : l'architecture. La vue d'ensemble, le registre de faits, chaque nœud un par
  un, les contrôles déterministes, la traçabilité, la porte humaine et une démonstration réelle sur le cas 3.
- **Partie IV (chapitres 11 à 14)** : modèles et suivi des coûts, comparaison avec l'archi 0, résultats des tests
  réels, limites et pistes.
- **Partie V (chapitres 15 à 18)** : installation et lancement, le code fichier par fichier, les tests, un
  glossaire.
- **Annexe** : le code source complet.

Conventions :

- les noms de fichiers, de fonctions et de commandes sont écrits `comme ceci` ;
- ⚙ signale une étape en **code pur** (déterministe, sans modèle), 🤖 un **appel LLM**, 👤 une **décision
  humaine** ;
- tout ce qui est donné comme **mesuré** l'a été (tests du dépôt, démonstration du chapitre 10, Excel des
  coûts) ; tout ce qui est **estimé** est dit tel quel. Aucun résultat de test réel n'est inventé : le
  chapitre 13 ne contient que ce qui a effectivement été exécuté.
