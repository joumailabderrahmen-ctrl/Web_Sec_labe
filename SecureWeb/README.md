# SecureWeb

SecureWeb est une application Web autonome avec sa propre base de données, son interface utilisateur et son administration.

## Démarrer sous Windows

Double-cliquez sur `start_secureweb.bat`, ou depuis PowerShell dans ce dossier :

```powershell
.\start_secureweb.bat
```

Le script prépare l’environnement, installe les dépendances nécessaires, démarre le serveur et ouvre l’application à [http://127.0.0.1:8765](http://127.0.0.1:8765). Le serveur reste dans sa fenêtre dédiée.

Lancement manuel :

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

## Comptes initiaux

| Nom d’utilisateur | Mot de passe | Rôle |
|---|---|---|
| `admin` | `admin123` | Administrateur |
| `alice` | `alice123` | Utilisatrice |
| `bob` | `bob123` | Utilisateur |

Connectez-vous avec `admin`, puis utilisez **Administration** pour gérer les comptes. La page **Stratégies de défense** permet de gérer les huit protections séparément ou en groupe. Changez le mot de passe initial de l’administrateur depuis **Mon compte**.

## Données et fonctions

La base persistante se trouve dans `data/secureweb.sqlite3`. À l’initialisation, elle contient trois comptes fictifs (`alice`, `bob`, `admin`), plusieurs notes privées pour chaque compte, et trois commentaires de démonstration. Elle conserve aussi les sessions actives et les paramètres de sécurité. Les données ne sont pas réinitialisées au redémarrage.

Chaque compte initial possède aussi deux notes balisées `LAB-DEMO-SOURCE` et `LAB-DEMO-TARGET`. Le formulaire **Modifier** permet d’éditer ses propres notes. Ces enregistrements facilitent le scénario pédagogique S7 du Lab ; SecureWeb reste autonome et n’a aucune dépendance envers le Lab.

Les protections configurables sont le hachage scrypt des mots de passe, la limitation des connexions, les requêtes SQL paramétrées, l’échappement HTML, les jetons CSRF, le contrôle de propriété, la protection des sessions et la journalisation des événements de sécurité.

Les utilisateurs peuvent gérer leurs notes et commentaires et changer leur mot de passe. Les administrateurs peuvent créer/modifier/suspendre/supprimer un compte, modifier son rôle, réinitialiser son mot de passe et modérer les commentaires.

## Vérifications

```powershell
pytest
```
