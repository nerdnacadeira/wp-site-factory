# WP Site Factory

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
