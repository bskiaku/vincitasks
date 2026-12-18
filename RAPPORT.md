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
- Travail en solo : 0 approbation obligatoire, car GitHub interdit d'approuver sa propre PR. Aucune relecture par un pair n'a pu être obtenue.
- Écart constaté : la PR a été fusionnée sans relecture ni modèle de PR rempli. Rien ne l'a empêché, puisqu'aucune approbation n'était exigée : avec un binôme, la règle « 1 approbation » aurait bloqué la fusion.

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

### TP 2A – Construire et publier l'image

#### Dockerfile

| Exigence | Mise en œuvre |
|---|---|
| Multi-stage | Étape `build` qui installe les dépendances dans `/install` ; l'image finale ne copie que ce résultat. |
| Image de base | `python:3.12-slim` |
| Non root | Utilisateur `vincitasks`, UID 10001 (`USER 10001`) |
| Serveur | `gunicorn -b 0.0.0.0:8000 wsgi:app` |
| Version | `ARG APP_VERSION` recopié dans `ENV APP_VERSION` |
| Base SQLite | `VINCITASKS_DB=/tmp/vincitasks.db` |
| Healthcheck | Appel de `/health` en Python (pas de curl dans l'image slim) |

Les dépendances sont installées avant la copie du code, ce qui permet de profiter du cache des couches. `.dockerignore` exclut `.git`, `.github`, `.venv`, `tests`, `*.db`, les caches et la documentation.

#### Test en local

![Test local](captures/j2-test-local.png)

`/health` renvoie `{"status":"ok","version":"0.0.1-local"}`, et le conteneur tourne sous `uid=10001(vincitasks)`.

| Image | Taille sur disque | Taille du contenu |
|---|---|---|
| `vincitasks:local` (python:3.12-slim) | 196 MB | 47,4 MB |
| `vincitasks:full` (python:3.12) | 1,64 GB | 422 MB |

L'image slim est environ 8 fois plus légère : elle se déploie plus vite et réduit la surface d'attaque.

#### Publication depuis le pipeline

Le workflow `cd.yml` se déclenche sur `main` et sur les tags `v*.*.*`. Le job `image` a uniquement les permissions `contents: read` et `packages: write`. Il se connecte à GHCR avec `GITHUB_TOKEN` (aucun secret en clair), calcule les tags `type=sha` et `type=semver`, passe `APP_VERSION` en build-arg et utilise le cache `type=gha`.

![Checks obligatoires](captures/j2-pr-checks.png)
![CD au vert](captures/j2-cd-vert.png)

#### Première version

![Package GHCR](captures/j2-packages.png)

Digest de l'image 1.0.0 :
`ghcr.io/bskiaku/vincitasks@sha256:bf2602351d370a11722a1bf7acaf356b7bcdca64765fff443699928b0601829c`

**Tag ou digest** : un tag (`1.0.0`, `sha-eda1bfa`) est une étiquette lisible qui peut être déplacée vers une autre image. Le digest `sha256:` est l'empreinte du contenu de l'image : il désigne de façon unique et immuable les mêmes octets, c'est pourquoi on déploie par digest.

### TP 2B – Déploiement continu

| Environnement | Règles |
|---|---|
| recette | Aucun reviewer ; branches autorisées : `main` et tags `v*` |
| production | Required reviewers : bskiaku ; branches autorisées : `main` et tags `v*` |

Le pipeline enchaîne `image` → `deploy-recette` → `deploy-production`. Les jobs de déploiement n'ont que `contents: read` et `packages: read`. Ils déploient par digest (`ghcr.io/bskiaku/vincitasks@sha256:…`), puis lancent un test de fumée qui vérifie la version renvoyée par `/health`. Le job de production écrit un résumé (image, version, commit, auteur) dans `$GITHUB_STEP_SUMMARY`.

![Pipeline complet](captures/j2-cd-deploiement.png)
![Attente d'approbation](captures/j2-approbation.png)

### TP 2C – Release et retour arrière

#### Release v1.1.0

Le job `release` s'exécute uniquement sur les tags, après la production, avec `contents: write`. Il lance `gh release create --generate-notes --verify-tag`. La release v1.1.0 est publiée.

**Justification semver** : v1.1.0 est un incrément mineur, car elle ajoute une fonctionnalité rétrocompatible : le champ `priorite`, optionnel, avec la valeur par défaut `normale`. Les clients existants de l'API ne sont pas impactés.

#### Workflow de retour arrière

`rollback.yml` (`workflow_dispatch`, entrée `version` obligatoire) s'exécute dans l'environnement `production`, donc avec approbation. Il vérifie le format `X.Y.Z` de la version, tire `ghcr.io/bskiaku/vincitasks:<version>` (et échoue explicitement si l'image n'existe pas), déploie par digest puis lance le test de fumée avec cette version.

#### Exercice d'incident (1.1.0 → 1.0.0)

![Rollback réussi](captures/j2-rollback.png)

| Mesure | Valeur |
|---|---|
| Temps de restauration (déclenchement → test de fumée réussi) | 11 min 18 s |
| Part due à l'attente d'approbation | environ 10 min |
| Exécution technique | moins d'une minute |

L'essentiel du délai vient de l'attente d'approbation. L'exécution est rapide, car l'image 1.0.0 est déjà dans le registre.

Deux idées pour réduire ce temps :
1. **Plusieurs approbateurs** (équipe d'astreinte), pour ne pas dépendre de la disponibilité d'une seule personne.
2. **Retour arrière automatique** si le test de fumée de production échoue, complété par une alerte de monitoring sur `/health` pour détecter plus tôt.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

### TP 3B – Pipeline de sécurité

#### Étape 7 · Contenu de `security.yml`

Déclencheurs : `push` sur `main`, `pull_request` vers `main`, `schedule` hebdomadaire (`0 6 * * 1`, lundi 6 h UTC) et `workflow_dispatch`. Le workflow démarre avec `permissions: {}` ; chaque job reçoit ses seuls droits. Les cinq jobs n'ont pas de `needs:` et s'exécutent donc **en parallèle**.

| Job | Outil | Configuration | Bloquant ? | Droits |
|---|---|---|---|---|
| `secrets` | gitleaks | historique complet (`fetch-depth: 0`), `.gitleaksignore` | Oui | `contents: read`, `pull-requests: read` |
| `sast` | Semgrep (conteneur `semgrep/semgrep`) | `--config p/python --config p/owasp-top-ten --sarif`, envoi via `upload-sarif` (même en cas d'échec, `if: always()`) | Non : Semgrep sans `--error` rend 0 même avec des résultats | `contents: read`, `security-events: write` |
| `bandit` | Bandit | `bandit -r app wsgi.py --severity-level medium` | Oui | `contents: read` |
| `sca` | pip-audit + Trivy `fs` | `pip-audit -r requirements.txt` ; Trivy `HIGH,CRITICAL`, `ignore-unfixed`, `exit-code: 1` (lancé même si pip-audit échoue) | Oui | `contents: read` |
| `image` | Trivy `image` + SBOM | `docker build`, scan (mêmes seuils), SBOM CycloneDX archivé 90 jours avec `upload-artifact` | Oui | `contents: read` |

Le SBOM est généré et archivé avec `if: always()` : l'inventaire des composants est conservé (R6, R10) même quand le scan bloque.

**Difficulté rencontrée.** Le job `sast` échouait alors qu'il ne doit pas être bloquant. Semgrep s'arrêtait avec le **code 7** (configuration introuvable) : le ruleset avait été écrit `p/owasp-topten`, qui renvoie 404 sur le registre Semgrep. Le nom correct est `p/owasp-top-ten`. Diagnostic fait en local avec `docker run semgrep/semgrep`, en testant chaque ruleset séparément.

Autre correction : `upload-sarif@v3` a été remplacé par `@v4`, la v3 étant dépréciée.

#### Étape 8 · Contrôles obligatoires sur `main`

Checks ajoutés au ruleset `protect-main` (Settings › Rules › Rulesets › Require status checks to pass), en plus de ceux du jour 1 :

- `Secrets (gitleaks)`
- `Bandit`
- `SCA (pip-audit et Trivy)`
- `Image (Trivy et SBOM)`

`SAST (Semgrep)` n'est volontairement **pas** requis : c'est un rapport, consultable dans Security › Code scanning.

Résultat sur le code actuel (PR #33) : `secrets` passe, car les secrets révoqués sont listés dans `.gitleaksignore`. `bandit`, `sca` et `image` échouent, donc la fusion est bloquée.

<!-- Capture à ajouter : PR #33 bloquée + onglet Security › Code scanning -->

#### Problèmes détectés

**Code (SAST)**

| # | Outil | Règle | Fichier:ligne | Sévérité | Problème |
|---|---|---|---|---|---|
| 1 | Bandit | B608 `hardcoded_sql_expressions` | `app/routes.py:72` | Moyenne (confiance basse) | Requête SQL construite par concaténation de `q` |
| 1 | Semgrep | `tainted-sql-string` | `app/routes.py:72` | ERROR | Même faille : injection SQL (`?q=' OR '1'='1`) |
| 2 | Bandit | B506 `yaml_load` | `app/routes.py:80` | Moyenne (confiance haute) | `yaml.load(..., Loader=yaml.Loader)` permet d'instancier des objets Python arbitraires |
| 2 | Semgrep | `avoid-pyyaml-load` | `app/routes.py:80` | ERROR | Même faille : exécution de code via `!!python/object/apply` |
| 3 | Bandit | B104 `hardcoded_bind_all_interfaces` | `wsgi.py:6` | Moyenne | Écoute sur `0.0.0.0` |
| 3 | Semgrep | `avoid_app_run_with_bad_host` | `wsgi.py:6` | WARNING | Même ligne : `app.run(host="0.0.0.0", debug=True)`. Le mode debug expose le débogueur Werkzeug, qui permet d'exécuter du code à distance |
| 4 | Semgrep | `github-actions-mutable-action-tag` | `cd.yml`, `ci.yml`, `rollback.yml`, `security.yml` (14 occurrences) | WARNING | Actions tierces référencées par tag (`@v2`, `@v4`, `@v0.36.0`) et non par SHA : un tag peut être déplacé vers du code malveillant |

Bandit et Semgrep convergent sur les trois failles applicatives. Semgrep va plus loin : il couvre aussi les workflows GitHub Actions, et son analyse de flux (taint) confirme que `q` vient bien de la requête HTTP. Bandit ne fait qu'un repérage syntaxique, d'où sa confiance basse sur B608.

**Dépendances (SCA, pip-audit)** : 14 vulnérabilités distinctes dans 4 paquets.

| Paquet | Version | Vulnérabilités (CVE) | Corrigé en |
|---|---|---|---|
| Flask | 3.0.3 | CVE-2026-27205 (en-tête `Vary: Cookie` manquant, fuite de session via cache) | 3.1.3 |
| Werkzeug | 3.0.3 | CVE-2024-49766, CVE-2024-49767 (DoS sur multipart), CVE-2025-66221, CVE-2026-21860, CVE-2026-27199, CVE-2026-102598 (`safe_join` et noms de périphériques Windows) | 3.1.9 |
| Jinja2 | 3.1.4 | CVE-2024-56326, CVE-2024-56201, CVE-2025-27516 (évasion de la sandbox) | 3.1.6 |
| requests | 2.31.0 | CVE-2024-35195 (`verify=False` persistant), CVE-2024-47081 (fuite de `.netrc`), CVE-2026-25645 | 2.33.0 |

Pour les dépendances Python, Trivy `fs` ne remonte **rien** au seuil `HIGH,CRITICAL` : ces CVE sont classées moyennes ou basses. C'est donc pip-audit, sans filtre de sévérité, qui bloque. Les deux outils sont complémentaires : pip-audit est plus exhaustif sur Python, Trivy couvre aussi l'OS de l'image.

**Image (Trivy `image`)** : 11 vulnérabilités HIGH (6 CVE distinctes) dans les paquets Debian 13 de l'image de base `python:3.12-slim`, toutes avec un correctif disponible.

| Paquet(s) | CVE | Sévérité | Corrigé en |
|---|---|---|---|
| `libc-bin`, `libc6` | CVE-2026-136270 (glibc, élévation de privilèges) | HIGH | 2.41-12+deb13u6 |
| `libssl3t64`, `openssl`, `openssl-provider-legacy` | CVE-2026-107494, CVE-2026-124709 (DoS QUIC) | HIGH | 3.5.10-1~deb13u1 |
| `libzstd1` | CVE-2026-124851 (fuite d'information) | HIGH | 1.5.7+dfsg-1+deb13u1 |
| `login.defs`, `passwd` | CVE-2026-150246 (shadow-utils, élévation locale) | HIGH | 1:4.17.5-0+deb13u1 |

Piste de correction (TP 3C) : reconstruire sur une image de base à jour, ou ajouter `apt-get upgrade` dans le Dockerfile.

**Secrets (gitleaks)** : aucun nouveau secret ; les empreintes des secrets révoqués sont dans `.gitleaksignore`.

#### Étape 9 : corriger le code

Le travail a été fait sur la branche `fix/securite`. Méthode : écrire le test d'abord, constater qu'il échoue, puis corriger.

Les tests sont dans `tests/test_security.py` :

| Test | Ce qu'il vérifie |
|---|---|
| `test_recherche_injection_sql` | `GET /tasks/search?q=' OR '1'='1` ne renvoie aucune tâche |
| `test_import_yaml_objet_python_refuse` | Un document YAML contenant `!!python/object/apply:os.system` est refusé (400) |
| `test_serveur_dev_securise` | `wsgi.py` ne lance pas le serveur avec `debug=True` ni sur `0.0.0.0` |

**Sur l'ancien code : 3 tests en échec.**
- La recherche renvoyait toutes les tâches : `' OR '1'='1` rendait la condition SQL toujours vraie.
- L'import YAML exécutait la commande et répondait 201 au lieu de 400.
- `wsgi.py` contenait `debug=True` et `host="0.0.0.0"`.

![Tests en échec](captures/j3-tests-echec.png)

Corrections :

| Faille | Avant | Après |
|---|---|---|
| Injection SQL (`app/routes.py`) | `q` concaténé dans la requête | Requête paramétrée : `LIKE ?` avec `f"%{q}%"` |
| Désérialisation YAML (`app/routes.py`) | `yaml.load(..., Loader=yaml.Loader)` | `yaml.safe_load`, erreur 400 si le document est invalide ou n'est pas une liste |
| Serveur de dev (`wsgi.py`) | `app.run(host="0.0.0.0", port=8000, debug=True)` | `app.run(host="127.0.0.1", port=8000)` |

**Après correction : 12 tests passent** (les 9 existants et les 3 de sécurité). Bandit `--severity-level medium` ne remonte plus rien.

![Tests au vert](captures/j3-tests-succes.png)

#### Étape 10 : mise à jour des dépendances

pip-audit sur l'ancien `requirements.txt` : **25 vulnérabilités dans 4 paquets**.

| Paquet | Avant | Après | Vulnérabilités corrigées |
|---|---|---|---|
| Flask | 3.0.3 | 3.1.3 | CVE-2026-27205 |
| Werkzeug | 3.0.3 | 3.1.9 | CVE-2024-49766, CVE-2024-49767, CVE-2025-66221, CVE-2026-21860, CVE-2026-27199, CVE-2026-102598 |
| Jinja2 | 3.1.4 | 3.1.6 | CVE-2024-56201, CVE-2024-56326, CVE-2025-27516 |
| requests | 2.31.0 | 2.34.2 | CVE-2024-35195, CVE-2024-47081, CVE-2026-25645 |
| gunicorn | 22.0.0 | 27.0.1 | Mise à jour par précaution (version récente) |
| PyYAML | 6.0.2 | 6.0.5 | Mise à jour proposée par Dependabot |

Flask et Werkzeug ont été mis à jour ensemble : Flask 3.1 a besoin de Werkzeug 3.1, ce qui explique l'échec de la PR Dependabot qui mettait à jour Flask seul.

Après mise à jour : tests au vert, `pip-audit -r requirements.txt` affiche `No known vulnerabilities found`, et l'image démarre correctement (`/health` répond).

![pip-audit sans vulnérabilité](captures/j3-pip-audit.png)

#### Étape 11 : vulnérabilités de l'image et exception

Le scan Trivy de l'image a trouvé des failles HIGH dans les paquets système de l'image de base Debian. Toutes avaient un correctif disponible :

| Paquet | CVE | Installé | Corrigé |
|---|---|---|---|
| libc-bin, libc6 | CVE-2026-136270 | 2.41-12+deb13u5 | 2.41-12+deb13u6 |
| libssl3t64, openssl, openssl-provider-legacy | CVE-2026-107494, CVE-2026-124709 | 3.5.9-1~deb13u1 | 3.5.10-1~deb13u1 |
| libzstd1 | CVE-2026-124851 | 1.5.7+dfsg-1 | 1.5.7+dfsg-1+deb13u1 |
| login.defs, passwd | CVE-2026-150246 | 1:4.17.4-2 | 1:4.17.5-0+deb13u1 |

La règle R3 interdit une faille haute disposant d'un correctif : on a donc corrigé, et non ignoré. Le Dockerfile met maintenant à jour les paquets système dans l'image finale :

    RUN apt-get update \
        && apt-get upgrade -y --no-install-recommends \
        && rm -rf /var/lib/apt/lists/*

Le job Image passe ensuite au vert.

Comme aucune faille ne reste sans correctif, `.trivyignore` contient une **exception fictive** qui montre le format attendu par la règle R8 :

    # Identifiant    : CVE-2099-00001
    # Composant      : exemple-lib 1.0.0
    # Justification  : aucun correctif publié ; la fonction vulnérable n'est pas utilisée par VinciTasks
    # Validé par     : RSSI VinciTasks (fictif), le 18/12/2026
    # Expiration     : 17/01/2027 (30 jours) ; à réexaminer avant cette date
    CVE-2099-00001 exp:2027-01-17

Trivy applique lui-même la date d'expiration (`exp:`) : passé cette date, l'exception ne s'applique plus et la faille redevient bloquante.

#### Fusion

Les alertes Semgrep `github-actions-mutable-action-tag` (actions non épinglées par SHA) ont été fermées en « Won't fix », avec une justification : seules `checkout` et `setup-python` doivent être épinglées selon le TP, et le risque résiduel est documenté. La PR a ensuite été fusionnée avec tous les contrôles au vert.

![PR verte](captures/j3-pr-verte.png)

#### Étape 12 : matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| R1 – Aucun secret dans le code ni l'historique, révocation sous 24 h | gitleaks (règles et entropie), push protection GitHub | Pre-commit sur le poste, job `secrets` de `security.yml` (historique complet), au push chez GitHub | Commit refusé en local, job `Secrets (gitleaks)` vert, `.gitleaksignore` daté | Les anciens secrets restent dans l'historique (révoqués, pas de réécriture). Le hook pre-commit peut être contourné avec `--no-verify`. La révocation sous 24 h reste une action humaine. |
| R2 – Revue par une personne distincte et approbation tracée avant production | Ruleset `protect-main` (PR obligatoire, résolution des conversations), environnement `production` avec relecteur requis | GitHub : fusion des PR et job `deploy-production` | Historique des PR et des revues, journal des déploiements approuvés | L'option « Prevent self-review » n'est pas activée : l'auteur peut approuver son propre déploiement. Proposition : un second relecteur obligatoire. |
| R3 – Aucune vulnérabilité haute ou critique corrigeable en production | pip-audit, Trivy `fs` et Trivy `image` (HIGH et CRITICAL, `ignore-unfixed`, `exit-code 1`) | Jobs `sca` et `image` de `security.yml`, checks obligatoires de `main` | Jobs verts, rapports dans les logs | Les failles sans correctif ne bloquent pas (`ignore-unfixed`). Une CVE peut apparaître après le déploiement : le scan hebdomadaire la détecte, mais ne redéploie pas automatiquement. |
| R4 – Analyse de sécurité à chaque modification, anomalies moyennes ou plus bloquantes | Bandit `--severity-level medium` (bloquant), Semgrep `p/python` et `p/owasp-topten` | Jobs `bandit` et `sast` à chaque PR et push sur `main` | Job Bandit vert, alertes SARIF dans Security › Code scanning | Semgrep n'est pas bloquant (rapport seulement). Le SAST ne voit pas la configuration réelle ni le comportement à l'exécution. |
| R5 – Image de base minimale, sans root, analysée avant publication | Dockerfile `python:3.12-slim` multi-stage, `USER 10001`, `apt-get upgrade`, scan Trivy de l'image | Dockerfile, job `image` de `security.yml`, check obligatoire avant fusion | Job Image vert, `docker exec … id` → `uid=10001` | Le scan a lieu sur la PR, pas dans `cd.yml` juste avant la publication. Proposition : ajouter le scan Trivy dans le job `image` de `cd.yml`. |
| R6 – SBOM produit et conservé pour chaque version | Trivy `format: cyclonedx` | Job `image` de `security.yml` | Artefact `sbom-cyclonedx` (90 jours) | Le SBOM n'est pas attaché aux releases (`v1.x.x`) et n'est gardé que 90 jours. Proposition : le générer dans `cd.yml` et le joindre à la release GitHub. |
| R7 – Moindre privilège, secrets dans un gestionnaire dédié | `permissions: {}` puis droits par job, `persist-credentials: false`, actions épinglées par SHA, secrets d'environnement GitHub | Tous les workflows, environnement `production` | Fichiers de workflow relus en PR, secret `SECRET_KEY` masqué (`***`) dans les logs | Les secrets GitHub ne sont pas un coffre dédié (pas de rotation automatique ni d'audit détaillé). Seuls `checkout` et `setup-python` sont épinglés par SHA. Proposition : OIDC avec un coffre (Vault, Azure Key Vault). |
| R8 – Dérogation justifiée, validée par le RSSI, 30 jours maximum | `.trivyignore` avec `exp:` (expiration appliquée par Trivy), `.gitleaksignore` | Fichiers du dépôt, modifiés uniquement par PR relue | Historique Git des fichiers d'exception, date d'expiration | La validation par le RSSI n'est pas imposée techniquement (simple commentaire). `.gitleaksignore` n'a pas de date d'expiration. Proposition : CODEOWNERS avec le RSSI comme relecteur obligatoire sur ces fichiers. |
| R9 – Tests de sécurité dynamiques en recette avant production | **Non couverte** | — | — | Aucun DAST dans le pipeline. Proposition : ajouter un scan OWASP ZAP (`zaproxy/action-baseline`) dans `deploy-recette`, bloquant avant `deploy-production`. |
| R10 – Journaux et preuves conservés au moins 90 jours | Rétention GitHub Actions, artefacts avec `retention-days: 90` | Paramètres du dépôt, `upload-artifact` | SBOM conservé 90 jours, logs des exécutions | Les preuves restent dans GitHub, dont la rétention peut être réduite par un administrateur. Le rapport JUnit et les logs ne sont pas exportés. Proposition : exporter les preuves vers un stockage dédié (archivage, SIEM). |


## Jour 4 – DAST, non-régression, performance du pipeline
