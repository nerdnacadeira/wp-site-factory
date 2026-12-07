import re
from pathlib import Path
from factory.core import normalize_slug, choose_port, render_env, render_passwords, render_compose


def test_normalize_slug():
    assert normalize_slug("Imobiliária Alpha & Filhos") == "imobiliaria-alpha-filhos"


def test_choose_port_skips_occupied_port(monkeypatch):
    monkeypatch.setattr("factory.core.port_is_free", lambda p: p != 8090)
    assert choose_port(8090, 8092) == 8091


def test_render_env(tmp_path: Path):
    path = render_env(tmp_path, project_id="site-alpha", site_title="Alpha", site_port=8092, wordpress_version="7.1-apache")
    text = path.read_text(encoding="utf-8")
    assert "SITE_PORT=8092" in text
    assert "WORDPRESS_VERSION=7.1-apache" in text
    assert "PROJECT_ID=site-alpha" in text


def test_passwords_are_separate(tmp_path: Path):
    path = render_passwords(tmp_path, db_password="db-secret", root_password="root-secret", admin_password="admin-secret")
    text = path.read_text(encoding="utf-8")
    assert "DB_PASSWORD=db-secret" in text
    assert "MYSQL_ROOT_PASSWORD=root-secret" in text
    assert "WORDPRESS_ADMIN_PASSWORD=admin-secret" in text


def test_compose_contains_database_healthcheck_and_persistence(tmp_path: Path):
    path = render_compose(tmp_path)
    text = path.read_text(encoding="utf-8")
    assert "healthcheck:" in text
    assert "condition: service_healthy" in text
    assert "./data:/var/lib/mysql" in text
    assert "./core:/var/www/html" in text


def test_wpcli_command_uses_multiline_shell_script(tmp_path: Path):
    path = render_compose(tmp_path)
    text = path.read_text(encoding="utf-8")
    assert "command:" in text
    assert "      - /bin/sh" in text
    assert "      - -c" in text
    assert "      - |-" in text
    assert "    entrypoint:" not in text
    assert "until wp core is-installed --allow-root 2>/dev/null; do" in text
    assert "  wp core install --allow-root" in text
    assert "  sleep 3" in text
    assert "done" in text
    assert "--locale=pt_BR" in text
    assert "wp language core install pt_BR --activate --allow-root" in text


def test_wpcli_command_is_valid_yaml_and_shell(tmp_path: Path):
    import subprocess
    import yaml

    path = render_compose(tmp_path)
    compose = yaml.safe_load(path.read_text(encoding="utf-8"))
    command = compose["services"]["wpcli"]["command"]
    assert command[:2] == ["/bin/sh", "-c"]
    script = command[2]
    result = subprocess.run(["/bin/sh", "-n"], input=script, text=True)
    assert result.returncode == 0


def test_compose_does_not_interpolate_passwords_from_env_file(tmp_path: Path):
    path = render_compose(tmp_path)
    text = path.read_text(encoding="utf-8")
    secret_interpolations = [
        "${DB_PASSWORD}",
        "${MYSQL_ROOT_PASSWORD}",
        "${DB_ROOT_PASSWORD}",
        "${MARIADB_PASSWORD}",
        "${MARIADB_ROOT_PASSWORD}",
        "${WORDPRESS_DB_PASSWORD}",
        "${WORDPRESS_ADMIN_PASSWORD}",
        "${WORDPRESS_ADMIN_USER}",
        "${WORDPRESS_ADMIN_EMAIL}",
    ]
    assert not any(re.search(r"(?<!\$)" + re.escape(value), text) for value in secret_interpolations)
    assert '$${WORDPRESS_ADMIN_PASSWORD}' in text
    assert 'env_file:' in text


def test_default_clients_dir_is_sibling_of_factory():
    from factory.cli import default_clients_dir

    factory_root = Path("/projetos/wp-site-factory")
    assert default_clients_dir(factory_root) == Path("/projetos/Clientes")


def test_create_site_uses_explicit_destination(tmp_path: Path):
    from factory.cli import create_site

    clients_dir = tmp_path / "Clientes"
    project_dir = create_site(
        clients_dir,
        client="Estúdio Refação",
        project="estudio-refacao",
        title="Estúdio Refação",
        port=8090,
        wordpress_version="7.1-apache",
        child_theme_family="negocios",
        admin_user="admin",
        admin_email="admin@example.com",
        admin_password="secret",
    )
    assert project_dir == clients_dir / "estudio-refacao"
    assert (project_dir / "docker-compose.yml").exists()


def test_wpcli_runs_as_root_for_language_and_filesystem_setup(tmp_path: Path):
    import yaml

    path = render_compose(tmp_path)
    compose = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert compose["services"]["wpcli"]["user"] == "0:0"



def test_wpcli_configures_default_content_discussion_and_date_settings(tmp_path: Path):
    import yaml

    path = render_compose(tmp_path)
    compose = yaml.safe_load(path.read_text(encoding="utf-8"))
    script = compose["services"]["wpcli"]["command"][2]

    expected_commands = [
        "wp option update date_format 'j \\d\\e F \\d\\e Y' --allow-root",
        "wp option update time_format 'H\\:i' --allow-root",
        'wp option update posts_per_rss 5 --allow-root',
        'wp option update posts_per_page 5 --allow-root',
        'wp option update rss_use_excerpt 1 --allow-root',
        'wp option update comment_registration 1 --allow-root',
        'wp option update comment_moderation 1 --allow-root',
        'wp option update comment_max_links 0 --allow-root',
    ]
    for command in expected_commands:
        assert command in script


def test_delete_site_rejects_project_outside_clients_root(tmp_path: Path):
    from factory.cli import delete_site

    outside = tmp_path / "fora"
    outside.mkdir()
    try:
        delete_site(tmp_path / "Clientes", outside, confirm=True, runner=lambda *args, **kwargs: None)
    except ValueError as exc:
        assert "diretório de clientes" in str(exc).lower()
    else:
        raise AssertionError("Um projeto fora da pasta Clientes deveria ser rejeitado")


def test_delete_site_stops_compose_and_removes_only_selected_project(tmp_path: Path, monkeypatch):
    from factory.cli import delete_site

    clients = tmp_path / "Clientes"
    target = clients / "teste-ptbr"
    other = clients / "outro-site"
    target.mkdir(parents=True)
    other.mkdir(parents=True)
    (target / "data").mkdir()
    (target / "core").mkdir()
    (target / "docker-compose.yml").write_text("services: {}", encoding="utf-8")
    (other / "data").mkdir()

    calls = []

    def fake_runner(command, **kwargs):
        calls.append(command)
        return None

    delete_site(clients, target, confirm=True, runner=fake_runner)

    assert calls == [["docker", "compose", "down", "--volumes", "--remove-orphans"]]
    assert not target.exists()
    assert other.exists()


def test_delete_site_requires_explicit_confirmation(tmp_path: Path):
    from factory.cli import delete_site

    clients = tmp_path / "Clientes"
    target = clients / "teste-ptbr"
    target.mkdir(parents=True)
    (target / "docker-compose.yml").write_text("services: {}", encoding="utf-8")

    try:
        delete_site(clients, target, confirm=False, runner=lambda *args, **kwargs: None)
    except PermissionError as exc:
        assert "confirmação" in str(exc).lower()
    else:
        raise AssertionError("A exclusão deveria exigir confirmação")
    assert target.exists()
