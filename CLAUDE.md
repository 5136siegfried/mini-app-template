# Règles de la plateforme — à lire avant toute modification

Ce repo est une **mini-app** issue de `mini-app-template`. Elle sera déployée par Komodo
sur la VM1, surveillée depuis la VM2. Ces règles ne sont pas négociables : si une demande
les contredit, signale-le au lieu de les contourner.

## Contrat d'exécution
- L'app écoute sur `0.0.0.0:${PORT}` (défaut `8080`). Toute la config passe par des variables d'environnement.
- Endpoint `GET /health` obligatoire : `200` + `{"status":"ok"}` si l'app est opérationnelle, sans appel externe lent.
- Endpoint `GET /metrics` (format Prometheus) **optionnel** ; s'il existe, passer `prometheus.scrape=true` dans `compose.yaml`.
- Logs **sur stdout/stderr uniquement**, une ligne JSON par événement : `{"ts","level","msg",...}`. Jamais de fichiers de log.
- L'app doit s'arrêter proprement sur `SIGTERM` (< 10 s).

## Conteneur
- Garder la structure du `Dockerfile` : multi-stage, utilisateur non-root, `HEALTHCHECK` conservé.
- Pas d'image `:latest` en base : versions épinglées (ex. `python:3.13-slim`).
- Aucune donnée persistante dans le conteneur : uniquement dans les volumes nommés déclarés dans `compose.yaml`.

## compose.yaml
- **Ne jamais publier de port** (`ports:` interdit). L'exposition passe par les labels Traefik.
- Ne pas supprimer : `healthcheck`, `restart`, `logging`, `deploy.resources.limits`, labels `traefik.*`, `kuma.*`, `prometheus.*`, `app.*`.
- Le nom de l'app est posé une fois par `scripts/init-app.sh` ; ne pas le modifier à la main.
- Un volume qui contient des données à garder porte le label `backup.enable: "true"`.

## Secrets
- Aucun secret dans le code, le Dockerfile, compose.yaml ou l'historique git.
- Toute nouvelle variable est ajoutée dans `.env.example` avec une valeur factice et un commentaire.
- Les vraies valeurs vivent dans Komodo (variables/secrets de la stack), jamais dans le repo.

## Dépendances et qualité
- Dépendances épinglées (lockfile ou versions exactes).
- La CI doit rester verte : build, lint du Dockerfile (hadolint), scan Trivy sans CVE CRITICAL corrigeable.
- Ne pas désactiver ni affaiblir un job de CI pour faire passer un changement.

## Documentation
- Tenir `README.md` à jour (section « Fiche d'identité » remplie).
- Toute nouvelle variable, volume ou dépendance externe y est documenté.

## Avant de dire « terminé »
Vérifier `docs/PROD-READINESS.md` et indiquer quels points restent ouverts.
