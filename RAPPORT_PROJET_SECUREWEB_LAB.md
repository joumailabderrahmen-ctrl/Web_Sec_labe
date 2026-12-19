# Conception et évaluation d’un laboratoire local de démonstration des défenses des applications Web

## Pages préliminaires

### Page de garde

**Établissement :** [Nom de l’établissement]  
**Filière :** [Nom de la filière]  
**Projet de fin d’études :** [Année universitaire 2026–2027]  
**Réalisé par :** [Nom et prénom de l’étudiant]  
**Encadrant académique :** [Nom et qualité]  
**Encadrant professionnel :** [Nom et qualité, le cas échéant]  
**Organisme d’accueil :** [Nom de l’organisme, le cas échéant]  
**Date de soutenance :** [À compléter]

### Dédicaces

[EMPLACEMENT À PERSONNALISER PAR L’ÉTUDIANT — texte de dédicace]

### Remerciements

[EMPLACEMENT À PERSONNALISER — remercier les encadrants, le jury, l’établissement et l’organisme d’accueil selon la situation réelle. Ne pas conserver de nom ou d’organisme fictif.]

### Résumé

La sécurité des applications Web dépend de contrôles complémentaires portant sur l’authentification, les requêtes adressées à la base de données, le rendu des contenus, la protection des formulaires, les autorisations et les sessions. Ce projet réalise un environnement pédagogique local composé de deux applications indépendantes. SecureWeb est une application cible Flask avec une base SQLite, des comptes fictifs, des notes et commentaires, une administration et huit stratégies activables. Security Lab est une interface séparée qui adresse la cible par HTTP sur la boucle locale, diffuse les étapes de scénarios dans une console intégrée et enregistre des rapports JSON exportables en PDF.

La méthode repose sur une comparaison contrôlée avec les protections activées puis désactivées, sur cinq répétitions par configuration et une base temporaire réinitialisée pour chaque répétition. Sept scénarios de sécurité et un scénario de trafic légitime sont exécutés. Dans les mesures, les sept scénarios d’attaque sont bloqués à chaque répétition avec les protections actives, tandis que leur effet est observé lorsque celles-ci sont désactivées. Le trafic légitime est accepté dans les deux configurations. Le test d’écriture SQLi modifie la note cible uniquement dans la configuration vulnérable et restaure les valeurs dans les dix répétitions. La latence moyenne observée est de 49,54 ms en configuration protégée et 50,04 ms en configuration non protégée. Ces résultats décrivent ce banc d’essai local; ils ne constituent ni une preuve générale de sécurité ni un benchmark de production.

**Mots-clés :** sécurité Web, injection SQL, contrôle d’accès, test dynamique, laboratoire pédagogique, mesure HTTP.

### Abstract

Web application security relies on complementary controls for authentication, database queries, output rendering, form protection, authorization, and session management. This project implements a local educational environment composed of two independent applications. SecureWeb is a Flask target application backed by SQLite, with fictional accounts, notes and comments, an administration area, and eight configurable security defenses. Security Lab is a separate interface that communicates with the target over loopback HTTP, streams scenario steps to an embedded activity console, and stores JSON reports that can be exported as PDF.

The evaluation compares a protected configuration with a deliberately unprotected one. Five repetitions are conducted per configuration, each using a fresh temporary database. Seven security scenarios and one legitimate-traffic scenario are executed. In these measurements, all seven attack scenarios are blocked in every protected run, while their effects are observed when defenses are disabled. Legitimate traffic succeeds in both configurations. The controlled SQL injection write scenario changes the target demonstration note only in the vulnerable condition and restores the original note values in all ten runs. Mean HTTP request latency is 49.54 ms in the protected condition and 50.04 ms in the unprotected condition. These figures characterize this local test bench only; they are neither a general security guarantee nor a production benchmark.

**Keywords:** web application security, SQL injection, access control, dynamic testing, educational lab, HTTP measurement.

### Sommaire


### Liste des figures

Figure 1. Architecture logique et frontière de confiance.  
Figure 2. Modèle conceptuel des données de SecureWeb.  
Figure 3. Cycle d’une campagne du Lab.  
Figure 4. Page d’accueil de SecureWeb — capture à insérer.  
Figure 5. Espace notes de SecureWeb — capture à insérer.  
Figure 6. Administration des utilisateurs — capture à insérer.  
Figure 7. Réglages des stratégies de défense — capture à insérer.  
Figure 8. Tableau de bord du Lab — capture à insérer.  
Figure 9. Console d’exécution en direct — capture à insérer.  
Figure 10. Rapport HTML et trace S7 — capture à insérer.  
Figure 11. Rapport PDF exporté — capture à insérer.

### Liste des tableaux

Tableau 1. Besoins et objectifs du projet.  
Tableau 2. Correspondance des stratégies de défense.  
Tableau 3. Cartographie STRIDE.  
Tableau 4. Scénarios expérimentaux.  
Tableau 5. Résultats fonctionnels par configuration.  
Tableau 6. Résultats de performance HTTP.  
Tableau 7. Comparaison critique des approches connexes.

### Glossaire et acronymes

| Acronyme | Définition |
|---|---|
| API | Application Programming Interface, interface de programmation |
| CIA | Confidentialité, intégrité et disponibilité |
| CSF | Cybersecurity Framework du NIST |
| CSRF | Cross-Site Request Forgery, falsification de requête intersite |
| CWE | Common Weakness Enumeration, catalogue de faiblesses logicielles |
| F1 | Moyenne harmonique de la précision et du rappel |
| HTTP | Hypertext Transfer Protocol |
| IDOR | Insecure Direct Object Reference, accès indu par référence directe |
| IDS/IPS | Intrusion Detection/Prevention System |
| MITRE ATT&CK | Base de connaissances de tactiques et techniques adverses |
| OWASP | Open Worldwide Application Security Project |
| P50/P95 | 50e et 95e percentiles d’une série de latences |
| SQL / SQLi | Structured Query Language / injection SQL |
| STRIDE | Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege |
| TSA / TB / TFP | Taux d’attaques réussies / bloquées / faux positifs observés |
| WSTG | Web Security Testing Guide de l’OWASP |
| XSS | Cross-Site Scripting, injection de contenu exécutable dans une page |

## Introduction générale

### Contexte et motivation

Les applications Web traitent des identités, des contenus et des paramètres transmis par des clients qui ne doivent pas être considérés comme fiables. Une erreur dans la construction d’une requête SQL peut transformer une donnée en instruction. Un rendu HTML non encodé peut faire interpréter comme balisage un texte stocké. Une vérification d’autorisation incomplète peut permettre l’accès à une ressource d’un autre compte. Un jeton CSRF ou une session mal gérée peut également modifier le résultat d’une action utilisateur.

Le Top 10 OWASP 2025 place notamment le contrôle d’accès défaillant en A01, les erreurs de configuration en A02, les injections en A05 et les défaillances d’authentification en A07 [1]. Le NIST CSF 2.0 structure, pour sa part, les résultats de gestion du risque autour de six fonctions : Govern, Identify, Protect, Detect, Respond et Recover [2]. Ces cadres donnent des repères; ils ne remplacent pas l’analyse du périmètre réel.

Dans un contexte d’apprentissage, une démonstration doit rendre visibles les interactions et distinguer une réponse HTTP d’une mesure interne. Le projet répond à ce besoin par une application cible locale contrôlable et un moteur qui observe la cible à travers son interface HTTP normale.

### Problématique

**Comment construire un banc pédagogique qui démontre, de façon reproductible et réversible, l’effet de protections Web courantes, tout en séparant l’application cible du laboratoire et en produisant des preuves compréhensibles sans attaquer de systèmes externes ?**

Le problème est double. D’une part, une interface de démonstration doit comporter des fonctions applicatives réalistes, des comptes, des données et une administration. D’autre part, les scénarios doivent être exécutables et évaluables avec un périmètre strictement local, sans que le moteur lise les tables ou modifie la configuration de la cible en dehors des interfaces normales.

### Objectifs et contributions

| Réf. | Contribution réalisée | Élément vérifiable |
|---|---|---|
| C1 | Séparation entre application cible SecureWeb et interface Security Lab | Processus, ports, bases et responsabilités différents |
| C2 | Application cible avec comptes fictifs, données de démonstration et administration | Pages utilisateur, gestion de comptes et huit réglages |
| C3 | Campagne HTTP locale comportant sept scénarios de sécurité et un test légitime | Console SSE, requêtes HTTP et verdicts observés |
| C4 | Mutation SQLi contrôlée et restauration vérifiée | Notes SOURCE/TARGET et trace avant/pendant/après |
| C5 | Rapports JSON, détail HTML, export PDF et métriques HTTP | Rapports de campagnes et mesures reproductibles |

Le projet ne propose pas un nouvel algorithme de détection, un IDS/IPS, un WAF ou un modèle d’apprentissage automatique. Sa contribution est celle d’un prototype expérimental et pédagogique qui relie des contrôles applicatifs, des scénarios déterministes et une trace locale mesurable.

### Questions de recherche

- **RQ1 — Efficacité fonctionnelle :** les protections configurables changent-elles de façon observable le résultat des scénarios définis ?
- **RQ2 — Performance HTTP :** quelles latences, durées et volumes de réponse le banc local observe-t-il lorsque les protections sont activées ou désactivées ?
- **RQ3 — Positionnement comparatif :** en quoi le prototype se distingue-t-il d’un scanner automatisé ou d’une approche de détection par apprentissage automatique, et quelles comparaisons directes restent à réaliser ?

### Organisation du rapport

Le chapitre 1 présente le cadre conceptuel, normatif et les travaux connexes. Le chapitre 2 délimite le système, ses actifs, ses acteurs, ses menaces et son architecture. Le chapitre 3 décrit l’implémentation, le protocole expérimental et les résultats mesurés. Le chapitre 4 discute les compromis, limites, menaces à la validité et considérations éthiques. La conclusion répond aux questions de recherche et définit les perspectives. Les captures et pièces justificatives sont laissées sous forme d’emplacements à compléter dans les annexes.

## Chapitre 1 — État de l’art et travaux connexes

### Cadre conceptuel

La **sécurité applicative** regroupe les contrôles intégrés au cycle de conception, développement, déploiement et exploitation d’une application. La présente étude se concentre sur des contrôles d’authentification, d’autorisation, de gestion de session, de validation de jeton, d’encodage des sorties et de construction de requêtes SQL.

Une **injection SQL** survient lorsque des données non fiables influencent la syntaxe d’une commande SQL. L’OWASP recommande notamment de séparer la structure SQL des valeurs grâce aux requêtes paramétrées, et de ne pas considérer le filtrage de caractères comme une défense suffisante [3], [4]. La stratégie `param_queries` de SecureWeb illustre cette séparation, tandis que son mode désactivé construit volontairement certaines requêtes par concaténation.

Un **XSS stocké** se produit lorsqu’un contenu enregistré est ensuite rendu dans un contexte interprété par le navigateur sans encodage approprié. L’encodage doit être adapté au contexte de sortie; l’échappement HTML est préférable pour afficher un texte ordinaire [5]. Le scénario S3 utilise ici un marqueur HTML inerte afin d’observer l’encodage sans exécuter de script.

Une attaque **CSRF** pousse le navigateur d’une victime à envoyer une requête authentifiée non voulue. Le modèle de jeton synchronisé est une mesure largement recommandée par l’OWASP [6]. L’IDOR concerne l’accès à une ressource en changeant un identifiant ou paramètre sans vérifier l’autorisation propre à cette ressource. La gestion de session doit limiter durée et réutilisation des identifiants, et révoquer l’état côté serveur lorsque la session est invalidée.

### Cadres normatifs et techniques mobilisés

| Référentiel | Portée | Usage dans ce rapport | Ce que le projet ne prétend pas |
|---|---|---|---|
| OWASP Top 10:2025 | Sensibilisation aux risques applicatifs prioritaires | Relier accès, configuration, injection et authentification aux scénarios | Être certifié ou couvrir les dix catégories |
| OWASP WSTG | Guide de tests de sécurité Web | Structurer l’approche de test et l’observation des entrées/sorties [7] | Réaliser l’intégralité des tests WSTG |
| OWASP Cheat Sheets | Conseils de mise en œuvre | Paramétrage SQL, stockage de mots de passe, CSRF, XSS [3], [5], [6], [8] | Garantir à elle seule la conformité d’une application |
| NIST CSF 2.0 | Taxonomie de résultats de gestion de risque | Positionner protection, identification et observation du prototype [2] | Évaluer une organisation complète |
| MITRE ATT&CK | Connaissances de tactiques/techniques adverses | Situer conceptuellement l’exploitation d’applications exposées sous T1190 [9] | Assimiler le Lab à un moteur ATT&CK ou à un déploiement public |
| STRIDE | Catégorisation des menaces | Structurer la modélisation du chapitre 2 | Remplacer une analyse de risque métier complète |

MITRE ATT&CK décrit T1190 comme une technique d’accès initial par exploitation d’une application exposée. Le laboratoire, lui, est limité à une cible loopback et ne reproduit pas les conséquences d’une compromission d’hôte [9].

### Revue critique des travaux connexes (2022–2026)

Mehmood et Ijaz proposent une revue systématique de travaux sur les attaques SQLi, leurs variantes, les méthodes de détection et de prévention, en examinant une littérature couvrant 2016–2023 [10]. Cette revue est utile pour situer le caractère durable du problème, mais les techniques examinées diffèrent par leurs jeux de données, hypothèses d’accès et critères d’évaluation. Une moyenne agrégée entre ces études ne serait pas comparable à une campagne HTTP pédagogique sur une petite application SQLite.

Peralta-Garcia et al. étudient la détection SQLi dans des microservices au moyen de modèles supervisés. Leur jeu de données équilibré comprend 22 764 requêtes normales et anormales; leur étude compare arbre de décision, SVM et forêt aléatoire et rapporte des scores de précision, rappel et F1 dépendant de la séparation apprentissage/test [11]. Cette approche recherche une classification automatisée et nécessite des données étiquetées et un pipeline d’apprentissage. SecureWeb/Lab n’implémente ni classifieur ni corpus de payloads : son moteur exécute un petit ensemble de scénarios codés en dur et juge l’effet obtenu dans la cible.

Olsson et al. présentent Spider-Scents, un scanner gris qui s’appuie sur l’état de la base pour mettre en relation valeurs persistées et sorties Web non encodées. Sur douze applications, les auteurs rapportent une couverture de base plus élevée que trois scanners boîte noire comparés, ainsi que 85 vulnérabilités XSS stockées après analyse manuelle [12]. Cette approche est plus profonde pour les XSS dormants, mais elle nécessite un accès de type base de données que le Lab de ce projet exclut par conception. S3 vérifie seulement un parcours de publication/rendu HTTP connu.

Une étude IEEE de 2023 compare SQLMap, OWASP ZAP et Skipfish sur des applications prédéfinies de type DVWA, au moyen de critères de précision et de temps de réponse [13]. Elle illustre le benchmark de scanners, mais son protocole et ses outils ne sont pas exécutés dans ce projet. Il serait incorrect de comparer ses chiffres aux latences de SecureWeb : les applications, machines, versions, scénarios et définitions métriques ne sont pas alignés.

La littérature récente sur la détection par apprentissage met en évidence l’importance des jeux de données étiquetés, du protocole de séparation et des mesures précision/rappel/F1 [11]. Le présent prototype n’a pas de corpus de requêtes annotées ni d’étape de prédiction; il ne peut donc pas produire ces métriques de classification. De même, la comparaison avec un outil de référence n’est pas réalisée ici.

### Synthèse comparative

| Approche | Visibilité requise | Méthode | Forces | Limites par rapport à ce projet |
|---|---|---|---|---|
| SecureWeb + Lab | HTTP boîte noire pour le moteur; cible connue du développeur | Scénarios déterministes, réponses HTTP, trace, métriques | Simple à reproduire, données dédiées, mutation démonstrative restaurée | Faible couverture, un seul type de cible, pas de classification, pas de benchmark externe |
| OWASP WSTG | Boîte noire, grise ou blanche selon le test | Catalogue de tests et méthode manuelle/automatisée | Large couverture, objectifs et techniques documentés | Guide méthodologique, pas un moteur automatique ni une application cible |
| ZAP / scanners Web | Principalement boîte noire dynamique, selon configuration | Exploration, règles et tests actifs | Couverture plus large, usage sur plusieurs technologies | Paramétrage, faux positifs/négatifs, résultats dépendants de l’exploration |
| SQLMap | Tests spécialisés SQLi | Détection/exploitation automatisée SQLi | Spécialisation sur les injections SQL | Peut modifier/extraire des données; nécessite un périmètre de test autorisé |
| Modèles ML SQLi | Corpus étiqueté, parfois service d’inférence | Classification de requêtes | Peut classer des variantes présentes dans son domaine d’apprentissage | Dépendance aux données, dérive, biais, coût de maintien et évaluations non comparables |
| Spider-Scents | Accès base et application | Liaison grey-box entre état stocké et rendus | Bon ciblage de XSS stocké dormant | Accès interne à la base incompatible avec la frontière d’isolation du Lab |

### Positionnement

Le projet se positionne comme banc d’expérimentation pédagogique et non comme scanner de production. Il privilégie des résultats explicables : l’opérateur sait quelle requête HTTP a été envoyée, quel statut a été reçu, et quelle preuve a conduit au verdict. Cette lisibilité s’obtient au prix d’une faible généralisation et d’une couverture volontairement bornée.

## Chapitre 2 — Modèle de menace et conception

### Existant, périmètre et hypothèses de confiance

Le système comporte deux processus Flask. SecureWeb écoute sur `127.0.0.1:8765` et utilise `SecureWeb/data/secureweb.sqlite3`; le Lab écoute sur `127.0.0.1:8770` et conserve ses rapports sous `weblab/results/`. Le moteur envoie des requêtes HTTP à une cible dont l’hôte est limité à `localhost`, `127.0.0.1` ou `::1`. Les données des campagnes d’évaluation sont créées dans des bases temporaires.

**Hypothèses de confiance :** l’opérateur possède l’application locale et la cible; le compte de test est fictif; l’administrateur de SecureWeb décide lui-même de l’état des stratégies; le port n’est pas transféré vers une interface réseau externe; les redirections vers des hôtes distants ne font pas partie des scénarios mesurés et leur revalidation doit être durcie avant tout élargissement du périmètre; les rapports restent accessibles localement. Ces hypothèses ne valent pas pour un déploiement réseau.

### Profil de l’attaquant et niveau de connaissance

| Profil | Capacités modélisées | Niveau utilisé par l’essai |
|---|---|---|
| Utilisateur non authentifié | Envoyer des identifiants ou payloads à `/login` | Boîte noire pour S1/S2 |
| Utilisateur authentifié malveillant | Publier contenu, soumettre une requête sans jeton, modifier un identifiant de ressource | Boîte noire/grise pour S3 à S7 |
| Opérateur du Lab | Démarrer la campagne, connaître les champs du formulaire et le compte de test | Boîte grise : connaît l’interface, pas l’accès DB par le moteur |
| Développeur/évaluateur | Lire le code et connaître les clés de défense | Boîte blanche pour analyser le système, mais ce n’est pas la visibilité du moteur durant le test |

Le moteur est boîte noire vis-à-vis de SecureWeb : il ne se connecte pas à SQLite. Le protocole expérimental connaît toutefois la configuration choisie (défenses ON/OFF), ce qui en fait une comparaison contrôlée et non un audit aveugle.

### Actifs et objectifs CIAA

| Actif | Confidentialité | Intégrité | Disponibilité | Authenticité |
|---|---|---|---|---|
| Comptes et hachages | Empêcher la divulgation | Empêcher la modification non autorisée | Préserver la connexion | Distinguer l’utilisateur réel |
| Notes privées | Isoler par propriétaire | Protéger l’édition/suppression | Garder les fonctions disponibles | Associer à un compte |
| Commentaires | Confidentialité limitée, fil commun | Empêcher contenu/rendu non voulu | Maintenir le fil | Conserver l’auteur déclaré |
| Sessions | Protéger cookies/SID | Révoquer les sessions invalides | Maintenir accès légitime | Lier état serveur et compte |
| Réglages de défense | Visibles pour l’admin, pas secrets | Réserver l’édition à l’admin | Garder une configuration cohérente | Tracer l’acteur de modification |
| Rapports | Éviter secrets/données réelles | Garantir cohérence des traces | Disponibilité de l’export | Relier rapport et campagne |

### Cartographie STRIDE

| Catégorie | Exemple dans le périmètre | Contrôle ou observation |
|---|---|---|
| Spoofing (usurpation) | Deviner un mot de passe ou rejouer un cookie | Authentification, limitation, sessions; S1 et S6 |
| Tampering (altération) | Modifier une note par SQLi ou envoyer une action CSRF | Requêtes paramétrées, jeton CSRF, restauration S7 |
| Repudiation (répudiation) | Contester une modification ou une action admin | Journalisation optionnelle; limites d’audit discutées |
| Information Disclosure (divulgation) | Lire une note d’un autre utilisateur ou révéler des données par injection | Contrôle de propriété; S2/S5 |
| Denial of Service (indisponibilité) | Répéter les tentatives de connexion | Rate limit borné; aucune charge de déni de service n’est exécutée |
| Elevation of Privilege (élévation) | Accéder aux écrans admin depuis un compte utilisateur | Décorateur admin; tests d’accès |

### Architecture et flux de données

| Étape | Source → destination | Données échangées | Contrôle de frontière |
|---:|---|---|---|
| 1 | Navigateur → SecureWeb | Formulaires, cookies, réponses HTML | Serveur cible lié à loopback |
| 2 | SecureWeb → SQLite | Comptes, notes, commentaires, réglages, sessions | Connexion interne au processus cible |
| 3 | SecureWeb → security.log | Événements si `security_logging` actif | Fichier interne, non lu par le Lab |
| 4 | Navigateur → Lab | Formulaire de campagne avec cible et identifiants de test | CSRF du formulaire, allowlist côté serveur |
| 5 | Lab → SecureWeb | GET/POST ordinaires selon scénario | `checked_target`, HTTP et loopback |
| 6 | SecureWeb → Lab | Codes, corps HTML, tailles, délais | Moteur extrait uniquement les preuves attendues |
| 7 | Lab → JSON → PDF | Résultats, métriques, traces HTTP | Dossier `results`, validation de chemin, export à la demande |

**Figure 1 — Architecture logique et frontière de confiance.**

| Navigateur utilisateur/admin | SecureWeb Flask :8765 | SQLite SecureWeb | Lab Flask :8770 / moteur |
|---|---|---|---|
| Utilise pages et administration | Routes et protections; seul composant qui accède à la base | Comptes, notes, commentaires, réglages, sessions | Opérateur; rapport; moteur HTTP |
| ↔ HTTP local | ↔ SQL local | Aucune connexion depuis le Lab | ↔ HTTP local vers SecureWeb |

### MCD de SecureWeb

```text
USERS 1 ─── 0..N NOTES
USERS 1 ─── 0..N ACTIVE_SESSIONS
COMMENTS(username) : lien textuel, sans clé étrangère déclarée
SECURITY_SETTINGS : dictionnaire de huit états booléens
APP_META : marqueurs de seed et migrations
```

Les tables effectives sont `users(id, username, password, role, is_active)`, `notes(id, user_id, body)`, `comments(id, username, body)`, `active_sessions(sid, user_id, expires_at)`, `security_settings(setting_key, enabled)` et `app_meta(meta_key, value)`. Dans le DDL constaté, `user_id` constitue un lien logique mais aucune contrainte SQL `FOREIGN KEY` n’est déclarée. Cette distinction est importante pour l’intégrité référentielle.

**Figure 2 — Modèle conceptuel des données de SecureWeb.**

| Entité | Identifiant et attributs clés | Relation / règle |
|---|---|---|
| Utilisateur | id, username unique, password, role, is_active | Peut posséder notes et sessions |
| Note | id, user_id, body | Appartient logiquement à un utilisateur |
| Commentaire | id, username, body | Auteur stocké comme nom textuel |
| Session active | sid, user_id, expires_at | Expiration serveur de 1 800 secondes si défense active |
| Réglage sécurité | setting_key, enabled | Huit stratégies configurables |
| Métadonnée app | meta_key, value | Seed versionné/idempotent |

### Conception du moteur et algorithme de verdict

Le moteur vérifie la cible, prépare une session HTTP, extrait les jetons CSRF des pages lorsque le scénario en a besoin, puis exécute les fonctions S1–S7 et L1 séquentiellement. Il chronomètre chaque appel avec une horloge monotone, conserve timestamp UTC, méthode, chemin, statut, octets de réponse et durée, puis classe le scénario selon une preuve explicitement définie.

```text
Pour chaque scénario S :
  enregistrer l’instant de départ
  exécuter les requêtes HTTP prévues, avec timeout borné
  extraire la preuve attendue dans statut et contenu de réponse
  si la preuve d’effet d’attaque est observée : verdict = réussi
  sinon si la réponse montre le refus/encodage attendu : verdict = bloqué
  si précondition, réseau ou observation manque : verdict = indéterminé
  ajouter trace HTTP et durée
Après S7 : vérifier la restauration et forcer indéterminé si elle échoue
Après campagne : calculer résultats agrégés et écrire le JSON
```

Ce moteur n’est pas un algorithme d’apprentissage, ne calcule pas un score de vulnérabilité générique et n’infère pas de cause à partir d’un log interne. Il applique des oracles de test codés pour une application cible connue.

### Scénarios d’abus et contrôles

| Scénario | Effet indésirable recherché dans la démo | Donnée/action concernée | Contrôle testé |
|---|---|---|---|
| S1 | Connexion avec un mot de passe essayé | Authentification de compte fictif | Limitation de tentatives |
| S2 | Contourner la condition de nom d’utilisateur | Authentification | Paramétrage SQL |
| S3 | Interpréter du HTML stocké | Fil de commentaires | Échappement de sortie |
| S4 | Publier une action sans jeton de formulaire | Commentaire | CSRF |
| S5 | Lire une note privée par identifiant de compte | Notes | Contrôle de propriété |
| S6 | Réutiliser un cookie après déconnexion | Session | Révocation serveur |
| S7 | Modifier la note TARGET via la note SOURCE | Notes balisées | Requête paramétrée, CSRF, propriété |

## Chapitre 3 — Implémentation et évaluation expérimentale

### Implémentation de SecureWeb

SecureWeb est un serveur Flask, démarré par `SecureWeb/run.py` et exposé sur `127.0.0.1:8765`. Les pages se trouvent dans `SecureWeb/templates/`; les routes et l’accès SQLite sont dans `SecureWeb/app.py`. La base persistante par défaut est `SecureWeb/data/secureweb.sqlite3`. L’application initialise trois comptes fictifs, des notes de démonstration, des commentaires et huit réglages. Un marqueur `demo_data_v2` évite le réamorçage répétitif des contenus déjà supprimés.

Les fonctions utilisateur comprennent connexion/déconnexion, notes, commentaires et changement de mot de passe. L’administration permet de créer/modifier/suspendre/supprimer des utilisateurs, changer un rôle, réinitialiser un mot de passe, modérer les commentaires et modifier les stratégies. Les valeurs de défense sont consultées à l’exécution depuis SQLite. L’application reste fonctionnelle sans lancement du Lab.

### Implémentation du Lab

Security Lab est un serveur Flask séparé, démarré par `weblab/run_lab.py` sur `127.0.0.1:8770`. Le portail reçoit une campagne, la place en tâche d’arrière-plan, et envoie les événements vers le navigateur au moyen d’un flux Server-Sent Events. La console intégrée est un **journal de requêtes applicatives**; elle n’exécute pas PowerShell, cmd.exe, Bash ou des commandes du système.

Le moteur `weblab/engine/runner.py` utilise Requests pour les échanges HTTP. La fonction `checked_target` limite les hôtes aux adresses de boucle locale en HTTP. Les rapports JSON sont stockés dans `weblab/results/`; `weblab/lab_pdf.py` construit un PDF détaillé à la demande. Les corps de connexion et mots de passe ne sont pas inscrits dans la trace HTTP.

**Figure 3 — Cycle d’une campagne du Lab.**

| Étape | Acteur / composant | Opération | Preuve produite |
|---:|---|---|---|
| 1 | Opérateur | Choisit une cible loopback, un compte fictif et le mode ON/OFF | Paramètres de campagne validés |
| 2 | Interface Lab | Crée la campagne et démarre la tâche de fond | Identifiant et horodatage |
| 3 | Moteur HTTP | Exécute S1–S7 puis L1 séquentiellement | Requêtes, réponses, délais et verdicts |
| 4 | SecureWeb | Applique les contrôles configurés et répond sur HTTP | Statut, contenu et changement témoin éventuel |
| 5 | Moteur HTTP | Restaure la note S7 et vérifie la valeur initiale | Trace avant / pendant / après |
| 6 | Lab | Agrège les résultats et génère le rapport | JSON archivé et export PDF |

### Captures d’écran de l’implémentation

:::capture
Figure 4 — Page d’accueil SecureWeb. Capture à prendre depuis `http://127.0.0.1:8765/`, fenêtre complète montrant l’état de l’application. Insérer ici une capture réelle de l’interface locale, ou conserver ce cadre jusqu’à la collecte.
:::

:::capture
Figure 5 — Espace notes de l’utilisateur de démonstration. Capture après connexion, avec les notes SOURCE/TARGET visibles. Masquer toute donnée personnelle avant insertion.
:::

:::capture
Figure 6 — Administration des utilisateurs. Capture connectée comme administrateur, sans afficher un mot de passe saisi.
:::

:::capture
Figure 7 — Réglages des stratégies de défense. Capture de l’état des huit stratégies avant une campagne; ajouter une légende indiquant si l’image représente ON ou OFF.
:::

:::capture
Figure 8 — Tableau de bord du Lab. Capture de `http://127.0.0.1:8770/` avant le lancement; masquer le champ mot de passe.
:::

:::capture
Figure 9 — Console d’exécution. Capture d’une campagne en cours montrant commandes HTTP, codes et temps; ne pas inclure secret ou cookie.
:::

:::capture
Figure 10 — Rapport HTML et trace de modification. Capture de la zone S7 après une campagne avec restauration réussie, en montrant les états avant/pendant/après.
:::

:::capture
Figure 11 — Rapport PDF. Capture ou première page du PDF téléchargé depuis un rapport de campagne complet.
:::

### Protocole expérimental

**Type d’étude :** expérience contrôlée locale, répétée, à deux conditions.  
**Condition A :** huit stratégies activées.  
**Condition B :** huit stratégies désactivées par l’administrateur depuis l’interface de la cible.  
**Répétitions :** cinq campagnes par condition, soit dix campagnes complètes.  
**Ordre :** pour chaque répétition, lancer A puis désactiver les défenses et lancer B. Créer une base SQLite temporaire fraîche pour chaque paire.  
**Cible :** SecureWeb via `127.0.0.1` sur un port éphémère local.  
**Compte d’essai :** Alice, compte fictif créé dans la base temporaire.  
**Données :** comptes, notes SOURCE/TARGET et commentaires seedés; aucune base persistante utilisateur n’est impliquée.  
**Observation :** réponses HTTP, contenu HTML nécessaire aux oracles de test, délais monotones et taille des réponses.

**Environnement logiciel relevé :** Microsoft Windows version/build `10.0.26300`; Python 3.13.14; Flask 3.1.3; Requests 2.34.2; ReportLab 4.5.1. Le processeur, la mémoire de la machine et la consommation du processus n’ont pas été collectés. Le serveur Werkzeug a été exécuté localement en série.

**Jeu de données :** aucun dataset public IDS2017/UNSW-NB15 ou corpus SQLi n’est utilisé. L’unité expérimentale est une campagne composée de requêtes HTTP vers l’application de démonstration. Le jeu de données applicatif est le seed fictif de SecureWeb et des marqueurs uniques de campagne. Les données du rapport proviennent de cinq répétitions indépendantes par condition.

### Variables, métriques et calcul

Les variables indépendantes sont l’état des huit défenses (ON/OFF) et le scénario. Les variables observées sont le verdict, le nombre de requêtes, la durée d’une campagne et d’un scénario, la latence HTTP, le volume de réponse, et l’état de restauration S7.

```text
latence_i_ms = fin_monotone_i - début_monotone_i
latence_moyenne = somme(latence_i) / nombre_de_requêtes
débit_req_s = requêtes / durée_campagne_en_secondes
débit_KiB_s = octets_réponse / 1024 / durée_campagne_en_secondes
TSA = 100 × attaques dont l’effet est observé / attaques déterminées
TB  = 100 × attaques bloquées / attaques déterminées
TFP = 100 × requêtes légitimes refusées / requêtes légitimes observées
```

Le F1-score exige des prédictions classées et des vérités terrain (TP, FP, FN). Ce système ne produit pas de classification de flux ni de corpus de validation indépendant; un F1-score ne peut donc pas être calculé honnêtement. De même, aucun indicateur CPU/RAM n’est mesuré. Les mettre à « 0 » serait incorrect; ils sont déclarés non collectés.

### Scénarios expérimentaux

| ID | Requêtes et preuve principale | Nombre attendu / but |
|---|---|---|
| S1 | Au plus sept essais de connexion; arrêt sur 429 ou redirection | Évaluer restriction de répétition et login |
| S2 | Chaîne SQL de test dans le nom d’utilisateur | Observer si la condition de login est contournée |
| S3 | Publier puis relire un marqueur HTML inerte | Vérifier encodage du rendu |
| S4 | Poster un commentaire sans jeton CSRF | Observer acceptation/refus |
| S5 | Demander `user_id=2` et chercher la note témoin de Bob | Vérifier isolation des notes |
| S6 | Copier cookie, déconnecter, rejouer l’ancien cookie | Vérifier révocation de session |
| S7 | Soumettre un marqueur via SOURCE ciblant TARGET; relire et restaurer | Observer intégrité et récupération |
| L1 | Connexion légitime, lecture des pages, commentaire avec jeton | Contrôler que l’usage normal continue |

Le nombre de requêtes par campagne est 43 avec défenses et 45 sans défenses. La différence vient principalement du parcours S1 : sous limitation, le moteur s’arrête sur le code de limitation; sans limitation, il poursuit jusqu’à la connexion avec le compte de test. Les chemins ne sont donc pas parfaitement identiques.

### Résultats RQ1 — efficacité fonctionnelle

Sur les cinq campagnes protégées, les sept scénarios S1–S7 ont été classés `bloqué` à chaque répétition. L1 a été `réussi` dans les cinq cas. Sur les cinq campagnes non protégées, les sept effets de test ont été observés (`réussi`) à chaque répétition et L1 a aussi réussi. Aucune campagne ne s’est terminée en état indéterminé.

| Scénario | Défenses ON, n=5 | Défenses OFF, n=5 | Interprétation limitée |
|---|---:|---:|---|
| S1 Brute force bornée | 5/5 bloqué | 5/5 effet observé | Résultat cohérent avec limitation et login démo |
| S2 Injection SQL login | 5/5 bloqué | 5/5 effet observé | Le mode désactivé est volontairement vulnérable |
| S3 Marqueur XSS inerte | 5/5 bloqué | 5/5 effet observé | Vérifie l’encodage du marqueur, pas une exécution JavaScript |
| S4 CSRF sans jeton | 5/5 bloqué | 5/5 accepté | Résultat propre à ce formulaire et à la config testée |
| S5 IDOR | 5/5 bloqué | 5/5 donnée témoin visible | Cible identifiée par un contenu privé fictif |
| S6 Réutilisation de session | 5/5 bloqué | 5/5 effet observé | Statut HTTP après logout, pas une analyse générale du navigateur |
| S7 Écriture contrôlée | 5/5 cible intacte | 5/5 cible modifiée | SOURCE/TARGET restaurées dans 10/10 essais |
| L1 Trafic légitime | 5/5 accepté | 5/5 accepté | Pas de faux blocage dans ce chemin précis |

Pour S7, `restored=true` dans les dix essais. Avec protections ON, la cible n’a pas changé dans 0/5 répétitions. Avec protections OFF, elle a changé dans 5/5 puis a retrouvé sa valeur initiale après restauration. L’observation est limitée aux deux notes de démonstration de l’utilisateur Alice, à `notes.body` et à l’endpoint d’édition connu.

### Résultats RQ2 — mesures de performance

Les valeurs ci-dessous sont la **moyenne des métriques de cinq campagnes**, suivie de l’écart-type échantillonnal. Il s’agit de mesures descriptives; la campagne reste séquentielle et locale.

| Métrique | Défenses ON (moyenne ± écart-type) | Défenses OFF (moyenne ± écart-type) |
|---|---:|---:|
| Durée campagne (ms) | 2 133,97 ± 100,63 | 2 255,36 ± 55,71 |
| Requêtes par campagne | 43,00 ± 0,00 | 45,00 ± 0,00 |
| Débit (requêtes/s) | 20,18 ± 0,90 | 19,96 ± 0,50 |
| Latence moyenne (ms) | 49,54 ± 2,34 | 50,04 ± 1,24 |
| Latence P50 (ms) | 24,58 ± 2,03 | 24,98 ± 1,76 |
| Latence P95 (ms) | 147,09 ± 15,13 | 138,15 ± 3,35 |
| Latence maximale (ms) | 155,78 ± 17,91 | 143,27 ± 2,65 |
| Octets de réponse par campagne | 138 812 ± 0 | 146 413 ± 0 |
| Débit de réponse (KiB/s) | 63,63 ± 2,84 | 63,43 ± 1,58 |
| TSA (effet d’attaque observé) | 0 % | 100 % |
| TB (scénarios bloqués) | 100 % | 0 % |
| TFP (requêtes légitimes refusées) | 0 % | 0 % |

La latence moyenne observée diffère de 0,50 ms entre conditions, mais le P95 est plus élevé dans la condition protégée sur cet échantillon. La durée totale paraît plus courte en condition ON, mais cette comparaison est biaisée par les deux requêtes supplémentaires du parcours OFF et par le fait que les routes empruntées diffèrent. Ces écarts ne permettent pas d’isoler le coût propre des défenses. L’expérience n’inclut ni profil CPU/mémoire, ni charge concurrente, ni répétitions sur plusieurs machines.

### RQ3 — comparaison avec des références

Le projet n’a pas exécuté ZAP, SQLMap, Skipfish, Spider-Scents ou un classifieur ML. Les résultats de publications connexes sont donc comparés seulement sur le plan méthodologique, jamais en chiffres directement. Les benchmarks de scanners testent plusieurs applications et comparent les outils selon leurs critères [13]. Les modèles ML évaluent précision/rappel/F1 à partir d’un corpus séparé [11]. Spider-Scents bénéficie d’un accès base et de liaisons source/sortie absentes ici [12]. Le prototype se distingue par la pédagogie, le périmètre local strict, et la traçabilité/compensation de l’écriture de démonstration, au prix d’une couverture plus étroite.

### Tests logiciels et preuve de reproductibilité

Les tests automatisés exécutés le 10 décembre 2026 ont donné **8 tests SecureWeb réussis** et **12 tests du Lab réussis**. Les tests cible couvrent pages, seed de démonstration, utilisateurs, notes, changement de mot de passe, protections et routes admin. Les tests Lab couvrent le tableau de bord/SSE, le refus de cible non locale, le JSON/PDF et deux campagnes complètes sur base temporaire avec défenses ON puis OFF.


## Chapitre 4 — Discussion, limites et validité

### Analyse des compromis

La séparation des processus réduit le couplage : le Lab peut être arrêté tout en laissant SecureWeb utilisable. En contrepartie, la campagne dépend de la disponibilité d’un endpoint HTTP et de champs de démonstration stables. Les scénarios connus rendent le verdict compréhensible et reproductible; ils ne couvrent ni toutes les formes de payload ni toutes les technologies.

Le mode de défense ON/OFF offre une comparaison pédagogique claire. Toutefois, désactiver plusieurs protections simultanément rend l’attribution causale ambiguë : S7 dépend en particulier de la combinaison paramétrage SQL, propriété et CSRF. Une étude future devrait varier un seul facteur à la fois afin d’estimer l’effet propre de chaque mécanisme.

La capture de toutes les métadonnées utiles, ainsi que des états avant/pendant/après, améliore l’auditabilité. Le choix de ne pas capturer les corps HTTP limite cependant certaines analyses génériques. La trace S7 conserve exceptionnellement le payload de démonstration dans sa section dédiée; elle ne consigne pas le mot de passe.

### Limites et menaces à la validité

**Validité interne.** Les campagnes sont séquentielles, faites sur un seul hôte et cinq répétitions. Les scénarios ne sont pas randomisés; ON est toujours exécuté avant OFF dans chaque paire. Les parcours ont un nombre de requêtes différent, ce qui rend la comparaison temporelle descriptive plutôt que causale.

**Validité externe.** Une seule petite application Flask/SQLite est utilisée. Les résultats ne se généralisent pas automatiquement à Django, Node, Java, bases réseau, reverse proxies, systèmes distribués ou services cloud. L’allowlist locale est une barrière de périmètre, pas une certification de résistance à toutes les classes de SSRF/DNS rebinding.

**Validité de construit.** `TSA` et `TB` agrègent les verdicts de sept scénarios conçus par le développeur. Ils ne sont pas l’équivalent d’un taux de détection IDS calculé sur un corpus indépendant. Le `TFP` de 0 % signifie que le seul scénario L1 testé n’a pas été refusé; cela ne prouve pas l’absence générale de faux positifs. F1, précision et rappel ne sont pas calculables sans prédictions et vérité terrain indépendantes.

**Validité statistique.** Cinq répétitions donnent une première estimation de dispersion mais restent peu nombreuses. Le serveur local, l’ordonnanceur et l’activité de la machine expliquent une partie de la variabilité. Le processeur, la RAM et les versions système du matériel n’ont pas été collectés. Un intervalle de confiance robuste exigerait davantage de répétitions et un protocole équilibré.

**Intégrité de restauration.** S7 restaure par HTTP dans les dix essais observés. Un crash du processus ou une coupure réseau au mauvais moment peut empêcher la compensation. Le résultat ne garantit pas la restauration après toutes les pannes possibles; l’état `restored` et les valeurs finales doivent être contrôlés dans le rapport.

### Considérations éthiques et protection des données

Les essais ont utilisé des comptes et contenus fictifs, des bases temporaires et une cible loopback. Aucune requête n’a visé un hôte externe. Les stratégies dangereuses ne doivent être désactivées que dans le laboratoire isolé. Les mots de passe initiaux sont des secrets de démonstration connus et ne doivent pas être réutilisés. Les rapports locaux doivent être protégés et nettoyés s’ils contiennent des données sensibles.

Dans une étude réelle, toute évaluation doit obtenir une autorisation écrite, définir les cibles, les horaires et les données, prévoir l’arrêt d’urgence et planifier une divulgation responsable. Le projet actuel n’utilise pas de données d’organismes ni de vulnérabilité divulguée à un tiers.

### Limites opérationnelles observées et améliorations

- Ajouter une authentification propre à l’interface du Lab si une écoute non locale est envisagée.
- Durcir les contrôles réseau autour des redirections et de la résolution DNS avant d’autoriser une autre cible locale.
- Garantir une protection CSRF non désactivable pour l’administration, même lorsque les défenses métier sont en mode démonstration OFF.
- Activer et tester les clés étrangères SQLite; clarifier la politique d’auteur des commentaires lors du renommage/suppression d’un compte.
- Taguer les commentaires de campagne pour pouvoir proposer un nettoyage ciblé sans effacer les écrits d’un utilisateur.
- Faire une répétition équilibrée, ON/OFF dans un ordre aléatoire, augmenter n et recueillir CPU/RAM avec un agent local autorisé.
- Ajouter des tests individuels à défense unique et produire une matrice de confusion uniquement si chaque scénario est labellisé indépendamment.
- Comparer à une version configurée de ZAP sur le même jeu d’essai et publier paramètres, version, couverture et résultats.

## Conclusion générale et perspectives

Le projet a produit deux applications indépendantes : SecureWeb sert de cible Web complète de démonstration; Security Lab orchestre des scénarios HTTP locaux et rend les échanges observables. La conception conserve une séparation claire entre base/journal de la cible et rapports du Lab. Le scénario S7 fournit une démonstration d’écriture limitée aux notes balisées, enregistre les valeurs avant, pendant et après, et a restauré les notes dans les dix répétitions réalisées.

**Réponse à RQ1.** Dans ce jeu déterministe, les défenses ON ont bloqué les sept scénarios d’attaque dans 5/5 campagnes, alors que les effets ont été observés en OFF dans 5/5; le trafic légitime testé a réussi dans les deux conditions. Ce résultat prouve le fonctionnement des oracles sur la cible testée, pas l’absence d’autres vulnérabilités.

**Réponse à RQ2.** Les cinq campagnes ont mesuré une latence moyenne de 49,54 ms en ON et 50,04 ms en OFF, avec respectivement 43 et 45 requêtes. Les écarts temporels ne permettent pas de chiffrer isolément l’overhead des défenses, car les scénarios exécutent des parcours différents. CPU/RAM ne sont pas mesurés.

**Réponse à RQ3.** Le prototype apporte une trace pédagogique et une mutation réversible, mais aucune comparaison directe aux scanners ou systèmes ML n’a été effectuée. Le benchmarking constitue une étape future.

Les perspectives prioritaires sont l’étude de chaque défense séparément, l’augmentation du nombre de répétitions, la collecte de ressources machine, l’ajout d’un benchmark reproductible contre un scanner de référence, le renforcement de l’isolation réseau et la mise en place d’un mécanisme de nettoyage des traces/commentaires de campagne.

## Références bibliographiques

[1] OWASP Foundation, “OWASP Top 10:2025,” 2025. [En ligne]. Disponible : https://top10.owasp.org/2025/. Consulté le 10 déc. 2026.

[2] C. Pascoe, S. Quinn et K. Scarfone, “The NIST Cybersecurity Framework (CSF) 2.0,” NIST Cybersecurity White Paper CSWP 29, National Institute of Standards and Technology, févr. 2024, doi: 10.6028/NIST.CSWP.29.

[3] OWASP Foundation, “SQL Injection Prevention Cheat Sheet,” OWASP Cheat Sheet Series. [En ligne]. Disponible : https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html. Consulté le 10 déc. 2026.

[4] OWASP Foundation, “Query Parameterization Cheat Sheet,” OWASP Cheat Sheet Series. [En ligne]. Disponible : https://cheatsheetseries.owasp.org/cheatsheets/Query_Parameterization_Cheat_Sheet.html. Consulté le 10 déc. 2026.

[5] OWASP Foundation, “Cross Site Scripting Prevention Cheat Sheet,” OWASP Cheat Sheet Series. [En ligne]. Disponible : https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html. Consulté le 10 déc. 2026.

[6] OWASP Foundation, “Cross-Site Request Forgery Prevention Cheat Sheet,” OWASP Cheat Sheet Series. [En ligne]. Disponible : https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html. Consulté le 10 déc. 2026.

[7] OWASP Foundation, “WSTG-INPV-05: Testing for SQL Injection,” Web Security Testing Guide, version 4.2. [En ligne]. Disponible : https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/07-Input_Validation_Testing/05-Testing_for_SQL_Injection/. Consulté le 10 déc. 2026.

[8] OWASP Foundation, “Password Storage Cheat Sheet,” OWASP Cheat Sheet Series. [En ligne]. Disponible : https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html. Consulté le 10 déc. 2026.

[9] MITRE, “Exploit Public-Facing Application: T1190,” MITRE ATT&CK Enterprise. [En ligne]. Disponible : https://attack.mitre.org/techniques/T1190/. Consulté le 10 déc. 2026.

[10] M. Mehmood et A. Ijaz, “A Systematic Literature Review on SQL Injection Attacks,” NUML International Journal of Engineering and Computing, vol. 2, no. 2, 2024, doi: 10.52015/nijec.v2i2.50.

[11] E. Peralta-Garcia, J. Quevedo-Monsalbe, V. Tuesta-Monteza et J. Arcila-Diaz, “Detecting Structured Query Language Injections in Web Microservices Using Machine Learning,” Informatics, vol. 11, no. 2, art. 15, 2024, doi: 10.3390/informatics11020015.

[12] E. Olsson, B. Eriksson, A. Doupé et A. Sabelfeld, “Spider-Scents: Grey-box Database-aware Web Scanning for Stored XSS,” in Proc. 33rd USENIX Security Symposium, 2024, pp. 6741–6758.

[13] R. Y. Ibrahim et M. M. Rosli, “Evaluation of Web Application Vulnerability Scanners using SQL Injection Attacks,” in Proc. 2023 IEEE 8th International Conference on Recent Advances and Innovations in Engineering (ICRAIE), 2023, pp. 1–6, doi: 10.1109/ICRAIE59459.2023.10468295.

## Annexes — emplacements réservés

Les annexes ci-dessous sont volontairement des cadres vides. Les captures peuvent être prises depuis les deux sites locaux après démarrage, ajoutées directement dans Word par l’étudiant, ou remplacées par des captures collectées lors de la soutenance. Les logs doivent être expurgés de tout mot de passe, cookie et donnée personnelle.

### Annexe A — Captures de SecureWeb

:::capture
EMPLACEMENT ANNEXE A — Ajouter des captures authentiques : accueil, login, espace notes, modification d’une note, fil commentaires, administration utilisateurs, administration des défenses. Pour chaque image, préciser URL locale, profil utilisé, état ON/OFF et date de capture.
:::

### Annexe B — Captures du Security Lab

:::capture
EMPLACEMENT ANNEXE B — Ajouter des captures du formulaire cible locale, progression SSE/console, historique, rapport HTML, détail de la mutation S7 et export PDF. Ne pas montrer les mots de passe dans le champ ni les sessions dans les outils navigateur.
:::

### Annexe C — Extrait expurgé d’un rapport de campagne

:::capture
EMPLACEMENT ANNEXE C — Insérer un extrait JSON ou sa représentation tabulaire. Garder timestamp, scénarios, métriques, requêtes et données S7; remplacer l’identifiant de session ou toute donnée personnelle par [MASQUÉ].
:::

### Annexe D — Preuve de restauration S7

:::capture
EMPLACEMENT ANNEXE D — Insérer une vue du rapport avant/pendant/après; prouver `restored=true` et montrer que la valeur après correspond à la valeur initiale. Ne pas révéler d’autre compte ou donnée privée.
:::

### Annexe E — Résultats détaillés des tests automatisés

:::capture
EMPLACEMENT ANNEXE E — Insérer la sortie terminale des suites SecureWeb et Lab, avec nombre de tests réussis. Ajouter la commande, l’interpréteur Python et la date d’exécution; masquer chemins contenant des informations personnelles si une diffusion publique est prévue.
:::

### Annexe F — Environnement expérimental

:::capture
EMPLACEMENT ANNEXE F — À compléter après collecte matérielle : processeur, RAM, stockage, version/build Windows, version Python et dépendances. Les mesures présentées au chapitre 3 n’incluent pas CPU/RAM.
:::

### Annexe G — Référentiel des fichiers du projet

| Élément | Chemin relatif au dépôt |
|---|---|
| Application cible | `SecureWeb/app.py` |
| Modèle de données cible | `SecureWeb/docs/MCD.md` |
| Interface Lab | `weblab/lab_portal.py` |
| Moteur de scénarios | `weblab/engine/runner.py` |
| Générateur PDF | `weblab/lab_pdf.py` |
| Tests cible | `SecureWeb/tests/test_app.py` |
| Tests Lab / intégration | `weblab/tests/test_lab_portal.py` |
| Démarrage cible | `SecureWeb/start_secureweb.bat` |
| Démarrage Lab | `weblab/start_lab.bat` |
