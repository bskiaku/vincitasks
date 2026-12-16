# Rapport de TP – CI/CD M1

Nom(s) : Bémy Samuel Tuazayamo
Dépôt : https://github.com/bskiaku/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

Ruleset `protect-main` appliqué à la branche par défaut :

| Règle | Risque couvert |
|---|---|
| Require a pull request before merging | Empêche tout push direct non relu sur la branche principale. |
| Required approvals : 0 (travail en solo) | GitHub interdit d'approuver sa propre PR ; la relecture est faite par un pair en commentaire. |
| Dismiss stale approvals | Une approbation devient caduque si du code est ajouté après la relecture. |
| Require conversation resolution | Aucune remarque de revue ne peut être ignorée avant la fusion. |
| Block force pushes | Empêche de réécrire ou d'effacer l'historique partagé. |
| Restrict deletions | Empêche la suppression accidentelle ou malveillante de `main`. |
| Bypass list vide | Personne, administrateur compris, ne peut contourner les règles. |
| CODEOWNERS | Désigne automatiquement les responsables à solliciter en revue, notamment pour les workflows CI. |

### Preuve du refus de push direct (capture)

![Refus du push direct](captures/refus-push.png)

Le push direct sur `main` est rejeté (`GH013: Repository rule violations` – « Changes must be made through a pull request »).

### Pull Request « priorite » (étape 5)

PR #8 (`feat/priorite-taches`) : ajout du champ `priorite` (basse, normale, haute ; `normale` par défaut, toute autre valeur refusée avec un code 400).

- Commits au format Conventional Commits : `feat: ajout du champ priorite`, `test: ajout des tests du champ priorite`.
- Trois tests ajoutés : priorité par défaut, priorité valide, priorité invalide refusée (400).
- Branche mise à jour avec `main` par un commit de fusion plutôt qu'un rebase, pour ne pas réécrire l'historique d'une branche déjà poussée.
- Les trois checks obligatoires étaient verts avant la fusion.
- Travail en solo : 0 approbation obligatoire, car GitHub interdit d'approuver sa propre PR. La relecture prévue était un commentaire d'un voisin sur la PR.
- Écart constaté : la PR a été fusionnée sans relecture ni modèle de PR rempli. Rien ne l'a empêché, puisqu'aucune approbation n'était exigée : avec un binôme, la règle « 1 approbation » aurait bloqué la fusion.
- Relecture : _à compléter (auteur et date du commentaire de relecture)._

### Premier pipeline CI (TP 1B)

- Durée totale du workflow : 24 s (job `test` : 20 s)
- Durée de l'étape `pip install` : 8 s, soit 40 % du job

### Analyse de l'échec volontaire

![Échec du test](captures/echec-test.png)

Le test `test_health` a été modifié pour attendre `"ko"`. Les logs de l'étape `pytest` indiquent la cause : `AssertionError: assert 'ok' == 'ko'`.

Délai entre le push et la connaissance de l'échec : environ 11 s entre le déclenchement du workflow (13:43:50) et l'échec de l'étape `pytest` (13:44:01), soit moins de 20 s après le commit.

Ce délai est important pour l'équipe : plus le retour est rapide, plus le développeur corrige tant qu'il a le contexte en tête, et moins du code cassé risque d'être fusionné ou de bloquer les autres. Un retour lent pousse à contourner la CI ou à empiler plusieurs changements avant de savoir lequel a cassé.

### Industrialisation du pipeline (TP 1C)

Le workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) est organisé ainsi :

| Élément | Choix | Raison |
|---|---|---|
| Job `Lint (ruff)` | Exécuté en premier, sous Python 3.12 | Une erreur de style ou de syntaxe est détectée en quelques secondes, sans lancer les tests. |
| Job `Tests (Python …)` | `needs: lint`, matrice 3.11 et 3.12, `fail-fast: false` | Les tests ne consomment des minutes que si le lint passe ; la matrice vérifie la compatibilité avec les deux versions supportées, et chaque version rend son verdict indépendamment. |
| Rapport JUnit | `actions/upload-artifact@v4` avec `if: always()`, un artefact par version, conservé 14 jours | Le rapport reste téléchargeable même quand les tests échouent, c'est-à-dire quand il est le plus utile. |
| `permissions: contents: read` | Droits minimaux du jeton `GITHUB_TOKEN` | Une action compromise ne peut ni pousser du code ni modifier le dépôt. |
| `concurrency` (`ci-${{ github.ref }}`, `cancel-in-progress: true`) | Une seule exécution par branche | Un nouveau push annule l'exécution devenue obsolète : moins d'attente et de minutes consommées. |
| `workflow_dispatch` | Lancement manuel possible | Relancer le pipeline sans créer de commit. |
| Badge CI | En tête du README | L'état de `main` est visible dès l'arrivée sur le dépôt. |

### Durée de `pip install` avant / après cache

Cache activé avec `cache: pip` et `cache-dependency-path: requirements-dev.txt` dans `actions/setup-python`. La clé du cache dépend du contenu de `requirements-dev.txt` : toute modification des dépendances invalide le cache.

| Durée de `pip install` | Lint (ruff) | Tests 3.11 | Tests 3.12 |
|---|---|---|---|
| Sans cache | 3 s | 4 s | 5 s |
| Avec cache, premier passage | 3 s | 3 s | 3 s |
| Avec cache, second passage | 2 s | 2 s | 3 s |

Durée totale des jobs (premier → second passage avec cache) : lint 9 s → 7 s, tests 3.11 13 s → 8 s, tests 3.12 15 s → 12 s.

Analyse :

- **Premier passage** : le cache est vide, pip télécharge tous les paquets. L'étape « Post Run actions/setup-python » enregistre ensuite le cache, ce qui ajoute 1 à 2 s en fin de job : ce passage n'est pas plus rapide.
- **Second passage** : le cache est restauré, pip installe depuis les fichiers locaux sans télécharger. Le gain est d'environ 1 à 2 s par job.
- **Gain limité** : VinciTasks a très peu de dépendances (Flask, pytest, ruff), donc l'installation est déjà courte. Sur un projet réel avec des dizaines de paquets lourds, le même cache ferait gagner des dizaines de secondes par job, multipliées par le nombre de jobs de la matrice et de pushs par jour.
- **Précision** : l'API GitHub donne les durées à la seconde près ; sur des valeurs de 2 à 5 s, une partie de l'écart tient à la variabilité des runners.

### Checks obligatoires

Règles ajoutées au ruleset `protect-main` :

| Règle | Risque couvert |
|---|---|
| Require status checks to pass : `Lint (ruff)`, `Tests (Python 3.11)`, `Tests (Python 3.12)` | Aucun code dont le lint ou les tests échouent ne peut être fusionné dans `main`. |
| Require branches to be up to date before merging | La CI est validée sur le code tel qu'il sera réellement après fusion, et non sur une base périmée qui masquerait un conflit logique. |

Preuve : la PR #7 (`test/pr-bloquee`) casse volontairement `test_health`. Les deux jobs de test échouent : les trois checks sont marqués « Required », le bouton de fusion est grisé et GitHub affiche « Merging is blocked due to failing merge requirements ».

![PR bloquée par les checks obligatoires](captures/pr-bloquee.png)

### Difficultés rencontrées

- Authentification SSH refusée (`Permission denied (publickey)`) : passage en HTTPS avec un Personal Access Token.
- Remote mal configuré à l'initialisation, corrigé avec `git remote set-url`.
- Dossier `.github/workflows` verrouillé par OneDrive lors des changements de branche.
- Commit du cache poussé après la fusion de la PR #4 : aucune PR ouverte, donc aucune exécution déclenchée. Il a fallu ouvrir une nouvelle PR (#6).
- Checks obligatoires non enregistrés au premier essai : la PR en échec affichait « Able to merge – Some non-required checks are failing ». Le ruleset a été corrigé avant la capture finale.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
