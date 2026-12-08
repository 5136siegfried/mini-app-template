# Checklist « prête pour la prod »

Une mini-app passe de `incubation` à `prod` quand tous les points sont cochés.

## Build & sécurité
- [ ] CI verte sur `main` (hadolint, build, Trivy sans CVE CRITICAL corrigeable)
- [ ] Image publiée sur GHCR, conteneur non-root
- [ ] Aucun secret dans le repo ni dans l'historique ; `.env.example` à jour
- [ ] Dependabot actif

## Exécution
- [ ] `GET /health` répond `200` ; le `HEALTHCHECK` passe à `healthy`
- [ ] Arrêt propre sur `SIGTERM`
- [ ] Limites CPU/RAM définies dans `compose.yaml`
- [ ] Aucun `ports:` publié ; exposition via Traefik uniquement

## Plateforme
- [ ] Stack déclarée dans le repo `infra` (Komodo) et déployée depuis Komodo
- [ ] Sonde Uptime Kuma créée (labels `kuma.*`)
- [ ] Logs visibles dans Loki, en JSON
- [ ] Métriques scrapées si `/metrics` existe (labels `prometheus.*`)

## Données
- [ ] Données persistantes : aucune, **ou** volume nommé avec `backup.enable: "true"`
- [ ] Restauration testée au moins une fois si données critiques

## Documentation
- [ ] Fiche d'identité du README remplie (statut, URL, données, dépendances)
- [ ] Procédure de retrait relue
