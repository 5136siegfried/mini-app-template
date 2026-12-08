#!/usr/bin/env python3
"""Contrôle de conformité d'une mini-app au standard de la plateforme.

Usage :
    python3 scripts/check_platform.py            # mode app (repo généré)
    python3 scripts/check_platform.py --template # mode template (APP_NAME autorisé)

Code de sortie 1 si au moins une erreur. Les avertissements ne bloquent pas.
Dépendance : PyYAML (pip install pyyaml).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML manquant : pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
ALLOWED_STATUS = {"incubation", "prod", "archived"}
REQUIRED_FILES = ["CLAUDE.md", "AGENTS.md", "README.md", ".env.example", "Dockerfile",
                  "compose.yaml", "docs/PROD-READINESS.md", ".github/workflows/ci.yml"]
REQUIRED_LABELS = ["app.name", "app.owner", "app.repo", "app.status",
                   "traefik.enable", "prometheus.scrape"]

errors: list[str] = []
warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def labels_of(svc: dict) -> dict:
    raw = svc.get("labels") or {}
    if isinstance(raw, list):
        return dict(item.split("=", 1) if "=" in item else (item, "") for item in raw)
    return {str(k): str(v) for k, v in raw.items()}


def check_files() -> None:
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            err(f"fichier obligatoire absent : {rel}")


def check_git_hygiene() -> None:
    try:
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                                 text=True, check=True).stdout.splitlines()
    except (subprocess.CalledProcessError, FileNotFoundError):
        warn("pas de dépôt git : contrôle des fichiers suivis ignoré")
        return
    for f in tracked:
        name = Path(f).name
        if name == ".env" or name.endswith(".env.local") or name.endswith((".pem", ".key")):
            err(f"fichier sensible suivi par git : {f}")


def check_compose() -> dict:
    path = ROOT / "compose.yaml"
    if not path.is_file():
        return {}
    data = yaml.safe_load(path.read_text()) or {}
    services = data.get("services") or {}
    if not services:
        err("compose.yaml : aucun service")
    for name, svc in services.items():
        where = f"compose.yaml › {name}"
        if svc.get("ports"):
            err(f"{where} : 'ports' publiés interdits (exposer via Traefik)")
        if svc.get("network_mode") == "host":
            err(f"{where} : network_mode host interdit")
        if svc.get("privileged"):
            err(f"{where} : privileged interdit")
        hc = svc.get("healthcheck")
        if not hc or hc.get("disable"):
            err(f"{where} : healthcheck obligatoire")
        if not svc.get("restart"):
            err(f"{where} : politique 'restart' manquante")
        limits = ((svc.get("deploy") or {}).get("resources") or {}).get("limits") or {}
        if not limits.get("memory"):
            err(f"{where} : limite mémoire (deploy.resources.limits.memory) manquante")
        if not limits.get("cpus"):
            warn(f"{where} : limite CPU absente")
        if not svc.get("logging"):
            err(f"{where} : rotation des logs ('logging') manquante")
        image = str(svc.get("image", ""))
        if image and not image.startswith(("ghcr.io/", "${IMAGE")):
            warn(f"{where} : image hors GHCR ({image})")
        if image.endswith(":latest") and "${" not in image:
            warn(f"{where} : tag ':latest' figé, préférer ${{IMAGE_TAG}}")
        for vol in svc.get("volumes") or []:
            src = vol.split(":", 1)[0] if isinstance(vol, str) else str(vol.get("source", ""))
            if src.startswith(("/", "./", "../", "~")) and "docker.sock" in src:
                err(f"{where} : montage du socket Docker interdit")
            elif src.startswith(("/", "~")):
                warn(f"{where} : bind mount absolu '{src}', préférer un volume nommé")

        labels = labels_of(svc)
        for key in REQUIRED_LABELS:
            if key not in labels:
                err(f"{where} : label obligatoire absent : {key}")
        status = labels.get("app.status")
        if status and status not in ALLOWED_STATUS:
            err(f"{where} : app.status '{status}' invalide ({', '.join(sorted(ALLOWED_STATUS))})")
        if labels.get("traefik.enable") == "true":
            if not any(k.endswith(".rule") for k in labels if k.startswith("traefik.http.routers.")):
                err(f"{where} : Traefik activé sans règle de routage")
            if not any(k.endswith("loadbalancer.server.port") for k in labels):
                err(f"{where} : Traefik activé sans port de service")
        if not any(re.match(r"kuma\.[^.]+\.http\.url$", k) for k in labels):
            err(f"{where} : sonde AutoKuma absente (kuma.<id>.http.url)")
        if labels.get("prometheus.scrape") == "true" and not labels.get("prometheus.port"):
            err(f"{where} : prometheus.scrape=true sans prometheus.port")

    for vname, vol in (data.get("volumes") or {}).items():
        vlabels = labels_of(vol or {})
        if vlabels.get("backup.enable") not in {"true", "false"}:
            err(f"compose.yaml › volume {vname} : label backup.enable \"true\"/\"false\" obligatoire")
    return data


def check_env_documented() -> None:
    compose = (ROOT / "compose.yaml").read_text() if (ROOT / "compose.yaml").is_file() else ""
    example = (ROOT / ".env.example").read_text() if (ROOT / ".env.example").is_file() else ""
    documented = set(re.findall(r"^\s*#?\s*([A-Z][A-Z0-9_]*)=", example, re.M))
    for var, has_default in re.findall(r"\$\{([A-Z][A-Z0-9_]*)(:?-[^}]*)?\}", compose):
        if not has_default and var not in documented:
            err(f".env.example : variable '{var}' utilisée sans défaut et non documentée")


def check_dockerfile() -> None:
    path = ROOT / "Dockerfile"
    if not path.is_file():
        return
    lines = [l.strip() for l in path.read_text().splitlines() if l.strip() and not l.strip().startswith("#")]
    froms = [l.split()[1] for l in lines if l.upper().startswith("FROM ")]
    for img in froms:
        if img.lower() == "scratch" or img in {l.split()[-1] for l in lines if " AS " in l.upper()}:
            continue
        if ":" not in img.split("/")[-1] and "@" not in img:
            err(f"Dockerfile : image de base non épinglée : {img}")
        elif img.endswith(":latest"):
            err(f"Dockerfile : image de base en ':latest' : {img}")
    users = [l.split(None, 1)[1] for l in lines if l.upper().startswith("USER ")]
    if not users or users[-1].split(":")[0] in {"root", "0"}:
        err("Dockerfile : le conteneur doit tourner en utilisateur non-root (USER)")
    if not any(l.upper().startswith("HEALTHCHECK") for l in lines):
        err("Dockerfile : HEALTHCHECK manquant")


def check_placeholders(template: bool) -> None:
    if template:
        return
    for p in ROOT.rglob("*"):
        if not p.is_file() or ".git" in p.parts or "scripts" in p.parts:
            continue
        try:
            text = p.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        if "APP_NAME" in text:
            err(f"{p.relative_to(ROOT)} : placeholder APP_NAME restant (lancer scripts/init-app.sh)")
    readme = (ROOT / "README.md").read_text() if (ROOT / "README.md").is_file() else ""
    if "AAAA-MM-JJ" in readme:
        err("README.md : date de création non renseignée")
    if "Une phrase : ce que fait l'app" in readme:
        warn("README.md : description de l'app non rédigée")


def check_prod_gate(compose: dict) -> None:
    """Exigences supplémentaires quand une app est déclarée en prod."""
    for name, svc in (compose.get("services") or {}).items():
        if labels_of(svc).get("app.status") != "prod":
            continue
        readme = (ROOT / "README.md").read_text()
        if "`incubation` · `prod` · `archivée`" in readme:
            err(f"{name} en prod : statut du README non renseigné")
        if "example.org" in (ROOT / "compose.yaml").read_text():
            warn(f"{name} en prod : domaine par défaut example.org encore présent")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", action="store_true", help="mode template : placeholders autorisés")
    args = parser.parse_args()

    check_files()
    check_git_hygiene()
    compose = check_compose()
    check_env_documented()
    check_dockerfile()
    check_placeholders(args.template)
    check_prod_gate(compose)

    for w in warnings:
        print(f"⚠️  {w}")
    for e in errors:
        print(f"❌ {e}")
    if errors:
        print(f"\nConformité plateforme : ÉCHEC ({len(errors)} erreur(s), {len(warnings)} avertissement(s))")
        return 1
    print(f"✅ Conformité plateforme : OK ({len(warnings)} avertissement(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
