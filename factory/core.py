import re
import socket
import unicodedata
from pathlib import Path

DEFAULT_PORT_START = 8090
DEFAULT_PORT_END = 8999
DEFAULT_WORDPRESS_VERSION = "7.1-apache"
DEFAULT_MARIADB_VERSION = "11.8"


def normalize_slug(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    if not value:
        raise ValueError("O identificador técnico não pode ficar vazio.")
    return value


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
        return True


def choose_port(start: int = DEFAULT_PORT_START, end: int = DEFAULT_PORT_END) -> int:
    for port in range(start, end + 1):
        if port_is_free(port):
            return port
    raise RuntimeError(f"Nenhuma porta livre entre {start} e {end}.")


def render_env(project_dir: Path, *, project_id: str, site_title: str, site_port: int, wordpress_version: str = DEFAULT_WORDPRESS_VERSION, mariadb_version: str = DEFAULT_MARIADB_VERSION) -> Path:
    path = project_dir / ".env"
    path.write_text(
        "\n".join([
            f"PROJECT_ID={project_id}",
            f"SITE_TITLE={site_title}",
            f"SITE_PORT={site_port}",
            f"WORDPRESS_VERSION={wordpress_version}",
            f"MARIADB_VERSION={mariadb_version}",
            f"DB_NAME={project_id}_db",
            f"DB_USER={project_id}_user",
            "",
        ]),
        encoding="utf-8",
    )
    return path


def render_passwords(project_dir: Path, *, db_password: str, root_password: str, admin_password: str) -> Path:
    path = project_dir / "passwords.env"
    path.write_text(
        "\n".join([
            f"DB_PASSWORD={db_password}",
            f"MYSQL_ROOT_PASSWORD={root_password}",
            f"DB_ROOT_PASSWORD={root_password}",
            f"MARIADB_PASSWORD={db_password}",
            f"MARIADB_ROOT_PASSWORD={root_password}",
            f"WORDPRESS_DB_PASSWORD={db_password}",
            f"WORDPRESS_ADMIN_PASSWORD={admin_password}",
            "",
        ]),
        encoding="utf-8",
    )
    return path


def render_php_ini(project_dir: Path) -> Path:
    """Gera limites PHP adequados ao desenvolvimento local de WordPress."""
    path = project_dir / "php" / "conf.d" / "99-wp-site-factory.ini"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "; WP Site Factory — limites para desenvolvimento local\n"
        "file_uploads = On\n"
        "upload_max_filesize = 128M\n"
        "post_max_size = 160M\n"
        "memory_limit = 512M\n"
        "max_execution_time = 300\n"
        "max_input_time = 300\n"
        "max_file_uploads = 50\n",
        encoding="utf-8",
    )
    return path


def render_compose(project_dir: Path) -> Path:
    path = project_dir / "docker-compose.yml"
    path.write_text(
        """services:
  db:
    image: mariadb:${MARIADB_VERSION}
    restart: unless-stopped
    env_file:
      - ./passwords.env
    environment:
      MARIADB_DATABASE: ${DB_NAME}
      MARIADB_USER: ${DB_USER}
    volumes:
      - ./data:/var/lib/mysql
    healthcheck:
      test: ["CMD-SHELL", "healthcheck.sh --connect --innodb_initialized"]
      interval: 5s
      timeout: 5s
      retries: 20

  permissions:
    image: wordpress:${WORDPRESS_VERSION}
    entrypoint: ["/bin/sh", "-ec"]
    command:
      - |
        mkdir -p /var/www/html/wp-content/uploads /var/www/html/wp-content/languages
        chown -R www-data:www-data /var/www/html/wp-content
        find /var/www/html/wp-content -type d -exec chmod 775 {} +
        find /var/www/html/wp-content -type f -exec chmod 664 {} +
    volumes:
      - ./core:/var/www/html
    restart: "no"

  wordpress:
    image: wordpress:${WORDPRESS_VERSION}
    restart: unless-stopped
    depends_on:
      db:
        condition: service_healthy
      permissions:
        condition: service_completed_successfully
    env_file:
      - ./passwords.env
    environment:
      WORDPRESS_DB_HOST: db:3306
      WORDPRESS_DB_NAME: ${DB_NAME}
      WORDPRESS_DB_USER: ${DB_USER}
      SITE_TITLE: ${SITE_TITLE}
    ports:
      - "${SITE_PORT}:80"
    volumes:
      - ./core:/var/www/html
      - ./php/conf.d/99-wp-site-factory.ini:/usr/local/etc/php/conf.d/99-wp-site-factory.ini:ro

  wpcli:
    image: wordpress:cli-2.12.0-php8.5
    user: "33:33"
    profiles: ["setup"]
    depends_on:
      db:
        condition: service_healthy
      permissions:
        condition: service_completed_successfully
      wordpress:
        condition: service_started
    env_file:
      - ./passwords.env
    environment:
      WORDPRESS_DB_HOST: db:3306
      WORDPRESS_DB_NAME: ${DB_NAME}
      WORDPRESS_DB_USER: ${DB_USER}
      SITE_TITLE: ${SITE_TITLE}
    volumes:
      - ./core:/var/www/html
    working_dir: /var/www/html
    command:
      - /bin/sh
      - -c
      - |-
        until wp core is-installed --allow-root 2>/dev/null; do
          wp core install --allow-root \\
            --url=http://localhost:${SITE_PORT} \\
            --title="$${SITE_TITLE}" \\
            --locale=pt_BR \\
            --admin_user="$${WORDPRESS_ADMIN_USER}" \\
            --admin_password="$${WORDPRESS_ADMIN_PASSWORD}" \\
            --admin_email="$${WORDPRESS_ADMIN_EMAIL}" && break
          sleep 3
        done
        wp language core install pt_BR --activate --allow-root
        wp rewrite structure "/%postname%/" --allow-root
        wp option update WPLANG pt_BR --allow-root
        wp option update timezone_string "America/Sao_Paulo" --allow-root
        wp option update date_format 'j \\d\\e F \\d\\e Y' --allow-root
        wp option update time_format 'H\\:i' --allow-root
        wp option update posts_per_rss 5 --allow-root
        wp option update posts_per_page 5 --allow-root
        wp option update rss_use_excerpt 1 --allow-root
        wp option update comment_registration 1 --allow-root
        wp option update comment_moderation 1 --allow-root
        wp option update comment_max_links 0 --allow-root
""",
        encoding="utf-8",
    )
    return path
