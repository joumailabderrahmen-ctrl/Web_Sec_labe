# Architecture, données et scénarios — SecureWeb + Security Lab

Ce document décrit les applications telles qu’elles sont codées dans `SecureWeb/` et `weblab/`. Les diagrammes Mermaid peuvent être affichés dans VS Code avec une extension Mermaid, sur GitHub, ou dans un éditeur compatible.

## 1. Architecture de SecureWeb

```mermaid
flowchart LR
    V[Visiteur ou utilisateur] -->|HTTP navigateur :8765| SW[Flask SecureWeb<br/>routes, sessions, protections]
    A[Administrateur SecureWeb] -->|HTTP navigateur :8765| SW
    SW -->|SQL| DB[(SQLite<br/>secureweb.sqlite3)]
    SW -->|événements si journalisation active| LOG[(security.log)]
    SW -->|HTML / réponses HTTP| V
    SW -->|HTML / réponses HTTP| A
```

SecureWeb est autonome. Elle possède son serveur, ses pages, son administration, sa base SQLite et son journal. Les stratégies sont configurables dans l’administration. Le Lab n’a pas besoin d’être lancé pour utiliser SecureWeb.

## 2. MCD de SecureWeb

```mermaid
erDiagram
    USERS ||--o{ NOTES : "possède via user_id"
    USERS ||--o{ ACTIVE_SESSIONS : "associe via user_id"

    USERS {
        int id PK
        string username UK
        string password "hachage selon stratégie"
        string role "user ou admin"
        boolean is_active
    }
    NOTES {
        int id PK
        int user_id "propriétaire logique"
        string body
    }
    COMMENTS {
        int id PK
        string username "nom conservé, sans FK déclarée"
        string body
    }
    ACTIVE_SESSIONS {
        string sid PK
        int user_id "association logique"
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

**À retenir sur le schéma actuel :** `NOTES.user_id` et `ACTIVE_SESSIONS.user_id` sont des associations logiques, mais le SQL actuel ne déclare pas de contraintes `FOREIGN KEY`. `COMMENTS.username` est un texte et non une clé étrangère. Les stratégies sont `hash_passwords`, `rate_limit_login`, `param_queries`, `escape_output`, `csrf_tokens`, `owner_authz`, `secure_sessions` et `security_logging`.

## 3. Cas d’utilisation et acteurs

```mermaid
flowchart LR
    U["👤 Visiteur / utilisateur"]
    AD["🛡️ Administrateur SecureWeb"]
    U --> L([Se connecter / se déconnecter])
    U --> N([Consulter et gérer ses notes])
    U --> C([Consulter et publier des commentaires])
    U --> P([Changer son mot de passe])
    AD --> AU([Gérer les comptes et leurs rôles])
    AD --> AS([Activer ou désactiver les protections])
    AD --> MC([Modérer les commentaires])
    AD --> L
    AD --> N
    AD --> C
```

Le compte administrateur est aussi un compte connecté. La gestion des comptes et des stratégies exige les droits administrateur; un utilisateur ordinaire gère uniquement ses propres notes et son compte.

## 4. Architecture du Lab

```mermaid
flowchart LR
    B[Administrateur du Lab<br/>navigateur] -->|HTTP :8770| UI[Interface Flask du Lab]
    UI -->|crée une campagne| Q[File d’événements en mémoire]
    Q --> E[Moteur de scénarios HTTP]
    E -->|HTTP localhost seulement| T[SecureWeb cible :8765]
    T -->|réponses HTTP| E
    E -->|résultats / métriques| R[(Rapports JSON<br/>weblab/results)]
    UI -->|historique et détail| R
    UI -->|génération à la demande| PDF[PDF téléchargeable]
```

Le Lab conserve les rapports en fichiers JSON, pas dans une base de données applicative. Le flux de progression de campagne est temporaire et en mémoire. Le PDF est produit depuis le rapport JSON. En exécution, le moteur ne lit ni la base SQLite ni le fichier de journal de SecureWeb et ne modifie pas les réglages de défense.

## 5. MCD conceptuel des rapports du Lab

```mermaid
erDiagram
    CAMPAGNE ||--|{ RESULTAT_SCENARIO : contient
    RESULTAT_SCENARIO ||--o{ REQUETE_HTTP : trace
    RESULTAT_SCENARIO ||--o| TRACE_MUTATION : "peut contenir"
    CAMPAGNE {
        string report_file PK
        datetime timestamp_utc
        string target_url
        string configuration_label
        float campaign_duration_ms
        int requests_total
        float http_latency_mean_ms
        float http_latency_p95_ms
        int response_bytes_total
    }
    RESULTAT_SCENARIO {
        string scenario
        string verdict
        string evidence
        int requests
        float duration_ms
    }
    REQUETE_HTTP {
        datetime timestamp_utc
        string method
        string path
        int status
        float duration_ms
        int response_bytes
        string context
    }
    TRACE_MUTATION {
        string field "notes.body"
        int source_note_id
        int target_note_id
        string before_value
        string during_value
        string after_value
        boolean restored
    }
```

`TRACE_MUTATION` est une section imbriquée dans le résultat du scénario S7 (ce n’est pas une table SQLite). Les rapports peuvent contenir les preuves et le détail avant/pendant/après; les mots de passe ne sont pas écrits dans les traces HTTP.

## 6. Acteurs et cas d’utilisation du Lab

```mermaid
flowchart LR
    O["👤 Opérateur du Lab"]
    O --> C([Choisir une cible locale et un compte de test])
    O --> L([Lancer une campagne])
    O --> V([Voir les étapes et réponses HTTP en direct])
    O --> D([Consulter le rapport et les métriques])
    O --> X([Exporter le rapport en PDF])
    E["⚙️ Moteur de scénarios"]
    E --> H([Vérifier que la cible répond])
    E --> S([Exécuter les scénarios autorisés])
    E --> T([Mesurer latences, volumes et durées])
    E --> J([Enregistrer les résultats JSON])
```

Le moteur de scénarios agit comme client HTTP automatisé, pas comme acteur humain. La campagne est bornée à `localhost`, `127.0.0.1` ou `::1` en HTTP.

## 7. Diagramme d’abus / menaces

Ce diagramme décrit les abus simulés en environnement local et les actifs à protéger. Les attaques sont des scénarios de validation pédagogique contre la cible de démonstration.

```mermaid
flowchart LR
    OP[Opérateur local] -->|déclenche volontairement| LAB[Interface et moteur du Lab]
    LAB -->|requêtes de test localhost| SW[SecureWeb cible]
    BAD[Acteur malveillant simulé<br/>dans les scénarios] -->|tentatives d’authentification répétées| LOGIN[Connexion]
    BAD -->|injection SQL de connexion| LOGIN
    BAD -->|injection contrôlée sur note balisée| NOTE[Notes de démonstration]
    BAD -->|marqueur XSS inerte| COMMENT[Commentaires]
    BAD -->|requête sans jeton| CHANGE[Actions protégées par CSRF]
    BAD -->|accès à une ressource d’un autre compte| OWNER[Contrôle de propriété]
    BAD -->|réutilisation de session| SESSION[Sessions]
    LAB -. observe uniquement réponses HTTP .-> SW
    SW --> DEF[Défenses configurables]
    DEF --> LOGIN
    DEF --> NOTE
    DEF --> COMMENT
    DEF --> CHANGE
    DEF --> OWNER
    DEF --> SESSION
    LAB -->|résultats et traces| REPORT[Rapport JSON / PDF]
```

**Abus couverts :** essais de mots de passe, injection SQL de connexion, écriture SQLi sur notes de démonstration, marqueur XSS inerte, CSRF sans jeton, IDOR et réutilisation de session. Les protections sont évaluées à partir du comportement HTTP visible. Le scénario d’écriture S7 ne choisit pas un champ libre : il se limite à `notes.body`, aux deux notes balisées du compte fourni, et tente une restauration automatique. Le rapport signale si cette restauration n’a pas été confirmée.

## 8. Architecture globale et toutes les interconnexions

```mermaid
flowchart TB
    subgraph USER[Utilisateurs et navigateurs]
      U[Utilisateur SecureWeb]
      A[Administrateur SecureWeb]
      O[Opérateur du Lab]
    end
    subgraph SWZONE[Application cible indépendante — port 8765]
      SWUI[Pages et routes Flask SecureWeb]
      SWSVC[Authentification, autorisations<br/>et protections configurables]
      SWDB[(SQLite SecureWeb)]
      SWLOG[(Journal sécurité)]
      SWUI --> SWSVC
      SWSVC --> SWDB
      SWSVC -. journalise si activé .-> SWLOG
    end
    subgraph LABZONE[Lab indépendant — port 8770]
      LABUI[Interface Web Flask]
      RUN[Moteur de tests HTTP]
      MEM[Événements de campagne<br/>en mémoire]
      JSON[(Rapports JSON)]
      PDF[Export PDF]
      LABUI --> MEM
      MEM --> RUN
      RUN --> JSON
      LABUI --> JSON
      JSON --> PDF
    end
    U -->|HTTP :8765| SWUI
    A -->|HTTP :8765| SWUI
    O -->|HTTP :8770| LABUI
    RUN -->|HTTP localhost :8765<br/>formulaires et pages normales| SWUI
    SWUI -->|réponses HTTP| RUN
```

**Frontière essentielle :** il n’y a pas de liaison Lab → SQLite ni Lab → `security.log`. L’interconnexion d’exécution entre les deux applications est le protocole HTTP local vers les pages et routes de SecureWeb. SecureWeb ne dépend pas du Lab. Les réglages de défense sont changés dans l’administration SecureWeb par son administrateur, séparément de l’exécution des campagnes.

## Emplacements des composants

- SecureWeb : `SecureWeb/app.py`, templates/pages dans `SecureWeb/templates/`, données persistantes dans `SecureWeb/data/secureweb.sqlite3`.
- Lab : `weblab/lab_portal.py`, moteur `weblab/engine/runner.py`, rapports sous `weblab/results/`, export PDF via `weblab/lab_pdf.py`.
- Ports par défaut : SecureWeb `127.0.0.1:8765`; interface Lab `127.0.0.1:8770`.

## Diagramme synthétique des acteurs

```mermaid
flowchart LR
    VIS["👤 Visiteur / utilisateur"] -->|navigation, notes, commentaires, compte| SW((SecureWeb))
    ADMIN["🛡️ Administrateur SecureWeb"] -->|utilisateurs, rôles, protections, modération| SW
    OP["🧪 Opérateur du Lab"] -->|configuration et lecture des campagnes| LAB((Security Lab))
    ENGINE["⚙️ Moteur automatisé"] -->|requêtes HTTP locales| SW
    ENGINE -->|journal de campagne| LAB
    SIM["🎭 Attaquant simulé<br/>rôle logique dans les scénarios"] -. cas de test contrôlés .-> ENGINE
```

L’attaquant simulé n’est pas un troisième service installé : c’est le rôle joué par les requêtes de certains scénarios du moteur. L’opérateur lance les tests; l’administrateur SecureWeb choisit séparément l’état des défenses.
