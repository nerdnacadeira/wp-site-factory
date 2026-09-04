# WP Site Factory V1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Criar a primeira versão funcional da fábrica local de sites WordPress.

**Architecture:** Python gera um projeto isolado por cliente. Docker Compose mantém WordPress e MariaDB separados por projeto, com persistência em diretórios locais. A automação valida configuração, disponibilidade de porta e prontidão real do banco antes de concluir a instalação.

**Tech Stack:** Python, Docker Compose, WordPress, MariaDB.

**Spec:** `docs/ARCHITECTURE.md`

## Global Constraints

- Cada projeto possui WordPress e MariaDB próprios.
- `core/` e `data/` permanecem persistentes por projeto.
- A versão do WordPress é configurável e não sofre atualização silenciosa.
- Portas devem ser detectadas e validadas.
- O MariaDB deve ser realmente verificável antes da instalação do WordPress.
- Uploads são exclusivos por projeto.
- TODO permanece curto e direto.

---

## Tarefas

- [ ] Criar estrutura mínima da fábrica e configuração padrão.
- [ ] Criar testes para slug, porta e geração de configuração.
- [ ] Implementar geração mínima do projeto.
- [ ] Validar `docker compose config` gerado.
- [ ] Implementar inicialização e espera do MariaDB.
- [ ] Implementar instalação do WordPress.
- [ ] Implementar verificação funcional final.
- [ ] Executar teste completo de criação de um site.
