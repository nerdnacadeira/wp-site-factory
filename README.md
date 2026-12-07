# WP Site Factory

**Versão desta entrega: v1.8 — ambiente PHP e permissões.**

Fábrica local para criação de projetos WordPress isolados, persistentes e reproduzíveis com Docker.

## Objetivo da V1

Executar o `criar_site.py` e terminar com um novo WordPress acessível no navegador, com MariaDB independente, persistência e porta administrada automaticamente.

## Decisões

- Cada projeto possui WordPress e MariaDB próprios.
- `core/` e `data/` são persistentes por projeto.
- A versão do WordPress é configurável por projeto e nunca é atualizada silenciosamente.
- Portas são detectadas e administradas pela fábrica.
- Banco só é considerado pronto após verificação real de disponibilidade.
- Child themes serão organizados futuramente por famílias de nicho e versionados.
- Uploads são exclusivos de cada cliente.
- A camada de gestão de clientes/projetos ficará para uma evolução posterior, com possível integração ao Odoo.

## V1 — fluxo esperado

1. Informar cliente e identificador técnico do projeto.
2. Informar título do site.
3. Escolher/aceitar porta sugerida.
4. Escolher/aceitar versão do WordPress.
5. Escolher família do child theme.
6. Informar usuário, senha e e-mail do administrador.
7. Gerar estrutura e configurações.
8. Validar configurações.
9. Subir Docker Compose.
10. Aguardar e validar MariaDB.
11. Instalar/configurar WordPress.
12. Verificar acesso e informar a URL final.


## Ambiente de desenvolvimento — PHP e permissões

Cada site novo recebe automaticamente `php/conf.d/99-wp-site-factory.ini` com limites de desenvolvimento: upload de 128 MB, requisição de 160 MB, memória de 512 MB, execução/entrada de 300 segundos e até 50 arquivos por envio.

O serviço de preparação de permissões cria os diretórios necessários e ajusta `wp-content` para o usuário `www-data`. O WP-CLI também roda com UID/GID 33, evitando criar novos arquivos pertencentes ao `root` no host.

### Verificar um site

Com os containers iniciados, execute dentro da pasta do site:

```bash
python /caminho/da/wp-site-factory/verificar_ambiente.py
```

O diagnóstico valida o Compose, a disponibilidade do MariaDB, os limites PHP efetivamente carregados e a escrita real em `wp-content/uploads` como `www-data`.

### Atualizar um site já existente

A correção da fábrica vale automaticamente para novos sites. Para aplicar ao site existente, faça primeiro uma cópia de segurança normal do projeto e execute:

```bash
python /caminho/da/wp-site-factory/atualizar_ambiente.py /caminho/para/Clientes/identificador-do-site
```

O atualizador preserva `core/`, `data/` e `passwords.env`, salva o Compose anterior em `docker-compose.yml.before-dev-config` e reverte o Compose se a validação falhar. Após a validação, aplique a nova configuração:

```bash
docker compose up -d --force-recreate
```

A imagem PHP/WordPress precisa ser recriada para carregar os limites novos. Os valores são para desenvolvimento local; a produção deve ter limites dimensionados separadamente.
