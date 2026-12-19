# Architecture du Security Lab

```mermaid
flowchart LR
    U[Administrateur local] -->|Navigateur :8770| W[Interface Web du Lab]
    W --> R[Moteur de scénarios HTTP]
    R -->|HTTP localhost uniquement| A[Application cible SecureWeb :8765]
    R -->|écrit le rapport| J[(Fichiers JSON dans results/)]
    W -->|lit l’historique| J
```

Le Lab est composé d’une interface Flask et d’un moteur de scénarios. Il n’a pas de base SQLite applicative : ses campagnes sont conservées en fichiers JSON. La cible a son propre processus, sa base, ses comptes et ses réglages.

## Données d’un rapport

```mermaid
erDiagram
    CAMPAGNE ||--|{ RESULTAT_SCENARIO : contient
    CAMPAGNE {
        string fichier PK
        datetime timestamp_utc
        string configuration
        string base_url
        float TSA_percent
        float TB_percent
        float TFP_percent
    }
    RESULTAT_SCENARIO {
        string scenario
        string verdict
        string evidence
        int requests
        float duration_ms
        string campagne_fichier FK
    }
```

Les rapports décrivent les résultats observés dans les réponses HTTP. Le moteur ne consulte pas la base de la cible, ne demande pas sa réinitialisation et ne lit pas ses journaux. La métrique de détection interne est absente, car elle nécessiterait de lire les journaux de l’application.

## Échanges

1. L’utilisateur saisit une URL locale et les identifiants du compte de test dans l’interface du Lab.
2. Le moteur vérifie que l’hôte est local, puis envoie ses scénarios HTTP.
3. Les réponses sont classées avec les preuves et durées observées.
4. Le rapport JSON est enregistré dans `results/` puis affiché dans le tableau de bord.

Les scénarios XSS, CSRF (si la cible l’accepte) et trafic légitime peuvent créer des commentaires inoffensifs sur la cible. La campagne ne réinitialise pas ses données.
