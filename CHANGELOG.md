# Histórico de alterações

## v1.8.0 — Ambiente PHP e permissões

### Implementado

- Adicionada configuração PHP versionada por site em `php/conf.d/99-wp-site-factory.ini`.
- Definidos limites locais: upload de `128M`, POST de `160M`, memória de `512M`, execução e entrada de `300` segundos e até `50` arquivos por envio.
- Adicionado serviço one-shot para preparar `wp-content` antes da inicialização do WordPress.
- Permissões preparadas para `www-data`: diretórios `775` e arquivos `664`.
- WP-CLI passa a executar com UID/GID `33`, evitando criar arquivos do site como `root`.
- Adicionado `verificar_ambiente.py` para validar Compose, MariaDB, limites PHP efetivos no Apache e escrita em uploads.
- Adicionado `atualizar_ambiente.py` para aplicar a configuração a sites existentes, com cópia do Compose anterior e rollback quando a validação do Compose falha.
- Mantidos os diretórios persistentes `core/` e `data/` e as credenciais em `passwords.env`.

### Correção do diagnóstico

- A verificação dos limites PHP passou a consultar o Apache via HTTP. A consulta por PHP CLI apresentava valores diferentes dos efetivamente carregados pelo servidor web e não servia para validar a configuração usada pelo WordPress.

### Validação registrada

- Suíte automatizada: `22 passed`.
- Diagnóstico executado em site Docker real: configuração Compose, MariaDB, limites PHP do Apache e escrita em `wp-content/uploads` aprovados.
- `git diff --check` aprovado antes do commit.
- Alterações integradas à `main` e publicadas com a tag `v1.8.0`.

### Operação

- Sites novos recebem a configuração automaticamente.
- Sites existentes precisam executar `atualizar_ambiente.py`, recriar os containers e passar por `verificar_ambiente.py`.
- Os limites registrados são para desenvolvimento local; produção requer dimensionamento próprio.
