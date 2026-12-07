#!/usr/bin/env python3
"""Verifica a configuração e a prontidão de um site WP Site Factory."""

import argparse
from pathlib import Path

from factory.diagnostics import run_check


def main() -> None:
    parser = argparse.ArgumentParser(description="Verifica Docker, MariaDB, PHP e permissões de uploads.")
    parser.add_argument("project_dir", nargs="?", type=Path, default=Path.cwd(), help="Pasta do site (padrão: diretório atual).")
    args = parser.parse_args()
    raise SystemExit(run_check(args.project_dir))


if __name__ == "__main__":
    main()
