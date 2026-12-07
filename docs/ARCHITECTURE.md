# Arquitetura — WP Site Factory V1

## Princípio

A fábrica cria ambientes WordPress independentes e reproduzíveis. O núcleo deve ser simples; melhorias entram incrementalmente sem comprometer sites existentes.

## Isolamento

Cada projeto possui seu próprio:

- WordPress;
- MariaDB;
- diretório `core/`;
- diretório `data/`;
- configuração Compose;
- credenciais;
- uploads.

Não haverá MariaDB compartilhado entre clientes.

## WordPress

A imagem utiliza uma versão explicitamente configurada por projeto. A fábrica não altera automaticamente a versão de projetos existentes.

## Banco de dados

O banco é tratado como requisito crítico. A automação deve:

1. validar a configuração antes de subir;
2. iniciar MariaDB;
3. aguardar disponibilidade real;
4. confirmar conexão com as credenciais do projeto;
5. somente então prosseguir com a instalação do WordPress;
6. considerar a criação concluída apenas após uma verificação funcional.

## Portas

A fábrica mantém uma faixa configurada e procura portas livres. A porta será verificada antes da criação e novamente antes da inicialização.

## Código compartilhável

Plugins e temas-base poderão ser mantidos em `shared/`. Child themes serão organizados por famílias de nicho. O compartilhamento físico entre projetos não deve permitir que uma alteração destinada a um cliente quebre silenciosamente os demais.

## Fora da V1

Gestão de clientes, contratos, documentos, backups avançados, SEO completo, atualização automatizada e integração Odoo ficam registrados no TODO.


## PHP e permissões no desenvolvimento local

- A configuração PHP fica versionada no projeto em `php/conf.d/99-wp-site-factory.ini` e é montada como somente leitura no container WordPress.
- Um serviço one-shot prepara `wp-content` com propriedade de `www-data` e permissões de diretório/arquivo adequadas antes do WordPress iniciar.
- O WP-CLI usa UID/GID 33 para evitar criar novos arquivos do site como `root`.
- `verificar_ambiente.py` valida Compose, banco, limites PHP e escrita de uploads com UID/GID 33.
- Sites já existentes exigem migração explícita com `atualizar_ambiente.py`; a migração não toca nos dados persistentes nem nas credenciais.
