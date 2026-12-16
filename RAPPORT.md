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

### Premier pipeline CI (TP 1B)

- Durée totale du workflow : 24 s (job `test` : 20 s)
- Durée de l'étape `pip install` : XX s

### Analyse de l'échec volontaire

![Échec du test](captures/echec-test.png)

Le test `test_health` a été modifié pour attendre `"ko"`. Les logs de l'étape `pytest` indiquent la cause : `AssertionError: assert 'ok' == 'ko'`.

Délai entre le push et la connaissance de l'échec : environ XX s.

Ce délai est important pour l'équipe : plus le retour est rapide, plus le développeur corrige tant qu'il a le contexte en tête, et moins du code cassé risque d'être fusionné ou de bloquer les autres. Un retour lent pousse à contourner la CI ou à empiler plusieurs changements avant de savoir lequel a cassé.

### Durée du pipeline avant / après cache

- Sans cache : XX s
- Avec cache, premier passage : XX s
- Avec cache, second passage : XX s

### Difficultés rencontrées

- Authentification SSH refusée (`Permission denied (publickey)`) : passage en HTTPS avec un Personal Access Token.
- Remote mal configuré à l'initialisation, corrigé avec `git remote set-url`.
- Dossier `.github/workflows` verrouillé par OneDrive lors des changements de branche.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
