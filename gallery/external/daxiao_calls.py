"""daxiao-calls: live site sends `X-Frame-Options: DENY`, so the gallery
launches it by redirect (new tab) until its nginx allows framing by this
platform. The application's own UI copy is Chinese; the gallery card and case
study carry both English and Chinese display content."""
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
        # Same images, same order: only the captions are replaced.
        problem_zh=(
            "一位市场博主每天发布大量含预测的视频,却没人能回答“他真的这么说过吗?说对了吗?”——"
            "观点埋在几小时的转写稿里,是自由口语文本,而且从未与指数实际走势对照验证。"
        ),
        solution_zh=(
            "一个 Django + 模板项目把转写稿变成数据,并在其上叠一个问答 agent。"
            "观点被抽取为结构化断言(原文引用、所指日期、指数点位或方向),由代码对照交易日收盘价"
            "验证,结果只有四种:兑现、未兑现、待验证、无法验证。与计算结果矛盾的回答会被打回重写,"
            "每次运行都展示完整链路:路由、工具选择、引用判定、prompt 与模型原始输出。"
        ),
        stack_zh=(
            "Django + 模板\n"
            "PostgreSQL\n"
            "OpenAI 兼容 LLM\n"
            "Server-Sent Events\n"
            "黄金集评测"
        ),
        results_zh=(
            "匿名访客即可提问(每天 10 个共享问题),每条结论都带原文引用\n"
            "LLM 抽取必须通过引用对齐、说话人归属与置信度门槛,才进入公开统计\n"
            "缓存 key 包含转写稿哈希、prompt/schema 与模型版本,升级后只重抽受影响的视频\n"
            "黄金集评测把控全量重抽;另有独立回归集从事件日志为问答 agent 打分"
        ),
        screenshots_zh=(
            (
                "cases/daxiao-calls/market-chart.png",
                "带预测标记的指数走势图",
            ),
            (
                "cases/daxiao-calls/agent-trace.png",
                "一次问答运行的流程与判定卡片",
            ),
        ),
    ),
    title_zh="大霄观点追踪 — 可回溯的预测问答",
    summary_zh=(
        "公开追踪站:从每日视频转写中提取可验证的市场预测,并与指数实际走势对照;"
        "问答页的每个回答都锚定原文引用,并附可回放的 agent 执行链路。"
    ),
    tags_zh=("django", "LLM Agent", "RAG", "评测", "数据流水线"),
)
