import argparse
import getpass
import secrets
import shutil
import subprocess
from pathlib import Path

from .core import choose_port, normalize_slug, render_compose, render_env, render_passwords, render_php_ini


def default_clients_dir(factory_root: Path) -> Path:
    """Retorna a pasta Clientes ao lado do diretório da fábrica."""
    return factory_root.resolve().parent / "Clientes"


def create_site(
    root: Path,
    *,
    client: str,
    project: str,
    title: str,
    port: int | None,
    wordpress_version: str,
    child_theme_family: str,
    admin_user: str,
    admin_email: str,
    admin_password: str,
) -> Path:
    project_id = normalize_slug(project)
    project_dir = root / project_id
    if project_dir.exists():
        raise FileExistsError(f"O projeto já existe: {project_dir}")
    site_port = port or choose_port()
    project_dir.mkdir(parents=True)
    (project_dir / "core" / "wp-content" / "uploads").mkdir(parents=True)
    (project_dir / "data").mkdir()
    render_env(
        project_dir,
        project_id=project_id,
        site_title=title,
        site_port=site_port,
        wordpress_version=wordpress_version,
    )
    db_password = secrets.token_urlsafe(24)
    root_password = secrets.token_urlsafe(24)
    render_passwords(
        project_dir,
        db_password=db_password,
        root_password=root_password,
        admin_password=admin_password,
    )
    passwords = project_dir / "passwords.env"
    passwords.write_text(
        passwords.read_text(encoding="utf-8") + f"WORDPRESS_ADMIN_USER={admin_user}\nWORDPRESS_ADMIN_EMAIL={admin_email}\n",
        encoding="utf-8",
    )
    render_php_ini(project_dir)
    render_compose(project_dir)
    (project_dir / ".gitignore").write_text("passwords.env\n", encoding="utf-8")
    (project_dir / "CLIENT.txt").write_text(
        f"Cliente: {client}\nProjeto: {project_id}\nChild theme: {child_theme_family}\n",
        encoding="utf-8",
    )
    return project_dir


def delete_site(
    clients_root: Path,
    project_dir: Path,
    *,
    confirm: bool,
    runner=subprocess.run,
) -> None:
    """Remove uma instalação WordPress específica após derrubar seus containers.

    O diretório do projeto precisa ser um filho direto da pasta Clientes.
    Os arquivos só são removidos depois que o Docker Compose encerra
    corretamente os containers daquela instalação.
    """
    clients_root = clients_root.resolve()
    project_dir = project_dir.resolve()

    if project_dir.parent != clients_root:
        raise ValueError("O projeto deve estar diretamente dentro do diretório de clientes.")
    if not project_dir.is_dir():
        raise FileNotFoundError(f"Projeto não encontrado: {project_dir}")
    if not (project_dir / "docker-compose.yml").is_file():
        raise ValueError("O diretório indicado não parece ser uma instalação da WP Site Factory.")
    if not confirm:
        raise PermissionError("A exclusão exige confirmação explícita.")

    runner(
        ["docker", "compose", "down", "--volumes", "--remove-orphans"],
        cwd=project_dir,
        check=True,
    )
    try:
        shutil.rmtree(project_dir)
    except PermissionError:
        # WordPress/WP-CLI pode criar arquivos pertencentes ao root do container.
        # O fallback privilegiado atua exclusivamente no diretório validado acima.
        runner(["sudo", "rm", "-rf", "--", str(project_dir)], check=True)
        if project_dir.exists():
            raise OSError(f"Não foi possível remover o diretório: {project_dir}")



def prompt_args() -> argparse.Namespace:
    print("\nWP Site Factory — novo site\n")
    client = input("Nome do cliente: ").strip()
    project = input("Identificador técnico do projeto: ").strip()
    title = input("Título do site: ").strip()
    port_raw = input("Porta [Enter para automática]: ").strip()
    version = input("Versão WordPress [7.1-apache]: ").strip() or "7.1-apache"
    family = input("Família do child theme: ").strip()
    admin_user = input("Usuário administrador: ").strip()
    admin_email = input("E-mail administrador: ").strip()
    admin_password = getpass.getpass("Senha administrador: ")
    return argparse.Namespace(
        client=client,
        project=project,
        title=title,
        port=int(port_raw) if port_raw else None,
        wordpress_version=version,
        child_theme_family=family,
        admin_user=admin_user,
        admin_email=admin_email,
        admin_password=admin_password,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Cria um projeto WordPress isolado.")
    parser.add_argument("--root", type=Path, help="Diretório onde os sites serão criados.")
    parser.add_argument("--non-interactive", action="store_true")
    parser.add_argument("--client")
    parser.add_argument("--project")
    parser.add_argument("--title")
    parser.add_argument("--port", type=int)
    parser.add_argument("--wordpress-version", default="7.1-apache")
    parser.add_argument("--child-theme-family", default="")
    parser.add_argument("--admin-user")
    parser.add_argument("--admin-email")
    parser.add_argument("--admin-password")
    args = parser.parse_args()

    if not args.non_interactive:
        prompted = prompt_args()
        for key, value in vars(prompted).items():
            setattr(args, key, value)

    required = [args.client, args.project, args.title, args.child_theme_family, args.admin_user, args.admin_email, args.admin_password]
    if any(not value for value in required):
        parser.error("Todos os dados do site são obrigatórios.")

    factory_root = Path(__file__).resolve().parent.parent
    destination = args.root or default_clients_dir(factory_root)

    path = create_site(
        destination,
        client=args.client,
        project=args.project,
        title=args.title,
        port=args.port,
        wordpress_version=args.wordpress_version,
        child_theme_family=args.child_theme_family,
        admin_user=args.admin_user,
        admin_email=args.admin_email,
        admin_password=args.admin_password,
    )
    print(f"Projeto criado: {path}")
    print(f"Diretório de clientes: {destination}")
    print("Próxima etapa da V1: subir e validar Docker/WordPress.")


if __name__ == "__main__":
    main()
