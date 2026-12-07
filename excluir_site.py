import argparse
from pathlib import Path

from factory.cli import default_clients_dir, delete_site
from factory.core import normalize_slug


def main() -> None:
    """Exclui uma instalação específica da pasta Clientes com confirmação explícita."""
    parser = argparse.ArgumentParser(description="Exclui uma instalação WordPress específica.")
    parser.add_argument("project", nargs="?", help="Identificador técnico do site a excluir.")
    parser.add_argument("--root", type=Path, help="Diretório onde estão os sites.")
    parser.add_argument("--yes", action="store_true", help="Confirma a exclusão sem perguntar novamente.")
    args = parser.parse_args()

    factory_root = Path(__file__).resolve().parent
    clients_root = (args.root or default_clients_dir(factory_root)).resolve()

    if not clients_root.is_dir():
        parser.error(f"Diretório de clientes não encontrado: {clients_root}")

    project_name = args.project
    if not project_name:
        sites = sorted(path.name for path in clients_root.iterdir() if path.is_dir())
        if not sites:
            print(f"Nenhum site encontrado em: {clients_root}")
            return
        print("\nSites disponíveis:")
        for index, site in enumerate(sites, start=1):
            print(f"  {index}. {site}")
        selection = input("\nDigite o número do site a excluir: ").strip()
        if not selection.isdecimal():
            parser.error("Seleção inválida: digite apenas o número exibido.")
        selected_index = int(selection)
        if not 1 <= selected_index <= len(sites):
            parser.error(f"Número inválido. Escolha entre 1 e {len(sites)}.")
        project_name = sites[selected_index - 1]

    if normalize_slug(project_name) != project_name:
        parser.error("Informe somente o identificador técnico do site, sem caminho ou espaços.")

    project_dir = clients_root / project_name
    if not project_dir.is_dir():
        parser.error(f"Site não encontrado: {project_name}")

    print("\nATENÇÃO: esta operação é destrutiva.")
    print(f"Site:       {project_name}")
    print(f"Diretório:  {project_dir}")
    print("Serão removidos os containers, banco de dados, arquivos do WordPress e dados persistentes deste site.")
    print("Os demais sites da pasta Clientes não serão alterados.\n")

    confirmed = args.yes
    if not confirmed:
        answer = input("Digite EXCLUIR para confirmar: ").strip()
        confirmed = answer == "EXCLUIR"

    if not confirmed:
        print("Operação cancelada.")
        return

    delete_site(clients_root, project_dir, confirm=True)
    print(f"Site excluído com sucesso: {project_name}")


if __name__ == "__main__":
    main()
