# rfc-harness 2.0.0 (`rfc-harness`)

O rfc-harness é baseado no [bc-harness](https://github.com/beerandcodeteam/beer-and-code-harness) da [Beer and Code](https://beerandcode.com.br/). Repositório público: [github.com/lrdeoliveira/rfc-harness-v1](https://github.com/lrdeoliveira/rfc-harness-v1). Versão publicada: [2.0.0](https://github.com/lrdeoliveira/rfc-harness-v1/releases/tag/v2.0.0) ([todas as versões](https://github.com/lrdeoliveira/rfc-harness-v1/releases)). Cópia canônica local em `/Volumes/M5SSD/Projetos/rfc-harness-v1`, com ADHD nos routers, `detect-project.sh` e o **Kanban do Ralph**.

Na raiz do projeto:

```
ralph cursor          # Cursor Agent + board
ralph claude          # Claude Code + board
ralph minimax         # OpenCode + MiniMax + board
ralph codex           # Codex CLI + board
ralph agy             # Antigravity CLI + board
ralph board           # só o Kanban (http://127.0.0.1:3847)
```

## Quadro Kanban

A visualização do run é o quadro web. O comando `ralph` abre sozinho `http://127.0.0.1:3847` (só nesta máquina; a porta muda com `RALPH_BOARD_PORT`). `ralph board` reabre o quadro de um run que já está no disco.

![Quadro Kanban do Ralph, com as fases em Backlog, Em execução e Concluído](assets/ralph-board.png)

O topo mostra a marca, a fração de fases concluídas e a barra do run. O farol diz o estado com cor em movimento: **amarelo** em execução, **vermelho** parado (processo fora do ar, limite de uso ou fase que falhou), **verde** concluído. A linha de baixo traz a hora em que o run começou, o tempo no ar e se saiu agente novo.

As três colunas são **Backlog**, **Em execução** e **Concluído**. A do meio vira **Parado** quando a fase corrente não está mais rodando. O cartão traz a hora de início, o tempo da fase, o ciclo e cada sessão de agente disparada (implementação, correção, verificador ou retomada depois do limite). Também mostra trecho do enunciado, arquivos citados, os quatro gates (G0–G3) e as tasks. A página lê `/state.json` a cada segundo: `run.tsv` é o estado do orquestrador, `agents.tsv` é o disparo de cada sessão e `live.tsv` é a task que a sessão está fazendo agora. Run antigo, sem `agents.tsv`, reconstrói os disparos pela hora de criação dos logs `phase-NN.cycle-K.log` e `phase-NN.verify-K.log`. Se o processo do ralph morreu e o `run.tsv` ficou para trás, o quadro lê as caixas `[x]` do spec e a hora do commit da fase (`feat(phase-N): …` do ralph, ou um commit terminado em `fase N)`) para pintar de verde o que já foi concluído.

O painel do terminal (`ralph-watch.sh`, `--dashboard`) continua disponível para quem está no shell. O quadro é a interface de olhar o run.

Plugin de [Claude Code](https://claude.com/claude-code) com comandos, agentes e scripts para levar um projeto da ideia à implementação de forma estruturada: especificação formal, planejamento em fases e execução autônoma com validação mecânica — sem abrir mão do controle humano nos pontos de decisão.

O harness é **agnóstico de stack**: quem define linguagem, framework, comandos e convenções são os documentos do próprio projeto (`AGENTS.md`, `CLAUDE.md`, cadeia `.spec/`), nunca o harness.

## Visão geral do fluxo

```
 IDEIA                                             CÓDIGO
   │                                                 ▲
   ▼                                                 │
 /init:project-description  ──┐                      │
 /init:user-stories           │  cadeia init         │
 /init:database-schema        │  (.spec/init/)       │
 /init:project-phases       ──┘                      │
   │                                                 │
   │            /plan "<descrição da feature>"       │
   │            (.spec/features/<slug>/)             │
   ▼                                                 │
 project-phases.md  ou  PHASES.md ────────► scripts/ralph.sh
                                            (execução autônoma
                                             com 4 gates)

 /ai-context ─► AGENTS.md + docs/agents/*  (documenta o código JÁ implementado;
                                            alimenta /plan e o ralph)
```

Três pipelines independentes que se encaixam:

1. **`/init`** — do zero ao plano de construção do projeto (descrição → user stories → schema → fases).
2. **`/plan`** — de uma descrição de feature a SPEC formal + plano faseado, pronto para execução.
3. **`ralph.sh`** — executa qualquer documento de fases de forma autônoma, uma sessão nova de agente por fase, com gates mecânicos e um commit por fase concluída.

Transversal a tudo: **`/ai-context`** mantém a árvore de contexto (`AGENTS.md`, `CLAUDE.md`, `docs/agents/*.md`) sincronizada com o código real.

## Instalação

O repositório é um plugin de Claude Code (`.claude-plugin/plugin.json`) e também o seu próprio marketplace (`.claude-plugin/marketplace.json`). Pelo GitHub:

```
/plugin marketplace add lrdeoliveira/rfc-harness-v1
/plugin install rfc-harness@rfc-harness
```

Para fixar a versão publicada em vez de acompanhar a `main`, acrescente a tag: `/plugin marketplace add lrdeoliveira/rfc-harness-v1#v2.0.0`.

Ou por um clone local:

```
/plugin marketplace add /Volumes/M5SSD/Projetos/rfc-harness-v1
/plugin install rfc-harness@rfc-harness
```

Os comandos ficam disponíveis com namespace: `/rfc-harness:init`, `/rfc-harness:plan`, `/rfc-harness:ai-context` (nesta documentação, abreviados sem o namespace).

Para atualizar as cópias Cursor / OpenCode / Codex / SGM:

```
./scripts/sync-hosts.sh
```

O `ralph.sh` é um script bash independente — copie ou referencie `scripts/ralph.sh` e rode direto no repositório do projeto-alvo.

O comando `ralph` é o lançador `bin/ralph`: ponha-o no `PATH` (um link simbólico basta). Ele procura o harness em `/Volumes/M5SSD/Projetos/rfc-harness-v1`; com o clone em outro caminho, aponte `RALPH_HARNESS` para ele.

**Pré-requisitos do ralph.sh:**

- Engine Codex: `npm install -g @openai/codex` + `OPENAI_API_KEY`
- Engine Claude: `npm install -g @anthropic-ai/claude-code` + `ANTHROPIC_API_KEY`
- Engine Cursor: Cursor Agent CLI (`agent` ou `cursor-agent`) + `agent login`
- Engine MiniMax: OpenCode CLI (`opencode`) + `opencode providers` (modelo default `minimax/MiniMax-M2.7`)
- Engine Antigravity: Antigravity CLI (`agy`) no `PATH`
- Python 3 para o quadro Kanban (só biblioteca padrão)
- Bash 4+ (no macOS `/bin/bash` é 3.2 — `brew install bash`; o ralph reexecuta sozinho)
- Raiz de um repositório git com árvore de trabalho **limpa**

## Comandos

### `/init` — roteador da cadeia init

Mostra o estado dos artefatos de `.spec/init/` (presente / ausente / desatualizado), a stack **OBSERVED** (só manifests — `.env` nunca é lido) e **invoca o próximo comando da cadeia** (um passo por execução — re-rode `/init` para avançar). Não escreve nada por conta própria; toda autoria vive no comando `init:*` invocado.

O mesmo snapshot cabe num segundo terminal, sem abrir o `/init`:

```bash
./scripts/init-status.sh              # painel colorido
./scripts/init-status.sh --plain      # markdown (o que o /init consome)
```

A cadeia, em ordem:

| # | Artefato | Comando | Insumos |
|---|---|---|---|
| 1 | `.spec/init/project-description.md` | `/init:project-description` | — (cabeça da cadeia) |
| 2 | `.spec/init/user-stories.md` | `/init:user-stories` | project-description |
| 3 | `.spec/init/database-schema.md` | `/init:database-schema` | description + stories |
| 4 | `.spec/init/project-phases.md` | `/init:project-phases` | description + stories + schema |
| — | `.spec/init/design/` | manual (opcional) | — |

Cada artefato gerado carrega na linha 3 um **stamp** dos insumos (`arquivo@sha256:<12 chars>`). Se um insumo mudar depois, o `/init` detecta e reporta o downstream como *stale* — re-rodar o comando correspondente é upsert-safe: ele entrevista só sobre os deltas e atualiza o stamp.

- **`/init:project-description`** — entrevista o desenvolvedor, descobre a stack (OBSERVED / INFERRED / UNKNOWN) e produz a descrição estruturada do projeto.
- **`/init:user-stories`** — deriva user stories estruturadas e testáveis da descrição.
- **`/init:database-schema`** — deriva um schema de banco sugerido em DBML.
- **`/init:project-phases`** — planeja a construção em fases numeradas, agent-ready, com tasks, acceptance criteria e feature tests. **É o input padrão do `ralph.sh`.** Lê `.spec/init/design/` quando existir (refs de telas/componentes).

### `/plan` — pipeline de planejamento de feature

```
/plan "<descrição da feature ou caminho para arquivo de descrição>"
```

Produz, sob `.spec/features/<slug>/`:

| Artefato | Conteúdo |
|---|---|
| `SPEC.md` | Especificação formal em GEARS, com seções RIGID/FLEXIBLE, diagramas AS IS / TO BE e acceptance criteria binários |
| `PLAN.md` | Decomposição de tasks consciente da arquitetura, com fases de dependência, riscos e critérios de validação |
| `PHASES.md` | Visão do PLAN no formato executável pelo `ralph.sh` |
| `openapi.yaml` / `service.proto` / `asyncapi.yaml` | Contratos formais, quando a SPEC declara superfície de API (condicional) |

Características:

- **Sem issue tracker** — a descrição confirmada + ACs são a fonte de verdade. Nada de Jira.
- **Tier de complexidade** (`light` / `standard` / `complete`) classificado por sinais objetivos (nº de requisitos, multi-repo, contratos, mensageria); ajusta a profundidade da SPEC, a obrigatoriedade do clarifier e a emissão de contratos.
- **Checkpoints humanos** em cada etapa: confirmação do input normalizado, aprovação da SPEC, resolução de ambiguidades, confirmação da decomposição.
- **Clarifier em duas fases** — o agente analisa a SPEC e devolve perguntas priorizadas; o roteador as apresenta ao desenvolvedor e re-invoca o agente com as respostas, que atualiza a SPEC in-place.
- **Gate de arquitetura** — exige `AGENTS.md` / `docs/agents/` (ou avisa e marca `architecture_reference_status: missing`). Sem contexto de arquitetura o pipeline nunca planeja em silêncio.
- **Nunca escreve código de aplicação.** O fechamento aponta o handoff de execução:

```bash
./ralph.sh .spec/features/<slug>/PHASES.md
```

### `/ai-context` — árvore de contexto canônica

```
/ai-context [path] [+id] [-id] [--adopt]
```

Gera ou atualiza 10 artefatos a partir do **código implementado** (nunca lê `.spec/`):

| Artefato | Conteúdo |
|---|---|
| `AGENTS.md` | 6 seções: comandos, convenções, regras comportamentais, setup, referências, índice de docs |
| `CLAUDE.md` | Redirect ≤ 400 bytes para AGENTS.md |
| `docs/agents/project_overview.md` | Propósito, consumidores, fluxo macro |
| `docs/agents/architecture.md` | Estilo, layout, responsabilidades por camada |
| `docs/agents/tech_stack.md` | Linguagem, framework, runtime, tooling de teste |
| `docs/agents/coding_guidelines.md` | ≥ 3 padrões observados + enforcement |
| `docs/agents/domain_rules.md` | Regras de negócio como implementadas |
| `docs/agents/api_contracts.md` | Endpoints, payloads, formatos de mensagem |
| `docs/agents/data_model.md` | Entidades, storage, migrations |
| `docs/agents/dependencies.md` | Serviços externos, libs internas, infra compartilhada |

Regras centrais:

- **Idempotente** — upsert seguro; re-rodar atualiza só o que sofreu drift.
- **Documenta a realidade (AS IS)** — código, manifests, CI e configs são as únicas fontes; nunca inventa, nunca prescreve.
- **Contrato de ownership** — todo arquivo gerado carrega banner na linha 3. Arquivo sem banner (escrito à mão) nunca é sobrescrito; `--adopt` incorpora as regras concretas dele à árvore gerada e assume a posse.
- **Preserva blocos de terceiros** — regiões `<tag>...</tag>` (ex.: Laravel Boost) são re-anexadas verbatim na regeneração.
- Filtros `+id` / `-id` geram só um subconjunto (ex.: `/ai-context +AGENTS +architecture`).

## `scripts/ralph.sh` — orquestrador de execução

Lê um documento de fases, quebra pelo heading `## Phase N: <título>` e alimenta cada fase a uma sessão **nova** do engine escolhido (Codex CLI, Claude Code, Cursor Agent, OpenCode + MiniMax ou Antigravity CLI), sem interação humana, do início ao fim.

```bash
./scripts/ralph.sh [opções] [caminho-do-arquivo]
```

Sem argumento, resolve o input nesta ordem: `.spec/init/project-phases.md` → `.spec/project-phases.md` (layout pré-init, com aviso). Um `PHASES.md` de feature também é input válido.

> **Autonomia e permissões**: o ralph é um orquestrador desacompanhado por desenho. As sessões de implementação pulam prompts de permissão — Claude com `--dangerously-skip-permissions`, Cursor com `--force` (`--yolo`) e sandbox desligado. O agente pode editar arquivos e rodar comandos no repositório sem perguntar. Rode só em repositórios em que você confia, de preferência numa branch descartável ou ambiente isolado (container/VM). Cada fase vira um commit separado, então `git revert`/`git reset` sempre volta. A sessão verificadora (gate 3) é somente leitura: no Claude, restrita a `Read,Glob,Grep`; no Cursor, `--mode ask` com sandbox ligado (sem `--force`).

### Invariantes

1. Cada fase **e** cada ciclo de correção roda em sessão nova, com prompt auto-contido. Nunca reutiliza sessão.
2. Zero perguntas — execução totalmente autônoma.
3. Fase só é "completa" quando passa pelos **4 gates mecânicos**, nunca pelo exit code do engine.
4. Limite de uso da API → espera o reset e re-executa a **mesma** fase, sem consumir ciclo de correção.
5. **Um commit por fase concluída** (`feat(phase-N): <título>`).

### Os 4 gates

| Gate | Pergunta | Como decide |
|---|---|---|
| 0 | O engine terminou de verdade? | claude: `is_error` no JSON de resultado; cursor: `is_error` quando o stream emite `type:result`, senão exit code; agy: `status` `ERROR` ou `is_error` no evento `result` (sem resultado, reprova); codex e minimax: exit code |
| 1 | A sessão escreveu código? | Assinatura da árvore antes/depois. **Sinal, não veredito** — fase já implementada faz o engine (corretamente) não escrever nada; o sinal alimenta a causa do ciclo de correção |
| 2 | A suite de testes passa? | Rodada **pelo ralph**, fora da sessão do agente — o agente não pode "mentir verde" |
| 3 | Cada task está de fato no código? | Sessão verificadora independente, read-only, que emite `TASK <n>: DONE/INCOMPLETE` por task. Roda em toda fase por default (`RALPH_VERIFY=always`); usa modelo barato no engine claude (`sonnet`) e no agy (`gemini-3.8-flash-high`) |

Qualquer gate vermelho → **ciclo de correção**: sessão nova recebe a fase inteira + a causa real da falha (nunca "os testes falharam" genérico). Default: 3 ciclos por fase.

Gates verdes com árvore limpa → fase já estava implementada em HEAD: marcada como feita, sem commit.

### Detecção do comando de teste (gate 2)

Primeira regra que resolver: `--test-cmd` → `RALPH_TEST_CMD` → detecção por manifest (Laravel Sail → `composer test` → `php artisan test` → `npm test` → `pytest` → `go test ./...` → `cargo test`) → nada resolvido = gate 2 pulado com aviso alto (gate 3 segura sozinho).

Projeto Laravel Sail: a suite roda **dentro do container** (`vendor/bin/sail test`); containers parados abortam no preflight — todo gate 2 falharia e queimaria ciclos à toa.

### Opções e variáveis

| Opção | Efeito |
|---|---|
| `--engine codex\|claude\|cursor\|minimax\|opencode\|agy` | Engine de implementação (default: `codex`). `minimax` = OpenCode + MiniMax; `agy` = Antigravity CLI |
| `--from N` | Começa na fase N (limpa o progresso das fases ≥ N) |
| `--keep-going` | Continua após fase falhar (cria commit `wip(phase-N)`; default: para) |
| `--max-cycles N` | Ciclos de correção por fase (default: 3) |
| `--test-cmd "<cmd>"` | Comando de teste do projeto (gate 2) |
| `--no-verify` | Desliga o gate 3 |
| `--dashboard` | Painel ao vivo no terminal (TUI) |
| `--board` | Abre o quadro Kanban em `http://127.0.0.1:3847` |

| Variável | Efeito |
|---|---|
| `RALPH_TEST_CMD` | Comando de teste (gate 2) |
| `RALPH_VERIFY` | Gate 3: `always` (default) \| `auto` (economiza: só quando o gate 2 não basta) \| `off` |
| `RALPH_VERIFY_MODEL` | Modelo do verificador (default: `sonnet` no claude, `gemini-3.8-flash-high` no agy) |
| `RALPH_OPENCODE_MODEL` | Modelo do OpenCode (default no engine minimax: `minimax/MiniMax-M2.7`) |
| `RALPH_MAX_CYCLES` | Ciclos de correção por fase (default: 3) |
| `RALPH_MAX_LIMIT_WAITS` | Esperas consecutivas por limite de uso, por fase (default: 20) |
| `RALPH_LIMIT_WAIT_DEFAULT` | Fallback de espera em segundos (default: 1800) |
| `RALPH_LIMIT_BUFFER` | Segundos extras após o reset (default: 60) |
| `RALPH_LIMIT_POLL` | Intervalo em segundos entre checagens do relógio durante a espera; a espera segue o relógio de parede, então termina logo após o Mac acordar (default: 30) |
| `RALPH_STALL_SECS` | Segundos sem output e sem ferramenta aberta até o ralph encerrar a sessão travada e deixar os gates julgarem o código (default: 180) |
| `RALPH_TOOL_STALL_SECS` | O mesmo limite quando há ferramenta aberta (default: 1200) |
| `RALPH_ENGINE_POLL_SECS` | Intervalo em segundos entre checagens do engine (default: 5) |
| `RALPH_BOARD_PORT` | Porta do quadro Kanban (default: 3847) |
| `RALPH_HARNESS` | Caminho do harness usado pelo lançador `bin/ralph` |
| `RALPH_BASH` | Interpretador Bash 4+ (no macOS, o ralph reexecuta o Bash do Homebrew quando `/bin/bash` é 3.2) |

Durante cada sessão, o ralph exporta `RALPH_ENGINE`, `RALPH_PHASE_TITLE`, `RALPH_PHASE_NUM`, `RALPH_PHASE_TOTAL`, `RALPH_PHASE_ATTEMPT` e `RALPH_PHASE_MAX_ATTEMPTS` — úteis para hooks de notificação (ex.: n8n).

### Estado e progresso

Trabalho interno em `.phases/` (registrado em `.git/info/exclude`, sem tocar o `.gitignore` do projeto): fases quebradas, prompts, logs, manifest e `.progress`. O progresso sobrevive entre execuções, mas só vale para o **mesmo input** (stamp sha256) — documento de fases alterado zera o progresso.

Quando o `detect-project.sh` está ao lado do `ralph.sh`, o preflight publica a stack OBSERVED, o ambiente e a branch em `.phases/state/run.tsv` (o painel mostra). O mesmo diretório guarda `live.tsv` (a task em andamento) e `agents.tsv` (uma linha por sessão de agente disparada: implementação, correção, verificador ou retomada). Cada ciclo também grava um contrato mecânico de evidência em `.phases/logs/phase-NN.cycle-K.evidence.md` (`RESULT`, `GATES`, `TESTS` com COMMAND / EXIT / STATUS). Esse arquivo é a fonte de verdade do run — o agente ainda é pedido a gravar um `.agent-evidence.md` irmão, mas o orquestrador nunca confia nele no lugar dos gates.

Exit code: `0` = todas as fases verdes; `1` = alguma falhou ou abortou.

## `scripts/ralph-watch.sh` — painel no terminal

O quadro Kanban é a visualização do run. Este script é a mesma leitura, desenhada no terminal. O ralph publica o estado em `.phases/state/` **sempre**, com ou sem `--dashboard`. O `ralph-watch.sh` lê esse estado e desenha o painel:

```bash
./scripts/ralph.sh --engine claude --dashboard   # painel no próprio terminal
./scripts/ralph.sh --engine cursor --dashboard   # mesmo painel, Cursor Agent CLI
./scripts/ralph-watch.sh /caminho/do/repo        # painel de outro terminal
```

```
┌─────────────────── PROGRESSO ───────────────────┐ ┌──────────────── TRABALHO ATUAL ─────────────────┐
│ Fases  1/2      [███████████░░░░░░░░░░░░]  50%  │ │ Fase:      2 · Interface observável             │
│ Tasks  1/2      [███████████░░░░░░░░░░░░]  50%  │ │ Ciclo:     1/3    Gate: G2                      │
└─────────────────────────────────────────────────┘ └─────────────────────────────────────────────────┘
┌──────┬────────────────────────────────────────────┬────────────────┬───────────┬─────────────────────┐
│ F1   │ Preparação                                 │ ✓ Concluída    │ 1         │ G0 ✓ G1 ✓ G2 ✓ G3 ✓ │
│ F2   │ Interface observável                       │ ▶ Em execução  │ 1         │ G0 ✓ G1 ✓ G2 ⋯ G3 · │
│ T1   │   ↳ renderizar títulos longos              │ ✓ Concluída    │ –         │ –                   │
│ T2   │   ↳ cobrir falhas de rede com retry        │ ▶ Em execução  │ –         │ –                   │
└──────┴────────────────────────────────────────────┴────────────────┴───────────┴─────────────────────┘
```

### De onde vem o progresso por task

Uma fase é **uma** sessão de agente, então o ralph não teria como saber onde a sessão está — a menos que a sessão conte. Nos engines **claude**, **cursor** e **agy** ela conta:

A sessão roda com `--output-format stream-json`, que emite eventos linha a linha **enquanto** trabalha. O ralph lê esse stream e reescreve o progresso em `.phases/state/live.tsv`, de quatro fontes, nesta ordem de precedência:

1. **Marcadores de texto** (fonte primária). O prompt manda o agente escrever, como linha isolada, `RALPH-TASK <n> START` antes de começar o item *n* e `RALPH-TASK <n> DONE` quando ele estiver pronto. É texto puro: **não depende de ferramenta nenhuma** — e isso é o que importa, porque em sessão headless (`claude -p`) as ferramentas de lista de tarefas simplesmente não existem, mesmo que o agente tente carregá-las com `ToolSearch`.
2. **Lista de tarefas do agente**, quando a sessão tiver uma (`TaskCreate`/`TaskUpdate` ou `TodoWrite`): as transições `in_progress`/`completed` viram progresso.
3. **Reserva observacional** — sem marcador e sem lista, o ralph deduz pelo que o agente edita. Um plano do `/plan` declara `Arquivos:` em cada item, e é esse casamento (caminho editado ↔ arquivo declarado pela task) que dá a granularidade; sem a declaração, cai no enunciado da task. Ao entrar numa task, as anteriores contam como concluídas — o agente trabalha em ordem, e nem toda task tem arquivo próprio.
4. **Sinal de vida**: assim que a sessão abre, a task 1 aparece em execução — nunca uma fase inteira parada em "Pendente".

No fim da fase, o **gate 3 tem a palavra final**: o veredito `TASK <n>: DONE/INCOMPLETE` do verificador sobrepõe marcador, lista e dedução. Uma task marcada como pronta que não está no código aparece como `! Incompleta`.

Ou seja: durante a fase o painel mostra a intenção do agente; ao fim da fase mostra a verdade verificada.

Nos engines **codex** e **minimax** não há stream equivalente — a granularidade fica por fase, e as tasks aparecem como pendentes até o veredito do gate 3.

### Planos grandes: topo fixo e tabela rolante

Com dezenas de tasks a tabela não cabe na tela. O painel então mantém **o topo fixo** (identificação, barras, trabalho atual) e faz a tabela de fases e tasks rolar dentro de uma janela do tamanho do terminal — com barra de rolagem na borda direita e um rodapé dizendo quanto ficou fora:

```
  ▲ 23 acima · ▼ 9 abaixo · seguindo a fase atual · ↑↓ PgUp/PgDn rolam · f segue a fase
```

A linha em execução — fase e task — fica **realçada de ponta a ponta**, para ser achada de relance na tabela cheia.

Por padrão a janela **segue a fase corrente**: mostra o bloco da fase inteiro quando ele cabe e centra a task em execução quando não cabe. As teclas abaixo assumem o controle a qualquer momento e valem também com `--dashboard`, com o painel embutido no ralph:

| Tecla | Efeito |
|---|---|
| `↑` `↓` ou `k` `j` | Rola uma linha |
| `PgUp` `PgDn`, `b` ou espaço | Rola uma página |
| `Home`/`g` e `End`/`G` | Primeira e última linha |
| `f` | Volta a seguir a fase corrente |
| `q` | Sai do painel (só no modo avulso; não interrompe o ralph) |

| Opção do watch | Efeito |
|---|---|
| `--once` | Desenha um frame e sai (útil em script/CI); dump completo, sem recorte |
| `--interval N` | Segundos entre frames (default: 1) |
| `--no-color` | Desliga ANSI |
| `--color` | Força ANSI mesmo sem terminal (teste, arquivo) |
| `RALPH_WATCH_COLS` | Fixa a largura, para terminal que não reporta |
| `RALPH_WATCH_LINES` | Fixa a altura; com `--once` também liga a janela rolante |

Com `--dashboard`, as linhas de log do ralph vão para `.phases/logs/ralph.log` (o painel é dono da tela) e o relatório final é impresso no terminal ao sair. Sem o `ralph-watch.sh` ao lado do `ralph.sh`, o `--dashboard` avisa e segue no modo de log — o `ralph.sh` continua sendo copiável sozinho para outro repositório.

### Contrato de formato do input

Validado no preflight:

- ≥ 1 heading `## Phase N: <título>`
- Nenhum heading `## Phase ...` fora desse formato (heading torto some silenciosamente do run — o preflight aborta antes de gastar tokens)
- Sub-fases em `### Phase N.M:` (não viram sessão própria)
- Qualquer outro `## ` encerra a captura da fase anterior

## Agentes

Os comandos são **roteadores finos** — todo conhecimento de template vive nos agentes:

| Agente | Pipeline | Papel |
|---|---|---|
| `specifier` | `/plan` §5 | Descrição confirmada + ACs → SPEC.md formal (GEARS, RIGID/FLEXIBLE) |
| `clarifier` | `/plan` §6 | QA adversarial de requisitos: analisa ambiguidades, resolve com as respostas do dev |
| `planner` | `/plan` §7 | SPEC → PLAN.md + PHASES.md + contratos; read-only sobre o código |
| `ai-context-inspector` | `/ai-context` §3 | Varredura read-only do repo → digest estruturado |
| `ai-context-core` | `/ai-context` §4 | Digest → `AGENTS.md` + `CLAUDE.md` |
| `ai-context-docs` | `/ai-context` §4 | Digest → 8 arquivos `docs/agents/*.md` |

Os dois writers de `/ai-context` rodam em paralelo (arquivos disjuntos, digest read-only).

## Estrutura do repositório

```
.claude-plugin/
  plugin.json                  manifest do plugin
  marketplace.json             marketplace (instalação pelo GitHub ou por caminho local)
AGENTS.md                      contexto do próprio harness, gerado pelo /ai-context
docs/agents/                   8 documentos AS IS gerados pelo /ai-context
bin/ralph                      lançador: ralph cursor|claude|minimax|codex|agy|board
hooks/hooks.json               hook PreToolUse (Bash) → scripts/sail-guard.sh
commands/
  init.md                      /init (roteador diagnóstico)
  init/                        /init:project-description, user-stories,
                               database-schema, project-phases
  plan.md                      /plan (roteador do pipeline de planejamento)
  ai-context.md                /ai-context (roteador da árvore de contexto)
agents/                        specifier, clarifier, planner,
                               ai-context-{inspector,core,docs}
scripts/
  ralph.sh                     orquestrador de execução por fases
  ralph-board.py               quadro Kanban (127.0.0.1:3847)
  ralph-board.html             interface do quadro
  ralph-board.sh               atalho que sobe o quadro
  ralph-watch.sh               painel do run no terminal (lê .phases/state/)
  detect-project.sh            stack/ambiente OBSERVED (nunca lê .env)
  init-status.sh               painel da cadeia init (presença, freshness, stack)
  sail-guard.sh                em projeto Laravel Sail, bloqueia php/artisan/composer
                               e banco rodados no host
  sync-hosts.sh                copia comandos e agentes para Cursor, OpenCode,
                               Codex e SGM
  test-ralph.sh                suite red/green do ralph com engine mock
  check-init-drift.sh          guarda contra drift textual das regras
                               duplicadas nos comandos init
  check-shell.sh               bash -n + shellcheck em scripts/*.sh
VERSION                        versão do harness
```

## Desenvolvimento

```bash
scripts/test-ralph.sh        # suite do ralph.sh — binários fake `claude`/`codex`/`agent`/`agy`
                             # no PATH, zero rede, zero token; exit 0 = verde
scripts/test-ralph.sh <caso> # roda um caso específico
scripts/check-shell.sh       # bash -n em todos os scripts + shellcheck se disponível
scripts/check-init-drift.sh  # âncoras verbatim das regras compartilhadas dos init:*
```

Sobre o `check-init-drift.sh`: os quatro `commands/init/*.md` **inlinam de propósito** as mesmas regras de entrevista, idioma, re-run, staleness e resposta ao desenvolvedor — comandos de plugin precisam ser auto-contidos em runtime (executam dentro do projeto do desenvolvedor, onde a raiz do plugin não é alcançável via `@`-includes). Os três roteadores compartilham o mesmo contrato de resposta. O custo dessa duplicação é drift silencioso; o script torna o drift barulhento.

## Princípios de design

- **Roteadores finos, agentes donos do conteúdo** — comandos orquestram, verificam artefatos em disco e reportam; nunca autoram SPEC/PLAN/docs.
- **Confie, mas verifique** — todo artefato entregue por agente é validado mecanicamente (existência, headings, contagens) pelo roteador.
- **Realidade ≠ intenção** — `/ai-context` documenta só o implementado; `.spec/` é invisível para ele. A cadeia `.spec/` documenta a intenção.
- **Sem escrita em git pelos comandos** — o desenvolvedor revisa com `git diff` e commita manualmente. O único que commita é o `ralph.sh`, por design (um commit por fase validada).
- **Sem segredos** — `.env` nunca é lido; nomes de variáveis vêm de `.env.example`.
- **Staleness explícita, nunca bloqueante** — stamps sha256 detectam insumos desatualizados; a decisão é sempre do desenvolvedor.
- **Respostas ao desenvolvedor são acionáveis** — `/init`, `/plan`, `/ai-context` e as entrevistas `/init:*` começam com o próximo comando, restabelecem o passo do pipeline (`init 2/4 — user-stories`) e terminam com uma ação de menos de dois minutos. Isso **não** vale para sessões de implementação do `ralph.sh` nem para artefatos gerados (SPEC / PLAN / PHASES continuam completos).
