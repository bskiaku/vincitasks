# Rapport CI/CD – VinciTasks

## Jour 1

### Règles activées sur `main` (ruleset `protect-main`)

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

### Preuve du refus de push direct

![Refus du push direct](captures/refus-push.png)

Le push direct sur `main` est rejeté (`GH013: Repository rule violations` – « Changes must be made through a pull request »).
