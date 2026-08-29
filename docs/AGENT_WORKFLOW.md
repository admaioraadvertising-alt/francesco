# Agent Workflow

## Single agent, six tool groups

`AMA Researcher Agent` is one `openai-agents` `Agent` instance with six
function tools (one per research capability) plus a hosted `WebSearchTool`
they can each call internally. The orchestrator drives it through the
brief's 8 steps deterministically — the LLM does the research *within* each
step, but step sequencing itself is plain Python so it's testable and so
progress stages are always accurate (not guessed from LLM text).

```
orchestrator.run(project, brief, uploaded_docs)
  │
  ├─ STEP 1  build_brief()            stage="Understanding Business"
  │           normalize form fields + uploaded doc excerpts
  │
  ├─ STEP 2  fold in document context  (same stage)
  │
  ├─ STEP 3  plan()                   stage="Understanding Business"
  │           decide which tool groups run (all by default; brief can
  │           narrow scope, e.g. chat command "Research only Sydney")
  │
  ├─ STEP 4/5 gather evidence:
  │     company_research_tool()        stage="Researching Company"
  │     competitor_research_tool()     stage="Finding Competitors"
  │     audience_research_tool()       stage="Analysing Audience"
  │     market_research_tool()         stage="Researching Market"
  │     offer_research_tool()          stage="Identifying Opportunities"
  │     marketing_research_tool()      stage="Identifying Opportunities"
  │   each tool: calls WebSearchTool / SearchProvider, returns
  │   {facts:[Finding], sources:[Source]} — never prose the model
  │   free-hands; tool output is itself schema-validated
  │
  ├─ STEP 6  cross_check()            (same stage)
  │           findings backed by >=2 independent sources -> confidence up
  │
  ├─ STEP 7  classify()               (same stage)
  │           every Finding already carries kind: fact|inference|
  │           recommendation from the tool/agent; orchestrator asserts
  │           no fact-typed finding lacks at least one source
  │
  └─ STEP 8  compose_report()         stage="Building Report"
              final Agent call with output_type=ResearchReport,
              given all tool outputs as structured input, plus
              scoring.calculate(...) for the AMA Research Score
```

Each stage transition writes a `research_events` row (`event_type=
stage_change`) and updates `research_runs.current_stage`, which is what the
frontend polls to render the 7 progress stages from the brief:

Understanding Business → Researching Company → Finding Competitors →
Analysing Audience → Researching Market → Identifying Opportunities →
Building Report

## Tool contract

Every tool in `app/agents/tools/*` has the same shape:

```python
async def run(brief: ResearchBrief, context: ResearchContext) -> ToolResult
```

`ToolResult = { findings: list[Finding], sources: list[SourceRef], notes: str }`.
Tools call `search_provider.search(query)` which returns real
`{title, url, snippet, published_date}` results — if the provider returns
nothing or is unconfigured, the tool emits a Finding with
`statement="Insufficient evidence available."`, `kind="inference"` (or is
simply omitted from that section) rather than letting the model invent a
company/competitor. This is enforced in code (`search_provider.py`), not
just by prompting.

## Fact vs inference vs recommendation

`Finding.kind` is a closed enum: `fact | inference | recommendation`.
- `fact` — directly attributable to >=1 retained source; must have
  `sources` non-empty.
- `inference` — the agent's interpretation of facts (e.g. "families value
  consistency of care"); carries `confidence` and a `reason`.
- `recommendation` — an actionable suggestion (offer angle, channel,
  priority); never auto-applied, always surfaced for human approval.

This mirrors STEP 7 in the brief and is validated by a Pydantic
`model_validator` on `Finding` (see `DATA_MODELS.md`), plus a unit test
(`test_schemas.py`) that a `fact` without sources is rejected.

## Confidence

`Confidence = high | medium | low`, required on every `Finding` of kind
`inference` or `recommendation`, and on section-level summaries. The
calculator in `scoring.py` also documents *why* — `reason: str` is a
required field alongside `confidence`, matching the brief's worked example.

## Chat-with-research

`chat_service.py` does **not** re-run the orchestrator. It builds a prompt
from: the saved `ResearchReport` JSON (trimmed/summarized if large) + the
project's chat history + the user's new message, and calls the OpenAI API
with a narrower set of *read* tools (`reopen_section`, `web_search` for
"find more competitors"-style follow-ups). Structural commands like "Find
more competitors" or "Research only Sydney" are handled by re-invoking a
single tool (e.g. `competitor_research_tool` with a narrowed brief) and
merging the result into the existing report as a new version — never a full
re-run.
