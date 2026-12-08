# WP Site Factory

**Versão documentada: v1.8.0**

Fábrica local para criação de projetos WordPress isolados, persistentes e reproduzíveis com Docker.

## Objetivo

Executar o fluxo de criação da fábrica e terminar com um WordPress acessível no navegador, com MariaDB independente, persistência e porta administrada automaticamente.

## Decisões e garantias do projeto

- Cada projeto possui WordPress e MariaDB próprios.
- `core/` e `data/` são persistentes por projeto.
- A versão do WordPress é configurável por projeto e não é atualizada silenciosamente.
- Portas são detectadas e administradas pela fábrica.
- O banco só é considerado pronto após verificação real de disponibilidade.
- Uploads são exclusivos de cada cliente.
- Child themes serão organizados futuramente por famílias de nicho e versionados.
- A camada de gestão de clientes/projetos fica para evolução posterior, com possível integração ao Odoo.

## Fluxo de criação de um site

O fluxo previsto pela V1 é:

1. Informar cliente e identificador técnico do projeto.
2. Informar título do site.
3. Escolher ou aceitar a porta sugerida.
4. Escolher ou aceitar a versão do WordPress.
5. Escolher a família do child theme.
6. Informar usuário, senha e e-mail do administrador.
7. Gerar estrutura e configurações.
8. Validar configurações.
9. Subir Docker Compose.
10. Aguardar e validar MariaDB.
11. Instalar/configurar WordPress.
12. Verificar acesso e informar a URL final.

O ponto de entrada do fluxo é `criar_site.py`. Consulte a própria execução do script para as opções disponíveis; não presuma parâmetros que não estejam implementados.

## Ambiente local de desenvolvimento — PHP e permissões

Cada site novo recebe automaticamente `php/conf.d/99-wp-site-factory.ini`, com:

| Diretiva | Valor |
|---|---:|
| `file_uploads` | `On` |
| `upload_max_filesize` | `128M` |
| `post_max_size` | `160M` |
| `memory_limit` | `512M` |
| `max_execution_time` | `300` |
| `max_input_time` | `300` |
| `max_file_uploads` | `50` |

Esses valores são destinados ao desenvolvimento local. Produção deve ter limites dimensionados separadamente.

### Permissões de `wp-content`

Um serviço one-shot prepara `wp-content` antes da inicialização do WordPress:

- cria os diretórios necessários;
- aplica propriedade `www-data:www-data`;
- configura diretórios com permissão `775` e arquivos com `664`;
- o serviço WordPress aguarda a conclusão bem-sucedida dessa preparação.

O WP-CLI executa com UID/GID `33`, correspondente ao usuário `www-data`, para evitar a criação de arquivos do site como `root`.

## Diagnóstico de um site

Com os containers do site iniciados, execute o script de diagnóstico da fábrica, informando a pasta do site:

```bash
python /caminho/da/wp-site-factory/verificar_ambiente.py /caminho/para/Clientes/identificador-do-site
```

O diagnóstico verifica:

- validade da configuração Docker Compose;
- disponibilidade do MariaDB;
- limites PHP efetivamente carregados pelo Apache;
- escrita real em `wp-content/uploads`.

**Importante:** os limites são verificados pelo Apache via HTTP, pois os valores de PHP CLI podem ser diferentes dos valores efetivos do servidor web. O diagnóstico testa o ambiente que atende o WordPress, não apenas a configuração da linha de comando.

Resultado esperado quando tudo está correto:

```text
OK — Configuração Docker Compose
OK — Disponibilidade do MariaDB
OK — limites PHP Apache e escrita em wp-content/uploads
Ambiente validado para desenvolvimento.
```

## Atualizar um site existente para a configuração v1.8

Sites criados pela fábrica já recebem a configuração nova. Sites existentes precisam de migração explícita.

1. Faça uma cópia de segurança normal do projeto.
2. Execute o atualizador, informando a pasta do site:

```bash
python /caminho/da/wp-site-factory/atualizar_ambiente.py /caminho/para/Clientes/identificador-do-site
```

O atualizador:

- salva o Compose anterior em `docker-compose.yml.before-dev-config`;
- preserva `core/`, `data/` e `passwords.env`;
- valida a configuração gerada com `docker compose config`;
- reverte o Compose anterior se essa validação falhar.

3. Se a atualização for validada, recrie os containers para carregar a configuração PHP:

```bash
docker compose up -d --force-recreate
```

4. Execute `verificar_ambiente.py` para confirmar o resultado.

A cópia de segurança prévia continua necessária. O rollback automático descrito acima cobre a falha da validação do Compose; não substitui backup dos dados persistentes.

## Desenvolvimento e validação

O fluxo de trabalho adotado para mudanças na fábrica é incremental:

1. fazer uma alteração pequena;
2. revisar o diff;
3. validar sintaxe, estrutura e testes aplicáveis;
4. testar no ambiente real quando a alteração envolver Docker/WordPress;
5. registrar a evolução em commit antes de avançar.

Com o ambiente virtual do projeto preparado e as dependências de desenvolvimento instaladas, execute os testes:

```bash
.venv/bin/python -m pytest -q
```

Na validação da v1.8.0, a suíte retornou `22 passed`. O diagnóstico também foi executado contra um site Docker real e aprovou Compose, MariaDB, limites PHP do Apache e escrita em uploads.

## Persistência e segurança operacional

- `core/` e `data/` são diretórios persistentes por site.
- `passwords.env` contém credenciais e não deve ser publicado no Git.
- Não substitua nem remova diretórios persistentes durante atualizações.
- Não atualize a versão do WordPress de projetos existentes silenciosamente.
- Os valores PHP desta versão são para desenvolvimento local, não uma recomendação universal de produção.

## Escopo futuro

Gestão de clientes, contratos, documentos, backups avançados, SEO completo, atualização automatizada e integração com Odoo permanecem fora do escopo implementado da V1 e devem ser tratados como evoluções futuras.
