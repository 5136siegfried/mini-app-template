# APP_NAME

> Une phrase : ce que fait l'app et pour qui.

## Fiche d'identité

| Champ | Valeur |
|---|---|
| Statut | `incubation` · `prod` · `archivée` |
| Propriétaire | @5136siegfried |
| URL | https://APP_NAME.example.org |
| Serveur | VM1 (stack Komodo `APP_NAME`) |
| Données persistantes | aucune · volume `APP_NAME-data` (sauvegardé) |
| Dépendances externes | aucune · API X, base Y… |
| Créée le | AAAA-MM-JJ |

## Démarrer en local

```bash
cp .env.example .env
docker compose -f compose.yaml -f compose.dev.yaml up --build
curl http://localhost:8080/health
```

## Configuration

| Variable | Défaut | Rôle |
|---|---|---|
| `PORT` | `8080` | Port d'écoute dans le conteneur |
| `LOG_LEVEL` | `info` | Niveau de log |

## Déploiement

Push sur `main` → CI (lint, build, scan) → image `ghcr.io/5136siegfried/APP_NAME` →
Komodo détecte la nouvelle image et redéploie la stack sur la VM1.
Déclaration de la stack : voir `infra/komodo-stack.toml` (à copier dans le repo `infra`).

## Exploitation

Observabilité à trois niveaux — l'app ne fournit que le troisième :

| Niveau | Fourni par | Où |
|---|---|---|
| Hôte (CPU, RAM, disque de la VM) | `node-exporter` | 1 par VM, stack plateforme |
| Conteneur (CPU, RAM, réseau, redémarrages) | `cAdvisor` | 1 par VM, stack plateforme |
| Application (requêtes, erreurs, métier) | `/metrics` de l'app | optionnel, `prometheus.scrape=true` |

- Santé : `GET /health`
- Logs : Grafana → Explore → Loki → `{container="APP_NAME"}`
- Disponibilité : Uptime Kuma (sonde créée automatiquement par AutoKuma)

## Retirer l'app

1. Supprimer le bloc de la stack dans le repo `infra` et pousser.
2. Vérifier la suppression des volumes (après sauvegarde si besoin).
3. Passer le statut à `archivée` puis archiver le repo GitHub.
