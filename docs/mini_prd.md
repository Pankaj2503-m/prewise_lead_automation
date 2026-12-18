# Mini PRD: Agentic Lead Automation

## Problem and users

Small digital agencies receive leads through forms and social messages, then manually copy details, assess fit, and decide who should respond. The MVP helps an agency operator see a consistent lead record and a reasoned next step. Users are sales operators and an owner reviewing uncertain or sensitive messages.

## Goals

- Capture website and Instagram shaped payloads through separate endpoints.
- Normalize, deduplicate, qualify, and score each lead.
- Protect opt-outs and sensitive cases by routing to review.
- Provide a local dashboard and reproducible synthetic evaluation.

## Scope and behavior

The API accepts source specific payloads, extracts available fields, asks up to two clarifying questions, assigns a rubric score and confidence, and persists a lead with activity history. HOT creates a simulated consultation action; WARM queues a simulated follow-up; COLD is parked in nurture. Low confidence, sensitive content, and explicit human requests route for review. No external communication is sent. Operators can inspect leads and make allowed status changes.

## Success measures

Evaluation reports accuracy, class precision/recall, HOT recall, field extraction proxy, routing correctness, duplicate handling, local latency, and estimated local cost. These metrics are generated over a small synthetic set and should not be treated as production KPIs. A production pilot should add consented real-world labels and monitor opt-out handling, review workload, and missed HOT leads.

## Risks and non-goals

Keyword extraction misses paraphrases and multi-language text. Identity matching can merge shared contact addresses. No CRM sync, authentication, retention policy, real meeting booking, or message delivery is provided. The local-first provider is intentionally transparent; remote LLM support requires a reviewed provider adapter, schema constrained response, retry budget, timeout, and data governance decision.
