# Arquitetura — WP Site Factory

## Princípio

A fábrica cria ambientes WordPress independentes e reproduzíveis. O núcleo deve permanecer simples; melhorias entram incrementalmente sem comprometer sites existentes.

## Isolamento por projeto

Cada projeto possui seus próprios:

- WordPress;
- MariaDB;
- diretório `core/`;
- diretório `data/`;
- configuração Docker Compose;
- credenciais;
- uploads.

Não há MariaDB compartilhado entre clientes.

## WordPress

A imagem utiliza uma versão explicitamente configurada por projeto. A fábrica não altera automaticamente a versão de projetos existentes.

## Banco de dados

O banco é tratado como requisito crítico. O fluxo deve:

1. validar a configuração antes de subir;
2. iniciar MariaDB;
3. aguardar disponibilidade real;
4. confirmar conexão com as credenciais do projeto;
5. somente então prosseguir com a instalação do WordPress;
6. considerar a criação concluída apenas após uma verificação funcional.

## Portas

A fábrica mantém uma faixa configurada e procura portas livres. A porta é verificada antes da criação e novamente antes da inicialização.

## PHP no desenvolvimento local

A configuração é gerada por projeto em:

`php/conf.d/99-wp-site-factory.ini`

O arquivo é versionado junto à configuração do projeto e montado como somente leitura no container WordPress.

Diretivas aplicadas:

| Diretiva | Valor |
|---|---:|
| `file_uploads` | `On` |
| `upload_max_filesize` | `128M` |
| `post_max_size` | `160M` |
| `memory_limit` | `512M` |
| `max_execution_time` | `300` |
| `max_input_time` | `300` |
| `max_file_uploads` | `50` |

Os limites são parâmetros de desenvolvimento local. Ambientes de produção devem ser dimensionados de acordo com sua carga e política operacional.

## Preparação de permissões

O Compose inclui um serviço one-shot de preparação de `wp-content`, executado antes do serviço WordPress:

- prepara os diretórios necessários;
- aplica propriedade `www-data:www-data`;
- configura diretórios com modo `775`;
- configura arquivos com modo `664`.

O WordPress depende da conclusão bem-sucedida dessa preparação. O WP-CLI também executa com UID/GID `33`, evitando que operações administrativas criem arquivos pertencentes a `root` no host.

## Diagnóstico operacional

`verificar_ambiente.py` valida quatro aspectos:

1. configuração Docker Compose;
2. disponibilidade do MariaDB;
3. limites PHP efetivamente carregados pelo Apache;
4. escrita em `wp-content/uploads`.

A leitura dos limites PHP é feita pelo caminho HTTP do Apache. A configuração PHP CLI não é usada como substituta, pois os valores entre SAPI CLI e Apache podem divergir.

O teste de escrita verifica a capacidade efetiva do ambiente de gravar em uploads como o usuário de serviço.

## Migração de sites existentes

`atualizar_ambiente.py` aplica a configuração de desenvolvimento a um site já existente, sem substituir os dados persistentes ou as credenciais.

Comportamento documentado:

- preserva `core/`, `data/` e `passwords.env`;
- salva o Compose anterior como `docker-compose.yml.before-dev-config`;
- valida o Compose atualizado;
- restaura o Compose anterior se a validação falhar.

A migração deve ser precedida por backup do projeto. Depois da validação, os containers precisam ser recriados para carregar a configuração PHP nova e o ambiente deve ser verificado com `verificar_ambiente.py`.

## Código compartilhável

Plugins e temas-base poderão ser mantidos em `shared/`. Child themes serão organizados por famílias de nicho. O compartilhamento físico entre projetos não deve permitir que uma alteração destinada a um cliente quebre silenciosamente os demais.

## Fora do escopo implementado

Gestão de clientes, contratos, documentos, backups avançados, SEO completo, atualização automatizada e integração Odoo permanecem como evoluções futuras. Não devem ser descritos como funcionalidades já disponíveis.
