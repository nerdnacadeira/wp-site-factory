"""Diagnóstico rápido do ambiente de desenvolvimento WordPress."""

import json
import subprocess
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

EXPECTED_PHP = {
    "upload_max_filesize": "128M",
    "post_max_size": "160M",
    "memory_limit": "512M",
    "max_execution_time": "300",
    "max_input_time": "300",
    "max_file_uploads": "50",
}

PHP_CHECK = r'''<?php
$d = '/var/www/html/wp-content/uploads';
$f = $d . '/.wp-site-factory-write-check';
$w = is_dir($d) && is_writable($d) && file_put_contents($f, 'ok') !== false;
if (file_exists($f)) {
    unlink($f);
}
echo json_encode([
    'upload_max_filesize' => ini_get('upload_max_filesize'),
    'post_max_size' => ini_get('post_max_size'),
    'memory_limit' => ini_get('memory_limit'),
    'max_execution_time' => ini_get('max_execution_time'),
    'max_input_time' => ini_get('max_input_time'),
    'max_file_uploads' => ini_get('max_file_uploads'),
    'uploads_writable' => $w
]);
'''


def validate_php_report(report: dict) -> list[str]:
    """Retorna problemas objetivos detectados nos limites PHP e uploads."""
    problems = [
        f"{key}: esperado {expected}, encontrado {report.get(key, 'ausente')}"
        for key, expected in EXPECTED_PHP.items()
        if str(report.get(key, "")) != expected
    ]
    if report.get("uploads_writable") is not True:
        problems.append(
            "wp-content/uploads não permite escrita pelo usuário do PHP (www-data)."
        )
    return problems


def run_check(project_dir: Path, runner=subprocess.run) -> int:
    """Valida Compose, MariaDB, PHP Apache e escrita real em uploads."""
    project_dir = project_dir.resolve()
    compose_file = project_dir / "docker-compose.yml"

    if not compose_file.is_file() or not (project_dir / ".env").is_file():
        print(
            "ERRO: diretório não parece ser um projeto WP Site Factory "
            "(faltam docker-compose.yml ou .env)."
        )
        return 2

    checks = [
        (
            "Configuração Docker Compose",
            ["docker", "compose", "config", "--quiet"],
        ),
        (
            "Disponibilidade do MariaDB",
            [
                "docker", "compose", "exec", "-T", "db",
                "healthcheck.sh", "--connect", "--innodb_initialized",
            ],
        ),
    ]

    for label, command in checks:
        result = runner(
            command, cwd=project_dir, text=True,
            capture_output=True, check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "sem detalhes").strip()
            print(f"FALHOU — {label}: {detail}")
            if label == "Configuração Docker Compose":
                print("Corrija a configuração antes de iniciar os containers.")
            else:
                print("Confirme se os containers estão iniciados e saudáveis.")
            return 1
        print(f"OK — {label}")

    endpoint = "/var/www/html/__wp_site_factory_check.php"
    created = False

    try:
        create = runner(
            [
                "docker", "compose", "exec", "-T", "--user", "0:0",
                "wordpress", "sh", "-c", f"cat > {endpoint}",
            ],
            cwd=project_dir,
            input=PHP_CHECK,
            text=True,
            capture_output=True,
            check=False,
        )
        if create.returncode != 0:
            detail = (create.stderr or create.stdout or "sem detalhes").strip()
            print(f"FALHOU — criação do diagnóstico PHP: {detail}")
            return 1

        created = True

        port_result = runner(
            ["docker", "compose", "port", "wordpress", "80"],
            cwd=project_dir,
            text=True,
            capture_output=True,
            check=False,
        )
        if port_result.returncode != 0 or not port_result.stdout.strip():
            print("FALHOU — não foi possível localizar a porta HTTP do WordPress.")
            return 1

        binding = port_result.stdout.strip().splitlines()[0]
        port = urlsplit(f"http://{binding}").port
        if not port:
            print("FALHOU — porta HTTP do WordPress inválida.")
            return 1

        url = f"http://127.0.0.1:{port}/__wp_site_factory_check.php"
        with urllib.request.urlopen(url, timeout=10) as response:
            report = json.loads(response.read().decode("utf-8"))

    except Exception as exc:
        print(f"FALHOU — verificação PHP Apache: {exc}")
        return 1

    finally:
        if created:
            runner(
                [
                    "docker", "compose", "exec", "-T", "--user", "0:0",
                    "wordpress", "rm", "-f", endpoint,
                ],
                cwd=project_dir,
                text=True,
                capture_output=True,
                check=False,
            )

    problems = validate_php_report(report)
    if problems:
        for problem in problems:
            print(f"FALHOU — {problem}")
        return 1

    print("OK — limites PHP Apache e escrita em wp-content/uploads")
    print("Ambiente validado para desenvolvimento.")
    return 0
