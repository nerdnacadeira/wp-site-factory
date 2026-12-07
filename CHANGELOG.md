# Histórico de alterações

## v1.8 — Ambiente PHP e permissões

- Adicionada configuração PHP versionada para uploads de até 128 MB e requisições de até 160 MB.
- Adicionado serviço de preparação de permissões de `wp-content` antes de iniciar o WordPress.
- WP-CLI passa a usar UID/GID 33 para evitar criar arquivos do site como `root`.
- Adicionado `verificar_ambiente.py` para verificar Compose, MariaDB, limites PHP e escrita em uploads.
- Adicionado `atualizar_ambiente.py` para migrar sites existentes com backup do Compose e rollback se a validação falhar.
- Mantidos os diretórios persistentes `core/` e `data/` e as credenciais em `passwords.env`.
