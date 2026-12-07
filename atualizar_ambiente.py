#!/usr/bin/env python3
"""Aplica a configuração PHP/permissões a um site já criado pela fábrica."""

import argparse
import shutil
import subprocess
from pathlib import Path

from factory.core import render_compose, render_php_ini


def update_site(project_dir: Path, runner=subprocess.run) -> int:
    project_dir = project_dir.resolve()
    required = ["docker-compose.yml", ".env", "passwords.env", "core", "data"]
    missing = [name for name in required if not (project_dir / name).exists()]
    if missing:
        print("ERRO: não parece ser um site existente da WP Site Factory. Faltando: " + ", ".join(missing))
        return 2

    compose_file = project_dir / "docker-compose.yml"
    ini_file = project_dir / "php" / "conf.d" / "99-wp-site-factory.ini"
    if ini_file.exists():
        print(f"ERRO: já existe uma configuração PHP em {ini_file}; não vou sobrescrevê-la automaticamente.")
        return 2
    backup_file = project_dir / "docker-compose.yml.before-dev-config"
    if backup_file.exists():
        print(f"ERRO: o backup já existe ({backup_file}); não vou sobrescrevê-lo.")
        return 2

    shutil.copy2(compose_file, backup_file)
    try:
        render_php_ini(project_dir)
        render_compose(project_dir)
        result = runner(
            ["docker", "compose", "config", "--quiet"],
            cwd=project_dir,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout or "docker compose config falhou").strip())
    except (OSError, RuntimeError) as exc:
        shutil.copy2(backup_file, compose_file)
        ini_file.unlink(missing_ok=True)
        print(f"ERRO: atualização revertida. {exc}")
        return 1

    print("Configuração atualizada e validada.")
    print(f"Backup do Compose original: {backup_file}")
    print("Dados do banco, arquivos do WordPress e passwords.env não foram alterados.")
    print("Agora execute: docker compose up -d --force-recreate")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Atualiza PHP e permissões de um site já existente.")
    parser.add_argument("project_dir", type=Path, help="Caminho completo da pasta do site dentro de Clientes.")
    args = parser.parse_args()
    raise SystemExit(update_site(args.project_dir))


if __name__ == "__main__":
    main()
