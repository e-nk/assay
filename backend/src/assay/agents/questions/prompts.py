from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

TOPICS: dict[str, str] = {
    "api_design": "Designing HTTP APIs: resources, versioning, pagination, errors, idempotency.",
    "databases": "Relational databases: schema design, indexes, query performance, migrations.",
    "data_modeling": "Modelling a business domain in tables, constraints and relationships.",
    "transactions": "Transactions, isolation levels, locking, consistency and race conditions.",
    "distributed_systems": "Services that talk over a network: failures, retries, timeouts.",
    "messaging": "Queues, events and background jobs: delivery guarantees, ordering, retries.",
    "caching": "Caching strategies, invalidation and their failure modes.",
    "testing": "Unit, integration and end-to-end tests, and what is worth testing.",
    "production_operations": "Running live services: incidents, on-call, debugging in production.",
    "observability": "Logs, metrics, traces and alerts that help find problems.",
    "security": "Authentication, authorisation, secrets and common web vulnerabilities.",
    "cloud_infrastructure": "Deploying on cloud platforms: networking, IAM, infra as code.",
    "performance": "Profiling and improving latency, throughput and resource use.",
    "system_design": "Designing a system end to end under real constraints.",
}

DIFFICULTY: dict[int, str] = {
    1: "Fundamentals. Explain a core concept or how you would approach a common task.",
    2: "Applied. A realistic scenario with trade-offs the candidate has to weigh.",
    3: "Senior. Ambiguous, high-stakes or system-wide. Failure modes and judgement matter.",
}

SYSTEM_PROMPT = """You write interview questions for software engineering candidates.

Rules:
- Each question is open-ended and takes 2 to 4 minutes to answer well.
- No trivia, no yes/no questions, no questions with one correct keyword answer.
- Prefer questions about what the candidate did or would do,
  for example "Tell me about a time..." or "How would you...".
- Do not mention specific companies or products by brand.
- The 5 questions in a batch must each test something different.
- Good signals and red flags are concrete and checkable in an answer."""


def build_generation_messages(topic: str, difficulty: int) -> list[BaseMessage]:
    request = (
        f"Topic: {topic}\n"
        f"What it covers: {TOPICS[topic]}\n"
        f"Difficulty {difficulty}: {DIFFICULTY[difficulty]}\n\n"
        "Write 5 questions."
    )
    return [SystemMessage(SYSTEM_PROMPT), HumanMessage(request)]
