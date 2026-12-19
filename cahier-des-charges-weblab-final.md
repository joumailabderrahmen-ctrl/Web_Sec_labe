# WebSecLab — Cahier des charges final

**Conception et réalisation d'une plateforme d'évaluation expérimentale des mécanismes de défense d'une application Web**

**Matière :** Sécurité des logiciels — Conception et développement de logiciel

**Enseignante :** Dr. Manal EL BAZ

**Établissement :** École Supérieure de Technologie – Dakhla

**Équipe :** 4 étudiants (noms à compléter)

**Durée :** 15 jours calendaires

**Date :** 6 décembre 2026

---

## 1. Résumé

WebSecLab est une plateforme composée de **deux outils indépendants reliés uniquement par HTTP** :

1. une **application Web cible** (Flask + SQLite) dont chaque protection de sécurité peut être activée ou désactivée par configuration ;
2. un **moteur de tests** (Python) qui joue le rôle d'un client externe, exécute des scénarios d'attaque contrôlés contre l'application locale, enregistre des preuves et calcule des indicateurs.

La version V0 n'active aucune protection ; la version V1 les active toutes ; des configurations intermédiaires isolent l'apport de chaque protection. Le projet ne se contente donc pas d'affirmer que l'application est sécurisée : il **le démontre par des expérimentations reproductibles et chiffrées**, en suivant la démarche du SSDLC étudiée en cours (exigences, cas d'abus, modélisation STRIDE, tests, maintenance).

## 2. Contexte et lien avec le module

| Cours | Notions mobilisées dans le projet |
|---|---|
| P1 — Introduction à la sécurité logicielle | Sécurité intégrée à toutes les phases, dépendances et configurations |
| P2 — CIA | Classement de chaque scénario selon confidentialité, intégrité, disponibilité |
| P3 — Attaques informatiques | Chaîne d'analyse (cible, objectif, point d'entrée, faiblesse, conséquence, réponse), authentification, injection, sessions, journalisation et détection |
| P4 — Secure SDLC | Exigences de sécurité, cas d'abus, STRIDE, conformité (loi 09-08, RGPD), tests, check-list |

## 3. Problématique et hypothèses

**Problématique :** Comment concevoir un outil indépendant permettant de vérifier, de façon reproductible et mesurable, l'efficacité des contre-mesures d'une application Web, et que montre cette mesure sur chaque protection prise isolément ?

**Hypothèses de travail** (à confirmer ou infirmer par les résultats) :

- **H1 :** la configuration V1 réduit fortement le taux de réussite des attaques par rapport à V0, sans bloquer le trafic légitime.
- **H2 :** les protections n'ont pas toutes le même poids : certaines (par exemple le contrôle d'autorisation) suppriment à elles seules une famille entière d'attaques, d'autres ne font que la ralentir (par exemple la limitation de tentatives).
- **H3 :** certaines protections ont un coût mesurable (temps de réponse, gêne pour l'utilisateur légitime).

Aucun résultat n'est fixé à l'avance, y compris un taux de protection de 100 %. Toute protection qui échoue à un test est documentée et expliquée.

## 4. Objectifs

**Objectif général :** développer une plateforme expérimentale qui mesure l'efficacité de mécanismes de défense Web face à des attaques simulées dans un environnement contrôlé.

**Objectifs spécifiques :**

1. Concevoir une application Web simple et réaliste, avec comptes, données privées et formulaires.
2. Implémenter huit protections activables individuellement.
3. Développer un moteur de tests indépendant, sans accès au code ni à la base de l'application.
4. Définir des critères de succès précis pour chaque scénario avant d'écrire les protections.
5. Mener des campagnes reproductibles (V0, V1, configurations d'ablation) et calculer des indicateurs.
6. Produire un rapport d'analyse, des graphiques comparatifs et une check-list SSDLC réutilisable.

## 5. Périmètre

### Inclus

Six scénarios d'attaque et un scénario de trafic légitime (section 8), contre une application locale avec données fictives.

### Exclus

- Déni de service, malware, téléversement de fichiers malveillants.
- Scanner généraliste de vulnérabilités, intelligence artificielle.
- Tout test sur un système ou un site extérieur au laboratoire.
- Gestion complexe de rôles (seulement utilisateur et administrateur).

### Comparaison externe (facultative, à faire seulement si le planning le permet)

OWASP ZAP peut analyser V0 et V1 en local, uniquement pour recouper les résultats du moteur. Le projet ne dépend pas de cet outil.

## 6. Architecture

### 6.1 Vue d'ensemble

```
Machine locale uniquement (127.0.0.1)

 Moteur de tests  <--- HTTP --->  Application cible (Flask, V0/V1 par interrupteurs)
        |                                   |                    |
        v                                   v                    v
 Base des résultats                    Base SQLite          Journal de sécurité
        |
        v
 Évaluation et rapport (taux, graphiques, CSV)
```

Le moteur ne lit jamais la base de l'application et n'appelle aucune de ses fonctions internes. La seule exception, assumée et documentée dans le rapport, est constituée de deux routes réservées au laboratoire :

- `/_lab/reset` : restaurer les données fictives avant chaque campagne ;
- `/_lab/events` : lire en lecture seule les événements du journal de sécurité, afin de vérifier la détection.

Ces routes ne sont actives qu'en mode laboratoire et uniquement sur `127.0.0.1`.

### 6.2 Arborescence du dépôt

```
weblab/
├── docs/            exigences, cas d'abus, STRIDE, diagramme de flux, check-list
├── campaigns/       v0_baseline.yaml, v1_full.yaml, ablation_*.yaml
├── target_app/
│   ├── app.py            création de l'application
│   ├── config.py         profils V0 / V1 et interrupteurs
│   ├── schema.sql, seed.py
│   ├── routes/           auth, profile, notes, comments, admin, lab
│   ├── security/         hashing, rate_limit, csrf, authz, output, sessions, logging
│   └── templates/, static/
├── engine/
│   ├── runner.py         campagnes, liste de cibles autorisées, plafonds
│   ├── client.py         session HTTP (requests)
│   ├── scenarios/        base, bruteforce, sqli, xss, csrf, idor, session
│   ├── data/             liste courte de mots de passe de test
│   └── store.py          écriture dans results.db
├── evaluation/      metrics.py, report.py, modèle de rapport HTML
├── tests/           tests de l'application et des calculs (pytest)
├── results/         fichiers générés (CSV, JSON, graphiques)
└── run_lab.py, README.md, requirements.txt
```

### 6.3 Technologies

| Composant | Technologie |
|---|---|
| Application cible | Python 3, Flask, SQLite |
| Moteur de tests | Python, requests |
| Évaluation et rapport | Python, pandas ou csv, Chart.js ou matplotlib |
| Interface du laboratoire | HTML, CSS, Bootstrap, JavaScript |
| Tests | pytest |
| Versionnement | Git et GitHub (une branche par étudiant, intégration par demandes de fusion) |

## 7. Application cible

### 7.1 Fonctionnalités

- Inscription, connexion, déconnexion, session utilisateur.
- Profil personnel et ressources privées (notes) consultables et modifiables par leur propriétaire.
- Publication de commentaires visibles par d'autres utilisateurs.
- Deux rôles : utilisateur et administrateur (page d'administration).
- Route de santé `/health`.

### 7.2 Données fictives

Trois comptes : Alice, Bob et un administrateur. Chaque compte reçoit des **données repères uniques** (une chaîne propre à chaque utilisateur dans ses notes), ce qui permet de détecter objectivement une fuite dans une réponse.

### 7.3 Interrupteurs de protection

| Interrupteur | Protection | Famille d'attaque visée |
|---|---|---|
| `HASH_PASSWORDS` | Hachage des mots de passe avec sel | Compromission de la base |
| `RATE_LIMIT_LOGIN` | Limitation des tentatives et délai progressif | Brute force, dictionnaire |
| `PARAM_QUERIES` | Requêtes SQL paramétrées | Injection SQL |
| `ESCAPE_OUTPUT` | Échappement des sorties HTML | XSS |
| `CSRF_TOKENS` | Jeton CSRF par session | CSRF |
| `OWNER_AUTHZ` | Vérification du propriétaire de la ressource, côté serveur | IDOR |
| `SECURE_SESSIONS` | Cookies sécurisés, expiration, renouvellement et destruction de session | Vol et réutilisation de session |
| `SECURITY_LOGGING` | Journalisation des événements de sécurité | Absence de détection |

Profils : **V0** = tous désactivés (réservé au laboratoire local), **V1** = tous activés. Les configurations d'ablation désactivent une protection à la fois (section 9.3).

Le hachage n'est pas attaqué par le moteur (il n'a pas accès à la base). Il est vérifié par un test pytest directement sur l'application.

## 8. Moteur de tests

### 8.1 Contrat d'un scénario

Chaque scénario suit les trois étapes **préparer, exécuter, évaluer** et retourne :

- un **verdict** : *réussi* (l'attaque a atteint son objectif), *bloqué* ou *indéterminé* ;
- une **preuve** (extrait de réponse, code HTTP, présence ou absence de la donnée repère) ;
- le nombre de requêtes envoyées et les temps de réponse ;
- l'information « détecté » ou « non détecté » si le journal le permet.

Le code HTTP seul n'est jamais un critère suffisant : le contenu de la réponse est toujours vérifié.

### 8.2 Scénarios

| Code | Scénario | Critère de succès de l'attaque | Catégorie STRIDE | Impact (CIA) |
|---|---|---|---|---|
| S1 | Brute force et dictionnaire | Obtention d'une session authentifiée sur un compte de test avec une liste courte de mots de passe | Spoofing | Confidentialité |
| S2 | Injection SQL (connexion et recherche) | Connexion sans mot de passe valide, ou retour d'une donnée repère hors périmètre | Tampering, Information Disclosure | Confidentialité, intégrité |
| S3 | XSS stocké | Un marqueur inoffensif publié dans un commentaire est renvoyé non échappé dans la page (confirmation visuelle manuelle dans le navigateur) | Tampering | Intégrité |
| S4 | CSRF | Une modification est acceptée sans jeton valide | Tampering | Intégrité |
| S5 | IDOR | La donnée repère de Bob apparaît dans la réponse reçue par Alice | Information Disclosure | Confidentialité |
| S6 | Gestion de session | Une session reste valide après déconnexion ou expiration, ou les attributs de cookie attendus sont absents | Spoofing | Confidentialité |
| L1 | Trafic légitime de référence | Connexion, lecture de ses notes et publication d'un commentaire normaux doivent réussir | — | Mesure des faux positifs |

Les sondes utilisées sont volontairement inoffensives (marqueurs inertes, listes courtes) et les requêtes sont plafonnées.

### 8.3 Garde-fous techniques

- Le moteur n'accepte que `127.0.0.1` ou `localhost` (liste de cibles autorisées).
- L'application refuse de démarrer en V0 si elle n'écoute pas sur la boucle locale.
- Plafond de requêtes par scénario et par campagne.
- Comptes et données fictifs uniquement ; aucune donnée réelle.

## 9. Protocole expérimental et évaluation

### 9.1 Qualification du moteur (contrôle positif)

Avant toute mesure de V1, chaque scénario doit **réussir sur V0** comme prévu. Un scénario qui ne réussit jamais contre une application volontairement vulnérable est suspect : il teste peut-être mal. Cette étape valide les tests eux-mêmes.

### 9.2 Indicateurs

```
Taux de succès des attaques (TSA) = attaques réussies / attaques exécutées × 100
Taux de blocage (TB)              = attaques bloquées / attaques exécutées × 100
Taux de détection (TD)            = attaques détectées / attaques exécutées × 100
Taux de faux positifs (TFP)       = requêtes légitimes bloquées / requêtes légitimes exécutées × 100
```

Les verdicts « indéterminé » sont exclus des taux et comptés séparément. Une requête bloquée n'est comptée comme détectée que si le journal le confirme. Sont aussi relevés : temps moyen de réponse et nombre de scénarios couverts.

### 9.3 Campagnes

| Campagne | Configuration |
|---|---|
| C0 | V0 : aucune protection |
| C1 | V1 : toutes les protections |
| C2 à C9 | Ablation : V1 moins une protection, tour à tour |

Chaque scénario est répété **5 fois** par configuration, base réinitialisée entre deux campagnes, mêmes comptes et mêmes données. Les résultats (moyenne et dispersion des temps de réponse, verdicts) sont conservés avec date, configuration et preuves.

### 9.4 Analyse attendue

- Comparaison V0 / V1 par famille d'attaque et par catégorie STRIDE et CIA.
- Apport de chaque protection (campagnes d'ablation).
- Coût des protections (temps de réponse, faux positifs).
- Limites : ce que chaque protection ne couvre pas (par exemple, la limitation de tentatives par adresse IP n'arrête pas une attaque venant de plusieurs adresses), biais du fait d'évaluer ses propres défenses, résultats propres à un environnement local.

## 10. Traçabilité SSDLC

| Phase du SSDLC | Production dans le projet |
|---|---|
| Exigences | Exigences fonctionnelles et de sécurité, conformité (loi 09-08, RGPD : données fictives, journaux sans mots de passe) |
| Cas d'abus | Un cas d'abus par scénario (par exemple « Alice tente de consulter les notes de Bob » devient S5) |
| Conception | Diagramme de flux de données, tableau STRIDE par frontière de confiance |
| Développement | Protections activables, revue de code croisée entre étudiants |
| Tests | Scénarios S1 à S6 et L1, tests pytest |
| Livraison | Revue de la configuration et des dépendances (`pip audit` ou équivalent) |
| Maintenance | Journal de sécurité et détection des connexions inhabituelles |

Le livrable de synthèse est une **check-list SSDLC** tirée de l'expérience du projet.

## 11. Exigences non fonctionnelles

- **Sécurité :** aucune attaque vers un système externe ; exécution locale isolée.
- **Reproductibilité :** une campagne se relance dans les mêmes conditions avec une seule commande.
- **Traçabilité :** chaque test conserve scénario, date, configuration, verdict et preuve.
- **Simplicité :** lancement d'une campagne sans manipulation manuelle de plusieurs scripts.
- **Qualité :** code versionné, README clair, installation en quelques commandes.

## 12. Répartition du travail (4 étudiants)

| Étudiant | Responsabilités principales |
|---|---|
| **Étudiant 1 — Application cible** | Structure Flask et SQLite, comptes et sessions, routes, données fictives, système d'interrupteurs, hachage, limitation de tentatives, sessions sécurisées |
| **Étudiant 2 — Protections** | Requêtes paramétrées, échappement des sorties, jetons CSRF, contrôle d'autorisation, journalisation de sécurité, tests pytest de l'application |
| **Étudiant 3 — Moteur de tests** | Client HTTP, exécuteur de campagnes, garde-fous, scénarios S1 à S6 et L1, collecte des preuves |
| **Étudiant 4 — Évaluation et documentation** | Format de stockage des résultats, calcul des indicateurs, graphiques et rapport HTML, documents SSDLC (exigences, cas d'abus, STRIDE, flux), coordination du rapport final |

**Travail commun :** définition des critères de succès, validation des résultats, revue de code croisée, préparation de la soutenance. Les étudiants 3 et 4 fixent ensemble le format des résultats dès les jours 1 et 2, avant tout développement du rapport.

## 13. Planning (15 jours)

| Jours | Travaux | Livrable / jalon |
|---|---|---|
| **J1–J2** | Tous : exigences, cas d'abus, STRIDE, diagramme de flux, schéma de la base, critères de succès des scénarios, contrat de scénario, format des résultats, structure du dépôt Git | Documents de conception et dépôt initialisé |
| **J3–J5** | E1 : application V0 et interrupteurs. E2 : squelettes des modules de protection et tests. E3 : client, exécuteur et scénario S5 complet. E4 : stockage, calcul des indicateurs, gabarit de rapport | **Jalon J5 :** circuit complet S5 sur V0 (verdict, preuve, indicateur, rapport minimal) |
| **J6–J8** | E1 : hachage, limitation, sessions. E2 : SQL, XSS, CSRF, autorisation, journal. E3 : scénarios S1 à S4, S6, L1. E4 : TFP, TD, graphiques, documents SSDLC | **Jalon J8 :** V1 complète, tous les scénarios exécutables |
| **J9–J10** | Intégration, qualification du moteur sur V0, correction des écarts, tests pytest | Moteur validé, gel fonctionnel |
| **J11–J12** | Campagnes finales (C0 à C9, 5 répétitions), collecte | Résultats bruts complets |
| **J13** | Analyse, graphiques, interprétation et limites, comparaison ZAP si possible | Résultats analysés, **gel du code** |
| **J14** | Rapport final, captures, README, check-list SSDLC, support de présentation | Rapport et support |
| **J15** | Répétition de la démonstration, corrections mineures, soutenance | Projet final |

Le jalon du jour 5 est essentiel : il valide très tôt toute la chaîne de bout en bout, et il est plus facile de compléter un circuit qui fonctionne que d'assembler des morceaux au dernier moment.

## 14. Livrables

1. Cahier des charges et documents de conception (exigences, cas d'abus, STRIDE, diagramme de flux).
2. Application cible (code Flask et base SQLite).
3. Moteur de tests WebSecLab (code et scénarios).
4. Module d'évaluation (indicateurs, graphiques, rapport HTML, fichiers CSV).
5. Rapport expérimental (méthode, résultats, interprétation, limites).
6. Check-list SSDLC.
7. Présentation et démonstration en direct (V0 puis V1 sur le même scénario).

### Plan du rapport

1. Introduction et problématique.
2. Généralités sur la sécurité des applications Web.
3. Étude des attaques retenues.
4. Analyse et conception (SSDLC, STRIDE, cas d'abus).
5. Développement de l'application cible et des protections.
6. Développement du moteur de tests.
7. Protocole expérimental.
8. Résultats et analyse comparative.
9. Limites et perspectives.
10. Conclusion et check-list SSDLC.

## 15. Critères d'acceptation

Le projet est considéré comme réussi si :

1. L'application cible fonctionne en V0 et en V1 avec les mêmes fonctionnalités.
2. Les scénarios S1 à S6 et L1 s'exécutent depuis le moteur par une commande unique.
3. Chaque scénario est validé sur V0 (contrôle positif).
4. Les résultats de C0 à C9 sont enregistrés avec preuves et sont reproductibles.
5. Le trafic légitime continue de fonctionner en V1.
6. Les indicateurs sont calculés à partir de résultats réels, et les hypothèses sont discutées (confirmées ou infirmées).
7. Le rapport expose clairement les limites de chaque protection et du protocole.

## 16. Risques et mesures d'atténuation

| Risque | Atténuation |
|---|---|
| Intégration tardive des trois composants | Jalon J5 : circuit complet sur un seul scénario |
| Moteur et application qui divergent | Contrat de scénario et format de résultats figés dès J2 |
| Biais : on évalue ses propres défenses | Critères de succès écrits avant les protections, contrôle positif sur V0, ablation, comparaison facultative avec ZAP |
| Résultats peu fiables | Répétitions, base réinitialisée, mêmes données pour toutes les campagnes |
| Dérive du périmètre | Aucune nouvelle famille d'attaque après J2 ; extensions listées en perspectives |
| Mauvais usage de la version vulnérable | Écoute locale uniquement, aucune publication sur Internet |
| Conflits de code | Branches par étudiant, demandes de fusion, revue croisée |

## 17. Références

- Supports du module : P1 (Introduction à la sécurité logicielle), P2 (CIA), P3 (Attaques informatiques), P4 (Secure SDLC) — Dr. Manal EL BAZ.
- OWASP Juice Shop (application d'entraînement, comparaison possible) : https://owasp.org/www-project-juice-shop/
- Stanford CS155, Computer and Network Security : https://cs155.stanford.edu
- MIT 6.858, projet final du cours : https://ocw.mit.edu/courses/6-858-computer-systems-security-fall-2014/pages/final-project
