# Скриншоты для инструкции по демо-кейсам

В эту папку нужно положить скриншоты из браузера после выполнения шагов из [demo_cases_instruction_ru.md](./demo_cases_instruction_ru.md). Имена файлов должны совпадать с теми, что указаны в инструкции.

## Чеклист: что снять и как назвать файл

### Кейс 1 — Vector-only miss (Vector Only, Query 1)

| Файл | Действия перед снимком | Что должно быть на экране |
|------|------------------------|---------------------------|
| `01-vector-miss-retrieval.png` | Run → вкладка Retrieval | Режим Vector Only, Query 1. В блоке «Selected Context» и «Retrieved Candidates» нет INC-001. |
| `01-vector-miss-embedding-map.png` | Вкладка Corpus → Embedding Map | UMAP-карта: INC-001 виден (маркер-ромб), без золотого кольца «Selected context». |
| `01-vector-miss-evidence.png` | Вкладка Evidence | CLAIM-Q1-02 в статусе **Unsupported**. |

### Кейс 2 — Graph-only insufficiency (Graph Only, Query 1)

| Файл | Действия перед снимком | Что должно быть на экране |
|------|------------------------|---------------------------|
| `02-graph-only-retrieval.png` | Run → вкладка Retrieval | Много узлов в Retrieved/Selected (6+), среди них INC-001, POL-001, SYS-002 и др. |
| `02-graph-only-graph-map.png` | Вкладка Corpus → Graph Map | Подсвечены все возвращённые узлы. |

### Кейс 3 — Hybrid recovery (Hybrid, Query 1)

| Файл | Действия перед снимком | Что должно быть на экране |
|------|------------------------|---------------------------|
| `03-hybrid-retrieval.png` | Run → вкладка Retrieval | INC-001 в Selected Context с меткой graph_recovery, всего ~5 документов. |
| `03-hybrid-graph-map.png` | Вкладка Corpus → Graph Map | Подсвечены ребро ADR-001 → INC-001 и оба узла. |

### Кейс 4 — Semantic interpretation (Hybrid + Semantic Model, Query 2 или 3)

| Файл | Действия перед снимком | Что должно быть на экране |
|------|------------------------|---------------------------|
| `04-semantic-interpretation.png` | Run Q2 или Q3 → вкладка Semantic Interpretation | Raw Query, Canonical Concepts, Resolved Aliases, Semantic Warnings. |
| `04-semantic-retrieval.png` | Вкладка Retrieval (для Q3) | ADR-011 в контексте; при наличии — ADR-005 в Excluded. |

### Кейс 5 — Evidence-backed answer (любой запрос, напр. Query 1 Hybrid)

| Файл | Действия перед снимком | Что должно быть на экране |
|------|------------------------|---------------------------|
| `05-evidence-panel.png` | Run → вкладка Evidence | Список claims с бейджами Strong/Partial/Unsupported; под каждым — chunk/relation или «Evidence not retrieved». |

### Кейс 6 — Provenance (Query 2, Hybrid)

| Файл | Действия перед снимком | Что должно быть на экране |
|------|------------------------|---------------------------|
| `06-provenance-trust-note.png` | Run → вкладка Provenance / Lineage | Карточка ADR-003 с оранжевой рамкой и trust note (расформированный Finance Committee). |

### Кейс 7 — Lineage (Query 2, Hybrid)

| Файл | Действия перед снимком | Что должно быть на экране |
|------|------------------------|---------------------------|
| `07-lineage-chain.png` | Вкладка Provenance / Lineage → блок Lineage | Цепочка этапов (evidence_selection → retrieval → … → raw_ingestion) с ID и notes. |

### Кейс 8 — Full backstage trace (напр. Query 3, Hybrid + Semantic Model)

| Файл | Действия перед снимком | Что должно быть на экране |
|------|------------------------|---------------------------|
| `08-full-trace.png` | Run → вкладка Answer / Trace, прокрутить до Execution Trace | Список шагов: vector_search, semantic_interpretation, graph_expansion, reranking, evidence_selection с inputs/outputs/duration. |

---

Формат: PNG или JPG. После добавления файлов они автоматически отобразятся в инструкции.
