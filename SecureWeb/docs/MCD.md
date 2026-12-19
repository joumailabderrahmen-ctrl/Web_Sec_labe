# Modèle de données SecureWeb

```mermaid
erDiagram
    UTILISATEUR ||--o{ NOTE : possede
    UTILISATEUR ||--o{ SESSION_ACTIVE : ouvre
    UTILISATEUR ||--o{ COMMENTAIRE : publie

    UTILISATEUR {
        int id PK
        string username UNIQUE
        string password
        string role
        boolean is_active
    }
    NOTE {
        int id PK
        int user_id
        string body
    }
    COMMENTAIRE {
        int id PK
        string username
        string body
    }
    SESSION_ACTIVE {
        string sid PK
        int user_id
        datetime expires_at
    }
    REGLAGE_SECURITE {
        string setting_key PK
        boolean enabled
    }
```

## Relations et règles

- Un utilisateur peut posséder zéro ou plusieurs notes ; chaque note a un propriétaire.
- Un utilisateur peut publier zéro ou plusieurs commentaires. L’auteur est conservé par son nom de compte.
- Un utilisateur peut disposer de plusieurs sessions actives. La défense de session les invalide à la déconnexion ou à l’expiration.
- `is_active` permet à l’administration de suspendre un compte. Les comptes suspendus ne peuvent plus se connecter.
- `password` stocke un hachage scrypt avec sel quand cette défense est active. Un hachage existant n’est jamais inversé.
- Chaque ligne `REGLAGE_SECURITE` stocke l’état d’une stratégie activée ou désactivée.

La base SQLite est `data/secureweb.sqlite3`. Les huit clés de réglage sont `hash_passwords`, `rate_limit_login`, `param_queries`, `escape_output`, `csrf_tokens`, `owner_authz`, `secure_sessions` et `security_logging`.
