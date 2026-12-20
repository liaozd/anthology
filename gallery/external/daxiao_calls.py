"""daxiao-calls: live site sends `X-Frame-Options: DENY`, so the gallery
launches it by redirect (new tab) until its nginx allows framing by this
platform. UI copy is Chinese; the card and case study are in English."""
from common.registry import CaseStudy, ExternalProjectMeta

META = ExternalProjectMeta(
    slug="daxiao-calls",
    title="Daxiao Calls — Traceable Forecast Q&A",
    url="https://daxiao.lumiq.top/",
    repo_url="https://github.com/liaozd/daxiao-calls",
    summary=(
        "A public tracker that extracts verifiable market forecasts from daily "
        "video transcripts and checks them against the index — with a Q&A page "
        "whose every answer is grounded in verbatim citations and a replayable "
        "agent trace."
    ),
    tags=("django", "llm-agent", "rag", "evals", "data-pipeline"),
    case_study=CaseStudy(
        problem=(
            "A market commentator publishes daily videos full of predictions, but "
            "nobody can answer \"did he say that, and was he right?\" Claims are "
            "buried in hours of transcripts, written in free-form spoken Chinese, "
            "and never checked against what the index actually did."
        ),
        solution=(
            "A single Django + templates project turns the transcripts into data "
            "and puts a Q&A agent on top. Claims become structured assertions "
            "(verbatim quote, claimed date, index level or direction) that code "
            "verifies against trading-day closes, with exactly four outcomes: "
            "fulfilled, missed, pending, unverifiable. Answers that contradict "
            "the computed result are sent back for revision, and every run shows "
            "its full trace: routing, tool choice, citation verdicts, prompts and "
            "raw model output."
        ),
        stack=(
            "Django + templates\n"
            "PostgreSQL\n"
            "OpenAI-compatible LLM\n"
            "Server-sent events\n"
            "Gold-set evaluation"
        ),
        results=(
            "Anonymous visitors can ask questions (10 shared questions per day) "
            "and every conclusion carries a verbatim citation\n"
            "LLM extractions must pass quote alignment, speaker attribution and "
            "confidence gates before they reach public statistics\n"
            "Cache keys include transcript hash, prompt/schema and model "
            "version, so upgrades re-extract only affected videos\n"
            "A gold-set evaluation gates full re-extraction; a separate "
            "regression suite scores the Q&A agent from its event log"
        ),
        screenshots=(
            (
                "cases/daxiao-calls/market-chart.png",
                "The index chart with forecast markers (Chinese UI)",
            ),
            (
                "cases/daxiao-calls/agent-trace.png",
                "A Q&A run's pipeline and decision cards (Chinese UI)",
            ),
        ),
    ),
)
