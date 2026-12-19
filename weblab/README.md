# Security Lab

Le Lab est une application Web autonome pour lancer des campagnes de vérification contre une application de test accessible en HTTP local. Il possède son propre tableau de bord et conserve ses rapports JSON dans `results/`.

Le Lab et SecureWeb sont deux applications distinctes : SecureWeb fonctionne même si le Lab est arrêté. Le Lab ne partage pas la base de données de SecureWeb, ne la réinitialise pas et ne lit pas ses journaux internes.

## Lancer le Lab sous Windows

Depuis PowerShell dans le dossier `weblab` :

```powershell
.\start_lab.bat
```

Le tableau de bord s’ouvre à [http://127.0.0.1:8770](http://127.0.0.1:8770). Le serveur du Lab reste dans sa propre fenêtre.

Lancement manuel :

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run_lab.py
```

## Lancer une campagne

1. Démarre SecureWeb séparément depuis le dossier parent avec `..\SecureWeb\start_secureweb.bat` ; il écoute par défaut sur `http://127.0.0.1:8765`.
2. Dans son espace d’administration, règle les défenses à examiner.
3. Dans le tableau de bord Lab, saisis l’adresse cible et les identifiants d’un compte utilisateur de test.
4. Lance la campagne : la console intégrée affiche en direct les scénarios, les requêtes HTTP, leurs codes de réponse et les verdicts. Ouvre ensuite le rapport détaillé depuis la console ou l’historique.

Seules les cibles `localhost`, `127.0.0.1` et `::1` en HTTP sont acceptées. Le moteur envoie des requêtes ordinaires aux pages de la cible et ne modifie pas ses options de sécurité. La campagne peut laisser des commentaires de test pour XSS, CSRF (si accepté) et trafic légitime. Elle ne remet pas les données à zéro.

Le rapport décrit les réponses visibles par HTTP. Il affiche la durée totale de campagne, le nombre de requêtes, le débit moyen, les latences moyenne/p50/p95/max et le volume des réponses, avec le détail par scénario. Il ne lit pas les journaux privés de la cible et ne mesure pas le CPU ou la mémoire de son processus.

Le scénario **S7 SQLi écriture contrôlée** teste uniquement les deux notes balisées `LAB-DEMO-SOURCE` et `LAB-DEMO-TARGET` du compte fourni. Il tente de modifier `notes.body` à travers le formulaire normal de SecureWeb, relève les valeurs avant, pendant et après, puis restaure les notes par HTTP. Le rapport détaille cette trace et chaque requête. Le bouton **Exporter en PDF** télécharge le rapport détaillé. Si le processus cible s’arrête avant la restauration, le rapport l’indique ; vérifie alors les notes de démonstration dans SecureWeb.

## Commande sans interface

```powershell
python -m engine.runner --target http://127.0.0.1:8765 --username alice --password alice123
```

## Vérifications

```powershell
pytest
```
