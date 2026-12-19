# Cahier des charges détaillé
## SecureWeb et Security Lab

**Version :** 1.0  
**Date :** 10 décembre 2026  
**Statut :** cahier des charges fonctionnel et technique, établi à partir du projet présent  
**Périmètre :** application web locale de démonstration de protections Web et laboratoire de tests HTTP local

---

## 0. Convention de lecture

Ce document décrit à la fois le besoin, les règles attendues et l’état constaté dans le code.

- **En place** : comportement implémenté et couvert par les tests existants.
- **À confirmer / à améliorer** : comportement prévu par le présent cahier mais qui demande une décision, une évolution ou une validation supplémentaire.
- **Hors périmètre** : comportement que cette version ne doit pas fournir.

Les identifiants `SW-*`, `LAB-*` et `NFR-*` servent à référencer les exigences et les tests d’acceptation. Les adresses, noms de tables et intitulés donnés ici reflètent la version inspectée du projet.

## Sommaire

1. Résumé exécutif
2. Contexte et problème
3. Objectifs
4. Parties prenantes, acteurs et responsabilités
5. Périmètre fonctionnel
6. Hypothèses et contraintes
7. Architecture générale
8. Spécifications fonctionnelles de SecureWeb
9. Stratégies de défense
10. Spécifications fonctionnelles du Lab
11. Rapports et export PDF
12. Modèle de données et dictionnaire
13. Exigences non fonctionnelles
14. Validation, messages et erreurs
15. Cas d’utilisation détaillés
16. Sécurité et modèle de menace
17. Interface, ergonomie et contenu
18. Installation, configuration et exploitation
19. Stratégie de tests et critères d’acceptation
20. Critères de livraison
21. Risques, limites et recommandations
22. Améliorations proposées
23. Glossaire
24. Références du dépôt

## 1. Résumé exécutif

Le projet comprend deux applications Web indépendantes :

1. **SecureWeb**, l’application cible pédagogique. Elle dispose de ses propres pages, utilisateurs, fonctions d’administration, protections activables et base SQLite. Elle fonctionne sans le Lab.
2. **Security Lab**, l’interface de conduite des campagnes. Elle joue des scénarios HTTP contre une cible strictement locale, montre leur déroulement, mesure le comportement HTTP et conserve les rapports JSON, exportables en PDF.

L’interconnexion d’exécution est HTTP sur la boucle locale. Le Lab ne lit ni le fichier SQLite de SecureWeb ni son journal interne, et ne change pas lui-même les réglages de défense. Pour comparer les protections, l’administrateur de SecureWeb les règle dans SecureWeb, puis l’opérateur lance une campagne dans le Lab.

Le scénario d’écriture S7 est une démonstration contrôlée : il cible exclusivement deux notes dédiées, appartenant au compte de test utilisé, tente de modifier le champ `notes.body`, capture les valeurs avant/pendant/après, puis tente de restaurer les notes. Aucune cible autre que `localhost`, `127.0.0.1` ou `::1` en HTTP n’est autorisée par le moteur.

## 2. Contexte et problème à résoudre

Le projet doit permettre de comprendre concrètement ce qu’une stratégie de sécurité change dans une application Web. Une simple liste de protections est insuffisante : il faut pouvoir provoquer un scénario de démonstration, observer les requêtes et les réponses réellement échangées, vérifier les protections, consulter les métriques et conserver une preuve lisible.

Il faut également que la cible soit utilisable comme application autonome : accès des utilisateurs, gestion de notes/commentaires, administration des comptes et configuration des protections ne doivent pas être subordonnés au Lab.

## 3. Objectifs

### 3.1 Objectifs métier et pédagogiques

- **OBJ-01** : fournir une application cible fonctionnelle, utilisable séparément du Lab.
- **OBJ-02** : proposer des comptes et des données fictives immédiatement utilisables pour l’apprentissage.
- **OBJ-03** : permettre à un administrateur de gérer les comptes et les huit stratégies de défense.
- **OBJ-04** : proposer une interface Lab séparée, avec exécution et progression d’une campagne dans l’interface.
- **OBJ-05** : montrer les étapes et les échanges HTTP avec horodatage, méthode, chemin, code de réponse, durée et volume.
- **OBJ-06** : comparer le résultat des scénarios avec protections activées et désactivées.
- **OBJ-07** : mesurer les performances observables par HTTP sans prétendre mesurer les ressources internes du processus cible.
- **OBJ-08** : produire un rapport détaillé consultable et téléchargeable en PDF.
- **OBJ-09** : réaliser une modification pédagogique bornée et tenter sa restauration automatique.
- **OBJ-10** : protéger les utilisateurs et les systèmes non visés en limitant les attaques à une application locale autorisée.

### 3.2 Indicateurs de réussite du projet

- Un nouveau poste Windows peut démarrer SecureWeb et le Lab séparément à l’aide de leurs scripts `.bat`.
- SecureWeb peut être utilisée lorsque le Lab est arrêté.
- Le Lab refuse une cible Internet ou une adresse non locale.
- Une campagne fournit un verdict pour chacun des scénarios, un résultat pour le trafic légitime, les métriques et une trace HTTP.
- Une campagne réussie produit un rapport JSON consultable et un PDF téléchargeable.
- Le test S7 indique sans ambiguïté si la valeur cible a changé et si les données de démonstration ont été restaurées.
- Les tests automatiques des deux applications passent.

## 4. Parties prenantes, acteurs et responsabilités

| Acteur | Application utilisée | Responsabilités | Droits principaux |
|---|---|---|---|
| Visiteur | SecureWeb | Découvrir l’application et ouvrir la page de connexion | Pages publiques seulement |
| Utilisateur de démonstration | SecureWeb | Se connecter, gérer ses notes et commentaires, changer son mot de passe | Ressources propres et actions utilisateur |
| Administrateur SecureWeb | SecureWeb | Gérer les comptes, rôles, suspensions, mots de passe, commentaires et défenses | Fonctions d’administration après authentification |
| Opérateur du Lab | Security Lab | Choisir une cible locale, renseigner un compte de test, lancer une campagne, consulter/exporter un rapport | Interface de campagne et rapports présents dans le Lab |
| Moteur de scénarios | Security Lab | Exécuter des requêtes HTTP et calculer les résultats/métriques | Client automatisé; pas d’accès direct à SQLite |
| Attaquant simulé | Scénarios du Lab | Représenter le comportement d’attaque dans un cas de test | Ce n’est pas un utilisateur ou service supplémentaire installé |

L’administrateur de SecureWeb et l’opérateur du Lab peuvent être la même personne physique, mais leurs actions et interfaces restent distinctes.

## 5. Périmètre fonctionnel

### 5.1 Inclus

- Application Flask SecureWeb et interface utilisateur en français.
- Base SQLite persistante propre à SecureWeb.
- Connexion, déconnexion, compte et changement de mot de passe.
- Notes privées, commentaires, recherche, fonctions d’administration.
- Huit protections réglables individuellement ou en groupe.
- Notes de démonstration `LAB-DEMO-SOURCE` et `LAB-DEMO-TARGET` par compte initial.
- Interface Web Security Lab sur un port distinct.
- Campagne de scénarios HTTP et affichage progressif dans une console intégrée.
- Restrictions de cible à HTTP et boucle locale.
- Rapport JSON détaillé, métriques de performance HTTP, rapport HTML et PDF.
- Scripts Windows de démarrage autonome des deux processus.
- Tests automatiques fonctionnels et d’intégration.

### 5.2 Exclusions pour cette version

- Tests contre Internet, une adresse publique, un réseau d’entreprise ou un domaine non local.
- Exécution de commandes arbitraires du système d’exploitation dans le terminal visuel du Lab.
- Terminal système interactif ou shell ouvert au navigateur.
- Écriture sur des tables ou champs arbitraires choisis par l’opérateur.
- Exploitation de services tiers, scan général de ports, déni de service ou charge de stress.
- Lecture directe des tables, du journal privé ou des fichiers internes de SecureWeb par le Lab.
- Mesure CPU/RAM du processus SecureWeb, de la machine ou de son système d’exploitation.
- Mise en production, multi-tenant, accès à distance, haute disponibilité, sauvegarde centralisée ou fédération d’identités.
- Garantie de compatibilité avec un navigateur, OS ou serveur autre que ceux vérifiés dans le périmètre pédagogique local.

## 6. Hypothèses et contraintes

| ID | Hypothèse ou contrainte |
|---|---|
| H-01 | Le déploiement de référence est Windows avec Python installé et PowerShell disponible. |
| H-02 | Les deux applications écoutent par défaut sur l’interface loopback; SecureWeb sur `127.0.0.1:8765`, Lab sur `127.0.0.1:8770`. |
| H-03 | Les données d’exemple sont fictives et réservées aux démonstrations. |
| H-04 | Le Lab envoie des requêtes HTTP applicatives; ses statistiques sont celles observables à partir des réponses. |
| H-05 | Les réglages de sécurité sont persistés dans la base de SecureWeb. |
| H-06 | Les campagnes et leurs rapports sont conservés sous forme JSON dans `weblab/results/`. |
| H-07 | Une campagne S7 doit disposer des deux notes spéciales du compte utilisé. Si elles ne sont pas visibles, elle doit terminer en état indéterminé plutôt que d’inventer une cible. |
| H-08 | Les mots de passe initiaux sont réservés au premier démarrage de démonstration et doivent être changés pour une utilisation durable. |
| H-09 | Les tests d’intégration peuvent créer leurs propres bases temporaires; ils ne doivent pas exécuter les scénarios sur des comptes/données réels. |

## 7. Architecture générale

```mermaid
flowchart TB
    U[Utilisateur SecureWeb] -->|HTTP :8765| SW[SecureWeb Flask]
    A[Admin SecureWeb] -->|HTTP :8765| SW
    O[Opérateur Lab] -->|HTTP :8770| LI[Interface Lab Flask]
    LI --> Q[Flux de campagne en mémoire]
    Q --> E[Moteur HTTP de scénarios]
    E -->|HTTP local uniquement| SW
    SW --> DB[(SQLite SecureWeb)]
    SW -. journal si actif .-> LOG[(security.log)]
    E --> JR[(Rapports JSON)]
    LI --> JR
    JR --> PDF[Export PDF à la demande]
```

### 7.1 Frontières de responsabilité

- **SecureWeb** possède les comptes, contenus, sessions, états de défense, vues et règles d’autorisation.
- **Lab** possède les paramètres de campagne, le moteur de tests, les traces HTTP capturées, les métriques et les rapports.
- Le moteur observe la cible par HTTP comme le ferait un client Web. Il ne connaît pas le chemin de la base de données cible.
- L’administrateur active ou désactive les stratégies dans SecureWeb; le moteur se contente d’observer les effets.
- L’interface Lab et l’application cible ont des processus, dépendances, ports et responsabilités distincts.

### 7.2 Ports et démarrage

| Service | Dossier | Script | Port par défaut | URL locale |
|---|---|---|---:|---|
| SecureWeb | `Scrt/SecureWeb` | `start_secureweb.bat` | 8765 | `http://127.0.0.1:8765` |
| Lab | `Scrt/weblab` | `start_lab.bat` | 8770 | `http://127.0.0.1:8770` |

Chaque script se place dans son dossier, prépare un `.venv` local au projet s’il manque, vérifie/installe ses dépendances et attend le endpoint `/health`. Chaque service conserve sa propre fenêtre console. Si le port répond avec un autre service ou une ancienne version, le script Lab doit afficher une erreur explicite plutôt que connecter la mauvaise interface.

## 8. Spécifications fonctionnelles de SecureWeb

### 8.1 Pages et navigation

| ID | Page / fonction | Accès | Règle attendue | État constaté |
|---|---|---|---|---|
| SW-F01 | Tableau de bord `/` | Public | Présenter l’application et l’état synthétique des protections/comptes | En place |
| SW-F02 | Connexion `/login` | Public | Authentifier un compte actif; afficher un message générique en cas d’échec | En place |
| SW-F03 | Déconnexion `/logout` | Connecté, POST | Invalider la session serveur si la stratégie de session est active; effacer le cookie de session | En place |
| SW-F04 | Notes `/notes` | Connecté | Lister les notes du propriétaire et permettre ajout/édition/suppression | En place |
| SW-F05 | Commentaires `/comments` | Connecté | Afficher le fil et publier un texte; protéger les écritures par CSRF selon réglage | En place |
| SW-F06 | Compte `/account` | Connecté | Changer son mot de passe avec confirmation et longueur minimale de 8 | En place |
| SW-F07 | Recherche `/search` | Public | Rechercher des noms de comptes; utiliser une requête paramétrée si la défense est active | En place |
| SW-F08 | Administration `/admin` | Admin actif | Montrer les totaux comptes actifs et défenses | En place |
| SW-F09 | Utilisateurs `/admin/users` | Admin actif | Créer, modifier, suspendre, supprimer, changer rôle et réinitialiser mot de passe | En place |
| SW-F10 | Sécurité `/admin/security` | Admin actif | Activer chaque défense, toutes les défenses ou les désactiver toutes | En place |
| SW-F11 | Modération de commentaire | Admin actif | Supprimer un commentaire avec POST/CSRF selon réglage | En place |
| SW-F12 | Santé `/health` | Public, machine | Retourner `{ "status": "ok" }` lorsque le serveur cible répond | En place |

### 8.2 Comptes initiaux et données de démonstration

Au premier démarrage, la base est initialisée avec les comptes fictifs suivants :

| Identifiant | Mot de passe initial | Rôle | Notes de démonstration |
|---|---|---|---|
| `admin` | `admin123` | admin | note d’accueil, SOURCE et TARGET |
| `alice` | `alice123` | user | note d’accueil, note privée, SOURCE et TARGET |
| `bob` | `bob123` | user | note d’accueil, note privée, SOURCE et TARGET |

Chaque compte initial reçoit notamment `LAB-DEMO-SOURCE` et `LAB-DEMO-TARGET`. Elles fournissent une source d’écriture et une valeur cible pour S7. Les seedings sont idempotents et associés à la marque de migration `demo_data_v2`; l’initialisation ne doit pas recréer un compte supprimé ni reconstituer des contenus supprimés au redémarrage. Des commentaires d’exemple sont également ajoutés au premier seed.

**Règle de documentation importante :** mots de passe du tableau ci-dessus = identifiants de démonstration, pas des secrets de production. Le système ne doit pas conserver les mots de passe dans les rapports ou la console Lab.

### 8.3 Gestion des notes

- Une note a un identifiant, un contenu et un propriétaire logique (`user_id`).
- L’ajout refuse un contenu vide après suppression des espaces et limite le contenu à 1 000 caractères.
- L’édition se fait via POST sur `/notes/<id>/edit`, avec le contenu limité à 1 000 caractères.
- La suppression se fait via POST sur `/notes/<id>/delete`.
- Lorsque `owner_authz` est actif, lecture, édition et suppression doivent être limitées au propriétaire.
- Lorsque `param_queries` est actif, les valeurs SQL sont transmises comme paramètres.
- Le contrôle d’édition ordinaire d’une note appartenant à un autre utilisateur est couvert par un test.
- Les identifiants de notes peuvent être montrés dans le HTML à titre de diagnostic; ils ne constituent pas une autorisation.
- Le marqueur SOURCE/TARGET ne crée pas de lien spécial entre SecureWeb et Lab. SecureWeb reste un produit utilisable indépendamment.

### 8.4 Comptes et règles d’administration

- Un nom d’utilisateur créé/modifié doit avoir de 3 à 30 caractères et contenir lettres, chiffres ou `_` selon la validation actuelle.
- Le nom est unique.
- Un nouveau mot de passe ou mot de passe administrativement réinitialisé doit compter au moins 8 caractères.
- Le rôle doit appartenir à `user` ou `admin`.
- Un compte suspendu ne peut pas se connecter; suspendre un compte retire ses sessions serveur.
- Un administrateur ne peut pas suspendre ou rétrograder son propre compte.
- Le système doit conserver au moins un administrateur actif.
- Un administrateur ne peut pas supprimer son propre compte.
- La suppression d’un utilisateur nettoie explicitement ses notes et ses sessions; le comportement de suppression des commentaires historiques dépend du fait que ceux-ci ne portent que le nom d’utilisateur et doit être traité comme tel.
- Les actions d’administration sont réservées à un rôle `admin` authentifié. Une tentative d’accès sans droit renvoie 401 si non authentifié, 403 si authentifié sans privilège.

### 8.5 Commentaires

- Un utilisateur connecté peut publier un contenu limité à 500 caractères.
- Les commentaires sont visibles dans le fil commun, classés par ordre décroissant d’identifiant.
- Le nom d’utilisateur auteur est conservé comme texte dans la table `comments`.
- Le rendu doit échapper le texte si `escape_output` est actif.
- Un administrateur peut supprimer un commentaire.
- Les commentaires de test créés par S3, S4 ou L1 peuvent rester dans la base : le Lab ne réinitialise pas les données. Les futures versions devraient taguer les données de campagne pour permettre un nettoyage explicite sans toucher aux contenus humains.

## 9. Stratégies de défense

Les huit réglages sont stockés dans `security_settings`, chacun sous une clé unique et un booléen `enabled`. Ils sont activés par défaut à l’initialisation.

| Clé | Nom | Comportement attendu quand actif | Scénario surtout associé | Limite/état actuel |
|---|---|---|---|---|
| `hash_passwords` | Hachage des mots de passe | Utiliser un hachage scrypt avec sel lors de la création/changement; reconnaître et vérifier les hachages existants | S1, inspection pédagogique | Lorsqu’elle est coupée, les changements peuvent stocker le secret en clair; réservé à la démonstration isolée |
| `rate_limit_login` | Limitation de connexion | Au-delà de 5 tentatives en 60 secondes, retourner HTTP 429 | S1 | Compteur actuellement lié à la session cliente; pas un système global de protection contre attaque distribuée |
| `param_queries` | Requêtes paramétrées | Séparer les valeurs de la structure SQL | S2, S7 et recherche | Mode désactivé volontairement vulnérable à des fins de test |
| `escape_output` | Échappement des sorties | Afficher les contenus comme texte inerte et non comme HTML actif | S3 | Le scénario insère un marqueur HTML inoffensif; aucune charge JavaScript n’est nécessaire |
| `csrf_tokens` | Protection CSRF | Exiger un jeton de formulaire comparé en temps constant sur les actions protégées | S4 et formulaires POST | Si coupée, les actions de démonstration deviennent testables sans jeton |
| `owner_authz` | Contrôle de propriété | Restreindre les opérations sur les notes au compte connecté | S5 et éditions/suppressions | Le scénario IDOR identifie la note privée Bob par un contenu témoin |
| `secure_sessions` | Sessions protégées | Enregistrer une session serveur avec SID opaque, échéance de 1 800 s et révocation à la déconnexion; utiliser HttpOnly/SameSite | S6 | Les drapeaux dépendent du réglage; l’application est HTTP local et ne configure pas Secure cookie pour HTTPS |
| `security_logging` | Journalisation sécurité | Écrire certains événements à `SecureWeb/data/security.log` | Observabilité | Le Lab ne consulte pas le journal et ne calcule donc pas de taux de détection interne |

L’interface admin permet les opérations : **enregistrer les états sélectionnés**, **tout activer**, **tout désactiver**. La configuration doit persister après redémarrage. Les comparaisons « tout activé / tout désactivé » doivent être faites en environnement isolé; ce mode n’est pas destiné à protéger une application exposée.

## 10. Spécifications fonctionnelles du Lab

### 10.1 Interface et campagne

- **LAB-F01** : afficher une page d’accueil avec formulaire de campagne, cible locale par défaut, champs identifiant/mot de passe de test, état de campagne et historique récent.
- **LAB-F02** : vérifier le jeton CSRF du formulaire de lancement.
- **LAB-F03** : refuser l’URL si le schéma n’est pas `http`, si l’hôte est autre que `localhost`, `127.0.0.1` ou `::1`, ou si l’URL contient des identifiants intégrés.
- **LAB-F04** : refuser une seconde campagne lorsque l’une est déjà en cours.
- **LAB-F05** : lancer l’exécution en arrière-plan et retourner un identifiant/URL de flux.
- **LAB-F06** : diffuser les événements au navigateur en Server-Sent Events sans mise en mémoire cache.
- **LAB-F07** : afficher une commande visuelle de type terminal et les réponses du moteur. Ce terminal est un journal d’activité applicatif, **pas un shell système**.
- **LAB-F08** : tester `/health` de la cible avant les scénarios.
- **LAB-F09** : enregistrer le résultat JSON et donner un lien vers le rapport.
- **LAB-F10** : afficher l’historique des rapports JSON récents, le détail d’un rapport, puis proposer son export PDF.
- **LAB-F11** : rejeter un nom de rapport hors du dossier results, un fichier absent ou une extension non autorisée.

### 10.2 Scénarios de campagne

Les verdicts `réussi`/`bloqué` signifient respectivement que l’effet de test a été observé ou qu’il ne l’a pas été. `indéterminé` signifie que le prérequis ou l’observation n’a pas permis de conclure. Les libellés d’attaque ne signifient pas qu’une attaque a été lancée contre un système tiers.

| ID | Scénario | Précondition et action | Preuve observée | Défense associée |
|---|---|---|---|---|
| S1 | Brute force bornée | Essayer au plus 7 mots de passe prédéfinis contre le compte de test, ou s’arrêter sur HTTP 429 | Redirection/session obtenue ou dernier code et absence de session | `rate_limit_login`, démonstration de hachage indirecte |
| S2 | Injection SQL sur connexion | Envoyer une chaîne pédagogique `' OR '1'='1' -- ` dans le champ utilisateur | Statut HTTP de connexion | `param_queries` |
| S3 | XSS stocké, marqueur inerte | Se connecter; publier un élément HTML de diagnostic unique; relire le fil | Présence du marqueur brut ou absent/échappé | `escape_output` |
| S4 | CSRF sans jeton | Se connecter; poster un commentaire unique sans jeton | Redirection/acceptation ou HTTP 403 | `csrf_tokens` |
| S5 | IDOR | Se connecter comme le compte de test; demander `user_id=2`; chercher un contenu témoin privé de Bob | Contenu témoin divulgué ou absent | `owner_authz` |
| S6 | Réutilisation de session | Copier le cookie, se déconnecter avec la session originale, rejouer l’ancien cookie sur `/notes` | HTTP 200 ou rejet/non-authentifié | `secure_sessions` |
| S7 | SQLi écriture contrôlée | Utiliser les notes SOURCE et TARGET du compte fourni; injecter via l’édition HTTP ordinaire; relire puis tenter de restaurer | Valeurs avant, pendant, après et état `restored` | `param_queries`, `owner_authz`, `csrf_tokens` |
| L1 | Trafic légitime | Connexion valide, lecture notes/commentaires, publication d’un commentaire avec jeton CSRF | Pages lisibles et redirection attendue | Contrôle de faux positifs et fonctionnement légitime |

### 10.3 Règles précises de S7

1. S’authentifier avec le compte fourni par l’opérateur; ne pas utiliser un autre compte à son insu.
2. Charger la page `/notes` par HTTP et identifier l’ID propriétaire et les notes exactes dont le contenu commence par `LAB-DEMO-SOURCE:` et `LAB-DEMO-TARGET:`.
3. Si l’une des notes manque, si son propriétaire ne correspond pas ou si les IDs sont identiques, ne pas écrire; produire un résultat indéterminé.
4. Capturer le contenu initial des deux notes avant la requête mutante.
5. Envoyer une requête POST sur le formulaire `/notes/<source_id>/edit`, avec le jeton CSRF obtenu de la page, et une valeur unique `LAB-WRITE-*` dans le payload de démonstration.
6. Relire les notes par HTTP; capturer les valeurs pendant/après tentative. La cible n’est considérée modifiée que si son contenu contient le marqueur de campagne attendu.
7. Dans un bloc de nettoyage, relire la valeur courante puis restaurer les notes qui ont changé par le formulaire HTTP normal, en vérifiant ensuite leurs valeurs.
8. Si la restauration ne peut pas être confirmée, le verdict doit être `indéterminé`, l’erreur de restauration doit être visible dans la preuve et dans le rapport, et l’opérateur doit inspecter les notes démo avant de poursuivre.
9. Le rapport conserve le payload pédagogique, l’utilisateur de test, le nom du champ, les ID des deux notes et valeurs avant/pendant/après. Il ne conserve jamais le mot de passe.
10. L’attaque ne doit pas proposer de champ, table, base ou URL arbitraire dans l’interface.

### 10.4 Métriques du Lab

Toutes les métriques sont calculées depuis le temps de requête et la taille du contenu de réponse observés côté moteur.

| Métrique | Définition | Portée |
|---|---|---|
| Durée totale de campagne | Temps monotone entre le départ de `run()` et la fin | Campagne |
| Durée par scénario | Temps monotone encadrant le scénario | Scénario |
| Requêtes totales | Nombre d’appels HTTP suivis | Campagne/scénario |
| Requêtes avec réponse | Échantillons avec un code HTTP reçu | Campagne |
| Latence moyenne | Moyenne des durées des requêtes capturées | Campagne/scénario |
| p50, p95, maximum | Percentiles empiriques calculés sur l’échantillon trié | Campagne/scénario |
| Octets de réponse | Longueur des corps de réponses reçues; erreur réseau vaut zéro | Campagne/scénario |
| Débit requêtes/s | Nombre d’appels / durée de campagne en secondes | Campagne |
| Débit réponse KiB/s | Octets de réponse convertis en KiB / durée de campagne | Campagne |
| TSA | Taux de scénarios d’attaque dont l’effet a été observé | Campagne |
| TB | Taux de scénarios d’attaque bloqués | Campagne |
| TFP | Part des requêtes du scénario légitime qui ont été bloquées | Campagne |

**Limites d’interprétation :** TSA/TB/TFP dépendent des scénarios exécutés et des preuves programmées; ce ne sont pas une mesure exhaustive de sécurité. Les latences sont affectées par la machine, le navigateur n’est pas dans le chemin de mesure, et ce n’est pas un outil de charge. Pas de CPU, mémoire, I/O disque ni métrique de détection interne à la cible.

## 11. Rapports et export PDF

### 11.1 Rapport JSON

Un rapport de campagne contient au minimum : horodatage UTC, configuration, URL de base de cible, liste des résultats de scénarios, preuve textuelle, durée de scénario, nombre de requêtes et métriques de campagne. Lorsque disponibles, les scénarios portent des détails imbriqués et une liste `http_trace`.

Chaque trace HTTP documente : date UTC au format ISO, méthode, chemin avec query string si présente, note de contexte, durée en millisecondes, octets de réponse et code HTTP (ou `null` si échec réseau). Les corps des requêtes et les mots de passe sont volontairement exclus.

Les données spécifiques de mutation S7 comprennent l’utilisateur, le champ, les identifiants SOURCE/TARGET, le payload contrôlé, les valeurs avant/pendant/après, `restored` et l’erreur si la restauration a échoué.

### 11.2 Rapport HTML

Le détail du rapport affiche les métriques, les résultats par scénario, le statut de restauration de la mutation, les valeurs de comparaison et la chronologie des requêtes. Les contenus doivent être échappés par le moteur de templates afin que les preuves ne soient pas interprétées comme du HTML.

### 11.3 PDF

- Téléchargement depuis le lien **Exporter en PDF** du rapport.
- Type MIME `application/pdf` et nom de fichier basé sur le rapport JSON.
- Format prévu : A4 paysage pour les tableaux de trace.
- Inclure date/heure, cible locale, configuration, métriques de sécurité et de performance, verdicts, preuves, mutation S7 et état de restauration, trace HTTP détaillée.
- Ne pas inclure les mots de passe ni le contenu brut des corps HTTP.
- Le PDF est généré à la demande depuis le JSON; il n’est pas une seconde source de données.

## 12. Modèle de données et dictionnaire

### 12.1 MCD SecureWeb

```mermaid
erDiagram
    USERS ||--o{ NOTES : "user_id logique"
    USERS ||--o{ ACTIVE_SESSIONS : "user_id logique"
    USERS {
        int id PK
        string username UK
        string password
        string role
        boolean is_active
    }
    NOTES {
        int id PK
        int user_id
        string body
    }
    COMMENTS {
        int id PK
        string username
        string body
    }
    ACTIVE_SESSIONS {
        string sid PK
        int user_id
        float expires_at
    }
    SECURITY_SETTINGS {
        string setting_key PK
        boolean enabled
    }
    APP_META {
        string meta_key PK
        string value
    }
```

**État SQL constaté :** les colonnes `notes.user_id` et `active_sessions.user_id` sont des références logiques sans déclaration de contrainte FK dans le DDL actuel. `comments.username` n’est pas lié par contrainte à `users.username`. Les suppressions nettoient explicitement notes et sessions dans l’action d’administration. Une évolution recommandée est d’activer les contraintes étrangères SQLite et de décider si les commentaires doivent référencer l’ID auteur ou préserver un nom historique.

### 12.2 Entités

| Entité | Champs et règles |
|---|---|
| `users` | `id` PK entière; `username` unique; `password`; `role`; `is_active` booléen 0/1. Le DDL ne fixe actuellement pas `NOT NULL` pour tous les champs. |
| `notes` | `id` PK; `user_id` propriétaire logique; `body` texte. Le code limite les créations/éditions Web à 1 000 caractères. |
| `comments` | `id` PK; `username` texte auteur; `body` texte, longueur maximale de saisie 500 caractères. |
| `active_sessions` | `sid` clé primaire; `user_id`; `expires_at` epoch numérique; durée initiale 1 800 secondes. |
| `security_settings` | `setting_key` clé primaire parmi les 8 clés de défense; `enabled` entier booléen. |
| `app_meta` | marqueurs de seed/migration empêchant le réamorçage global à chaque redémarrage. |
| Rapport JSON | fichier par campagne, résultats imbriqués, métriques et traces; aucun moteur SQL dédié au Lab. |

## 13. Exigences non fonctionnelles

| ID | Domaine | Exigence |
|---|---|---|
| NFR-01 | Séparation | Chaque application peut démarrer et fonctionner sans l’autre, hors campagne qui requiert la cible. |
| NFR-02 | Sécurité d’exécution | La cible du moteur est strictement locale et HTTP; refuser les autres schémas/hôtes. |
| NFR-03 | Autorisation | Toutes les routes d’administration exigent un compte actif de rôle admin. |
| NFR-04 | Confidentialité | N’inscrire aucun secret utilisateur dans les logs, événements, rapports HTML/JSON/PDF ou traces de requête. |
| NFR-05 | Protection CSRF | Toutes les mutations de données et de configuration doivent être POST et exiger un jeton quand la stratégie est active. Les mutations de sécurité d’administration doivent conserver une barrière CSRF de gestion, même en scénario de défense désactivée, ou rester explicitement limitées au lab isolé. |
| NFR-06 | Stockage des mots de passe | Hachage scrypt avec sel quand la stratégie de hachage est activée; comparer au moyen des helpers de sécurité; aucune réversibilité. |
| NFR-07 | Maintenabilité | Séparer les vues, logique de scénario, génération PDF et accès aux données en modules de responsabilité claire. |
| NFR-08 | Observabilité | Les événements de sécurité internes sont conditionnels au réglage; les traces de campagne côté Lab sont explicites et consultables. |
| NFR-09 | Performance mesurée | Mesurer de façon monotone les temps et conserver les unités; ne pas présenter ces chiffres comme un benchmark de charge. |
| NFR-10 | Compatibilité | Lancer depuis un chemin contenant des espaces et sans activation manuelle du venv grâce aux scripts `.bat`. |
| NFR-11 | Résilience | Erreur cible, timeout et erreur d’export doivent afficher une explication compréhensible et préserver le rapport déjà généré si possible. |
| NFR-12 | Rapport | Le PDF doit rester lisible avec des chemins longs, des caractères accentués, des preuves étendues et plusieurs pages. |
| NFR-13 | Persistance | Réglages et données cible persistent au redémarrage; rapports sont conservés comme JSON locaux. |
| NFR-14 | Isolation des tests | Tests automatisés utilisent `tmp_path` ou bases temporaires et n’effacent pas la base utilisateur. |
| NFR-15 | Accessibilité de base | Formulaires avec libellés explicites, messages de validation visibles, navigation clavier exploitable et contraste suffisant; audit complet à programmer. |

## 14. Règles de validation, messages et erreurs

| Situation | Traitement attendu |
|---|---|
| Mot de passe trop court | Refuser et indiquer la longueur minimale de 8 caractères. |
| Confirmation différente | Refuser le changement de mot de passe sans modifier la valeur enregistrée. |
| Nom d’utilisateur invalide ou dupliqué | Conserver les données; afficher une erreur au formulaire administrateur. |
| Dernier administrateur actif rétrogradé/suspendu | Refuser l’opération et préserver au moins un admin actif. |
| Utilisateur non authentifié sur une route privée | Retourner 401 / présenter l’action de connexion selon l’écran. |
| Utilisateur sans rôle admin sur route admin | Retourner 403 et ne pas effectuer de mutation. |
| Jeton CSRF absent/invalide alors que défense active | Refuser la requête avec 403 et ne pas modifier la donnée. |
| Cible Internet ou hostname non permis | Refuser le lancement côté serveur avec HTTP 400 et message de cible refusée. |
| Campagne en cours | Refuser la nouvelle campagne avec HTTP 409 et message explicite. |
| Cible hors ligne ou `/health` en timeout | Arrêter la campagne, afficher l’erreur dans le flux, ne pas fabriquer de rapport de réussite. |
| Notes S7 absentes/ambiguës | Ne pas écrire; produire `indéterminé` avec la cause. |
| Restauration S7 non confirmée | Verdict `indéterminé`, avertissement clair, enregistrement des valeurs observées; contrôle manuel requis. |
| Rapport JSON absent ou chemin invalide | Répondre 404 sans exposer des fichiers hors du répertoire results. |
| Génération PDF indisponible | Afficher/retourner une erreur exploitable; conserver le JSON pour nouvelle tentative. |

## 15. Cas d’utilisation détaillés

### UC-01 — Utiliser SecureWeb comme utilisateur

**Acteur principal :** utilisateur de démonstration.  
**Préconditions :** SecureWeb démarrée; compte existant et actif.  
**Déclencheur :** accès à la page de connexion.

1. L’utilisateur ouvre `/login` et reçoit le formulaire et son jeton CSRF.
2. Il envoie son nom et mot de passe.
3. SecureWeb vérifie l’existence, l’état actif, le mot de passe et les stratégies courantes.
4. En cas de succès, une session est établie et l’utilisateur est redirigé vers `/notes`.
5. Il consulte, crée, modifie ou supprime ses notes; chaque mutation respecte les règles CSRF et propriété actives.
6. Il peut ouvrir le fil, publier un commentaire et changer son mot de passe.
7. À la déconnexion, la session est effacée et, si applicable, révoquée côté serveur.

**Alternatives :** identifiants invalides → message d’erreur; compte suspendu → refus; limite atteinte → HTTP 429; session expirée → ressource privée inaccessible.

**Postconditions :** seules les modifications valides sont persistées; un secret n’apparaît pas dans les pages ni les rapports Lab.

### UC-02 — Administrer SecureWeb

**Acteur principal :** administrateur actif.  
**Préconditions :** connexion réussie avec rôle admin; jeton CSRF accessible.

1. Ouvrir Administration.
2. Consulter total des comptes, comptes actifs et protections actives.
3. Créer un utilisateur en spécifiant nom, rôle et mot de passe temporaire; ou modifier rôle/état; réinitialiser le mot de passe; supprimer un compte.
4. Pour suspendre/supprimer, respecter la règle de dernier administrateur et l’interdiction de modifier son propre privilège admin.
5. Ouvrir Stratégies de défense et modifier une ou plusieurs options, ou utiliser tout activer/tout désactiver.
6. Enregistrer; les réglages sont persistés dans SQLite.

**Postconditions :** les sessions d’un compte désactivé/réinitialisé sont révoquées selon les opérations documentées; le nouvel état est visible après rechargement et redémarrage.

### UC-03 — Lancer une campagne et examiner un rapport

**Acteur principal :** opérateur du Lab.  
**Préconditions :** SecureWeb démarrée si elle est la cible; Lab démarré; compte utilisateur de test actif; cible autorisée.

1. Ouvrir le tableau de bord sur le port 8770.
2. Saisir cible, utilisateur et mot de passe de test.
3. Le Lab vérifie le jeton, la forme de l’URL, l’hôte et qu’aucune campagne ne tourne déjà.
4. Le Lab vérifie `/health`; en cas d’échec, il signale l’impossibilité d’atteindre la cible.
5. L’opérateur lance la campagne et voit les événements du flux s’afficher dans la console intégrée.
6. Le moteur exécute S1 à S7 puis L1, en enregistrant les appels HTTP et leurs mesures.
7. Les données du rapport JSON sont écrites dans `weblab/results/`.
8. L’opérateur ouvre le rapport HTML, compare scénarios/métriques/trace S7, puis télécharge le PDF si besoin.

**Alternative :** cible non locale → HTTP 400 sans émission de requête; campagne déjà en cours → HTTP 409; erreur réseau → campagne en erreur et trace d’échec sans donnée secrète.

### UC-04 — Comparer les défenses activées/désactivées

1. L’administrateur de SecureWeb choisit un état de protections dans son interface.
2. L’opérateur exécute la campagne et conserve son rapport.
3. L’administrateur change les réglages dans SecureWeb.
4. L’opérateur exécute une deuxième campagne avec le même compte et la même cible.
5. Les rapports sont comparés scénario par scénario et métrique par métrique.

Le moteur Lab ne désactive ni n’active les défenses. Il ne doit pas altérer la configuration cible à l’insu de l’administrateur.

### UC-05 — Tester une écriture contrôlée et restaurer la note

1. L’opérateur choisit un compte de démonstration légitime.
2. S7 récupère par HTTP les notes du compte et repère SOURCE/TARGET.
3. Le moteur mémorise les deux contenus initiaux.
4. Le moteur poste une valeur de test unique sur le formulaire d’édition standard de la note SOURCE.
5. Il relit le contenu de SOURCE et TARGET pour distinguer stockage littéral et effet d’injection sur TARGET.
6. Il tente la restauration par les mêmes routes d’application et relit les deux notes.
7. Le rapport consigne les valeurs et l’état `restored`.

**Postcondition attendue :** la valeur après le test est identique à la valeur initiale pour SOURCE et TARGET. En cas contraire, l’état est clairement signalé à l’opérateur et la campagne ne prétend pas que la restauration a réussi.

## 16. Sécurité et modèle de menace

### 16.1 Actifs à protéger

- Comptes, mots de passe et rôles.
- Notes privées et contenus de commentaires.
- État et persistance des défenses.
- Cookies, sessions et identifiants SID.
- Journaux d’événements de SecureWeb.
- Identifiants de connexion passés à une campagne.
- Rapports, traces, chemins de fichiers et preuves de mutation.
- Applications locales autres que la cible autorisée.

### 16.2 Menaces et mesures

| Menace | Mesure existante ou exigence |
|---|---|
| Injection SQL depuis les formulaires | Mode protégé avec paramètres; scénario pédagogique limité dans le mode vulnérable |
| Vol/divulgation de mot de passe | Hachage scrypt quand actif; masquage des secrets dans le flux; ne jamais écrire le mot de passe dans les rapports |
| Tentatives répétées | Limitation par fenêtre quand activée; scénario S1 borné à une liste finie |
| XSS stocké | Échappement configurable; payload du Lab est un marqueur HTML inerte |
| CSRF | Jeton de formulaire en comparaison temps constant quand activé |
| IDOR | Filtrage par propriétaire quand activé; preuve sur contenu de Bob dédié |
| Rejeu de session | Session serveur expirante et révocable quand activée |
| Élévation administrateur | Décorateurs auth/admin et contrôle de rôle |
| Attaque contre une autre machine | Allowlist loopback côté serveur, schéma HTTP et absence de shell système |
| Path traversal dans les rapports | Résolution du chemin et validation du dossier/extension avant lecture |
| Injection dans rapport/XSS de console | Rendu HTML échappé; payload traité comme texte dans les logs |
| Corruption d’une donnée S7 | Ciblage deux notes de démonstration uniquement, snapshot et restauration vérifiée |

### 16.3 Avertissement sur le mode vulnérable

La désactivation de stratégies intentionnellement vulnérables est réservée à la machine de démonstration isolée et à des comptes fictifs. Ne pas publier SecureWeb sur Internet, ne pas y charger des données personnelles et ne pas utiliser des mots de passe réels lorsque des protections sont désactivées.

## 17. Interface, ergonomie et contenu

### 17.1 Principes communs

- Interface en français avec libellés explicites et retours visibles après soumission.
- Navigation cohérente, distinction visuelle entre actions utilisateur, administration et laboratoire.
- Les actions destructives (suppression, suspension, désactivation des défenses) doivent être identifiables avant envoi; recommandation à confirmer : demander une confirmation de suppression/activation globale côté interface.
- Les erreurs doivent expliquer quoi corriger sans afficher trace Python, SQL complet ou secret.
- La console du Lab doit rester une console de journal applicatif; afficher `$ GET /...`, `$ POST /...`, code, durée, octets et contexte, sans donner à croire que l’utilisateur exécute des commandes OS.
- Les événements doivent rester lisibles lorsque la campagne comporte plusieurs dizaines de requêtes.

### 17.2 Écrans SecureWeb

1. Accueil/tableau de bord.
2. Connexion.
3. Liste/gestion de notes avec éditeur intégré.
4. Fil des commentaires.
5. Changement de mot de passe.
6. Administration synthétique.
7. Gestion des utilisateurs.
8. Configuration individuelle/groupe des stratégies.
9. Recherche.

### 17.3 Écrans Lab

1. Tableau de bord avec URL locale, champs identifiant/mot de passe de test et bouton d’exécution.
2. Console d’activité en flux.
3. Historique des campagnes locales.
4. Détail HTML : verdicts, preuves, métriques, mutation, chronologie HTTP.
5. Export PDF.
6. États d’attente, campagne en cours, terminée, erreur, cible inaccessible, cible non autorisée, restauration incertaine.

**À confirmer pour une évolution :** authentification propre à l’interface du Lab. À la version inspectée, l’interface Lab fournit CSRF au formulaire mais n’a pas de compte opérateur; elle est conçue pour être liée à localhost.

## 18. Installation, configuration, sauvegarde et exploitation

### 18.1 Installation/démarrage Windows

1. Installer une version Python 3 compatible disponible sur le PATH.
2. Depuis `Scrt/SecureWeb`, exécuter `.\start_secureweb.bat`.
3. Vérifier l’ouverture de `http://127.0.0.1:8765` et l’état `GET /health`.
4. Dans une autre fenêtre, depuis `Scrt/weblab`, exécuter `.\start_lab.bat`.
5. Vérifier `http://127.0.0.1:8770`.
6. Se connecter à SecureWeb comme admin et confirmer l’état des défenses.
7. Utiliser un compte fictif dans le Lab et une cible `http://127.0.0.1:8765`.

Les scripts installent les dépendances si elles manquent dans leur `.venv`. SecureWeb dépend de Flask; le Lab dépend de Flask, Requests et ReportLab. Les versions sont encadrées dans les fichiers `requirements.txt`. Les tests utilisent pytest.

### 18.2 Persistance et sauvegarde

- Base cible : `SecureWeb/data/secureweb.sqlite3`.
- Journal : `SecureWeb/data/security.log`.
- Rapports campagne : `weblab/results/*.json`.
- Le PDF est reproductible à partir d’un JSON tant que la version du générateur reste compatible.
- Sauvegarder SecureWeb par copie cohérente de la base lorsque l’application est arrêtée; ne pas supprimer la base pour « réinitialiser » sans sauvegarde préalable.
- Les rapports peuvent contenir notes de démonstration, valeur du payload et éléments de trace; protéger leur accès comme artefacts de test.

### 18.3 Arrêt et ports occupés

- Fermer la fenêtre console du service concerné pour l’arrêter.
- Les deux ports sont indépendants; SecureWeb peut rester lancée sans Lab.
- Si un port est pris, ne pas forcer la terminaison d’un PID inconnu. Identifier le service, arrêter le processus du projet s’il est bien reconnu ou choisir une configuration/port documenté.
- Les scripts vérifient `/health`; le Lab vérifie également le nom/version du service afin d’éviter le rattachement à une autre application sur le port 8770.

## 19. Stratégie de tests et critères d’acceptation

### 19.1 Tests unitaires et fonctionnels SecureWeb

- Pages publiques et endpoint santé répondent.
- Données initiales : trois comptes, notes, commentaires et huit défenses.
- Le seed n’annule pas une suppression métier au redémarrage.
- Connexion, création/suppression de notes et changement de mot de passe fonctionnent.
- Un utilisateur peut modifier sa propre note, pas celle d’un autre.
- L’admin peut créer, suspendre et supprimer un compte.
- Les défenses sont modifiables individuellement ou en bloc et persistent.
- Les pages admin restent inaccessibles à un utilisateur non administrateur.

### 19.2 Tests Lab

- Dashboard et console SSE présents.
- Une campagne stream ses étapes et enregistre un rapport.
- Une cible non locale est refusée.
- Le PDF renvoie `application/pdf` et commence par la signature `%PDF`.
- Une campagne complète contre SecureWeb, protections activées, bloque les scénarios de test et laisse passer L1.
- Une campagne complète, protections désactivées dans l’application cible par l’admin, rend les effets vulnérables observables et laisse passer L1.
- S7 restaure les deux notes et l’état avant/après est identique après le test.
- La trace S7 montre la cible mutée pendant une campagne vulnérable et son contenu inchangé en mode protégé.
- Les métriques sont présentes et les mots de passe ne figurent pas dans le JSON.
- Le rapport HTML et PDF d’une campagne complète contiennent la trace de mutation et la chronologie HTTP.

### 19.3 Tests d’acceptation manuels à ajouter/faire à chaque livraison

| ID | Procédure | Résultat attendu |
|---|---|---|
| AT-01 | Lancer uniquement SecureWeb | Accueil et login disponibles; aucune dépendance au Lab |
| AT-02 | Lancer uniquement le Lab | Interface disponible; la cible peut être signalée inaccessible sans bloquer le dashboard |
| AT-03 | Saisir `http://example.com` comme cible | Requête refusée sans tentative vers Internet |
| AT-04 | Lancer campagne sur cible stoppée | Erreur explicite, pas de faux rapport vert |
| AT-05 | Campagne avec protections ON | Chaque S1–S7 est bloqué ou explicitement indéterminé avec cause; L1 réussi |
| AT-06 | Désactiver tout via SecureWeb admin, refaire campagne | Effets de démonstration visibles; aucun changement de réglage par le Lab |
| AT-07 | Vérifier note SOURCE/TARGET après S7 | Valeur identique à la valeur d’avant; sinon erreur de restauration clairement signalée |
| AT-08 | Exporter PDF du rapport | PDF s’ouvre, accents lisibles, tables sans dépassement, nombres d’unités visibles |
| AT-09 | Inspecter rapport/logs | Aucun mot de passe, corps de formulaire d’authentification ou cookie de session |
| AT-10 | Redémarrer SecureWeb | Utilisateurs supprimés ne sont pas recréés automatiquement; réglages et données préservés |
| AT-11 | Ouvrir route admin en compte user | HTTP 403, aucun changement |
| AT-12 | Poster une mutation sans CSRF lorsque activé | HTTP 403, donnée inchangée |
| AT-13 | Occuper le port 8770 par un service avec `/health` incompatible | Le script Lab explique le conflit et ne prétend pas avoir démarré le Lab |
| AT-14 | Faire deux lancements concurrents de campagne | Le second reçoit conflit 409 et ne lance aucun second moteur |

**Derniers résultats connus dans cette session :** 8 tests SecureWeb réussis et 12 tests Lab réussis après l’ajout du parcours PDF sur campagne réelle. Ces résultats valident les suites automatiques, pas les tests manuels sur toutes les installations Windows possibles.

## 20. Critères de livraison

La livraison est acceptable lorsque :

1. Les deux scripts de démarrage fonctionnent chacun depuis un chemin contenant des espaces.
2. Les deux applications utilisent des processus, interfaces et ports séparés.
3. Les comptes de démonstration et la base sont créés lors du premier démarrage et restent persistants.
4. Toutes les routes privées appliquent l’authentification, le rôle et les contrôles de propriété attendus.
5. Les huit réglages sont visibles, ajustables et persistants.
6. Le moteur refuse toute cible hors loopback avant d’émettre une requête.
7. Les huit scénarios S1–S7/L1 produisent des traces interprétables sans divulgation de mots de passe.
8. S7 n’agit que sur les deux notes spéciales du compte désigné, capture avant/pendant/après et rend un statut de restauration vérifiable.
9. Le rapport JSON/HTML/PDF correspond au même résultat et les unités sont explicites.
10. Les suites automatiques passent; le document de livraison contient les commandes et les limites mesurées.

## 21. Risques, limites et recommandations

| Sujet | État / risque | Recommandation |
|---|---|---|
| Mot de passe par défaut | Secrets connus dans une démo | Changer admin au premier usage; ne pas réutiliser le compte ailleurs |
| Mode défense désactivée | L’application devient intentionnellement vulnérable | Lier au loopback; n’utiliser que des données fictives; afficher un avertissement visible |
| SQLite sans FK déclarées | Intégrité référentielle assurée par code dans certaines actions, pas par moteur | Ajouter des FK et `PRAGMA foreign_keys=ON` avec migration et tests |
| Commentaires associés par nom | Renommage/suppression peut laisser un auteur historique | Décider de l’historisation et ajouter `user_id` nullable si nécessaire |
| Brute-force par session | Limitation dépend d’un client/cookie et ne couvre pas tous les attaquants | Documenter la portée; pour une application réelle utiliser limite partagée/IP et stockage robuste |
| Secure cookie | Secure désactivé pour HTTP local | Configurer HTTPS et cookie `Secure` dans tout déploiement réseau |
| CSRF configurable | Désactivation requise pour démonstration mais risquée | Garder l’interface Lab isolée; une barrière administrative indépendante est recommandée |
| S7 restauration HTTP | Un arrêt brutal de cible ou panne réseau peut empêcher la remise en état | Mécanisme de compensation/récupération, vérification manuelle et bouton de revue des notes démo |
| Effets persistants S3/S4/L1 | Des commentaires uniques peuvent rester après la campagne | Ajouter un identifiant de campagne aux commentaires de test et une action de nettoyage sûre |
| Accès au Lab sans login | Service lié à localhost mais n’a pas d’auth opérateur | Ajouter authentification locale si exposition réseau envisagée |
| Rapports fichiers | Conservent des traces à long terme | Durée de conservation configurable, bouton supprimer rapport, permissions d’accès et sauvegarde |
| Mesure des performances | Seulement latence/débit des échanges HTTP séquentiels | Ne pas présenter comme stress test; documenter contexte de la machine |
| Confidentialité chemins | Les chemins/query sont rapportés | Ne jamais placer secret, token ou information personnelle dans un paramètre URL |
| Détail du payload S7 | Le payload fait partie de la démonstration | Le rendre inerte hors base locale; il ne doit pas permettre le choix d’une cible distante ou d’une table arbitraire |

## 22. Améliorations proposées, par priorité

### P0 — fiabilité des données et sécurité locale

- Ajouter une barrière d’administration CSRF non désactivable pour les routes de gestion des utilisateurs et des défenses.
- Activer les clés étrangères SQLite dans toutes les connexions et migrer les données sans perte.
- Durcir l’allowlist de cible : analyser l’IP résolue et refuser tout DNS/rebinding/non-loopback, conserver les redirections HTTP sur la même cible autorisée et empêcher les redirections hors loopback.
- Ajouter un bloc de récupération/alerte UI si une restauration S7 échoue ou si le serveur cible s’arrête avant la fin.
- Vérifier les logs/rapports contre les secrets; ajouter un test de non-divulgation.

### P1 — qualité d’usage et rapport

- Taguer les commentaires créés par une campagne et fournir un nettoyage ciblé, sans supprimer de commentaires utilisateur.
- Ajouter export d’un rapport depuis historique, filtres, suppression et conservation configurable.
- Ajouter comparaison de deux rapports « défenses activées » vs « désactivées » dans l’interface.
- Améliorer les états d’échec par scénario et rendre les preuves plus normalisées (valeur observée, preuve attendue, conclusion).
- Générer une page de garde PDF, index de campagne, pages numérotées et répétition d’en-tête des tableaux; vérifier visuellement un gros rapport multipage.

### P2 — fonctionnement et observabilité

- Ajouter configuration de port explicite, validation des collisions, et fichier `.env.example` pour secrets non démo.
- Ajouter authentification opérateur à l’interface Lab si une exposition réseau devient nécessaire.
- Ajouter audit d’accessibilité et tests visuels des principales pages.
- Ajouter mesures optionnelles CPU/RAM uniquement via agent local explicitement autorisé et séparé; ne pas les inférer des métriques HTTP.
- Ajouter scénarios complémentaires uniquement après analyse de sûreté et avec les mêmes bornes de cible et données fictives.

## 23. Glossaire

| Terme | Définition dans ce projet |
|---|---|
| Application cible | SecureWeb, application HTTP observée par le moteur du Lab |
| Lab | Interface et moteur qui orchestrent des scénarios HTTP locaux |
| Stratégie/défense | Réglage activable stocké dans `security_settings` |
| Campagne | Exécution complète de S1 à S7 et L1 sur une configuration actuelle de la cible |
| Scénario | Test unique qui envoie un groupe de requêtes et produit un verdict/preuve |
| Trace HTTP | Métadonnées temporelles de requête et réponse, sans corps de formulaire ni secret |
| IDOR | Accès à une ressource appartenant à un autre utilisateur par référence directe |
| XSS | Injection de contenu HTML/script; ici vérifiée au moyen d’un marqueur inerte |
| CSRF | Requête forcée depuis un contexte externe, atténuée par un jeton de formulaire |
| SQLi | Injection de syntaxe SQL dans une valeur lorsque les requêtes ne sont pas paramétrées |
| SOURCE / TARGET | Deux notes balisées servant de données de test contrôlées pour S7 |
| Restauration | Remise des valeurs initiales par les routes HTTP normales, puis vérification de leur égalité |
| TSA / TB / TFP | Taux observés des attaques réussies, attaques bloquées et requêtes légitimes bloquées |

## 24. Références du dépôt

- Architecture globale et diagrammes : `ARCHITECTURE_SECUREWEB_LAB.md`.
- Application cible : `SecureWeb/app.py`, `SecureWeb/templates/`, `SecureWeb/tests/test_app.py`.
- Modèle de données existant : `SecureWeb/docs/MCD.md`.
- Interface Lab et rapports : `weblab/lab_portal.py`, `weblab/lab_pdf.py`, `weblab/lab_templates/`.
- Moteur de campagne : `weblab/engine/runner.py`.
- Tests d’intégration Lab : `weblab/tests/test_lab_portal.py`.
- Instructions de démarrage : `SecureWeb/README.md`, `weblab/README.md`.
