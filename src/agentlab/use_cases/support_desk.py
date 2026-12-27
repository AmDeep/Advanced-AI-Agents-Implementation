"""End-to-end customer-support agent application with grounded answers and review gates.

The application intentionally drafts but never sends customer messages. It uses a
local SQLite state store, a small BM25-style knowledge retriever, deterministic
classification, explicit policy review, and checksummed output artifacts.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from typing import Any, Iterable

from ..observability import write_json_atomic, build_artifact_manifest

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_-]{1,}")
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
ACCOUNT_RE = re.compile(r"\b(?:account|customer|card|invoice)[ #:-]*[A-Z0-9-]{5,}\b", re.I)


@dataclass(frozen=True)
class SupportPolicy:
    version: str
    automatic_draft_categories: frozenset[str]
    mandatory_human_review_categories: frozenset[str]
    must_cite_retrieved_articles: bool
    prohibited_claims: tuple[str, ...]
    redact_emails: bool = True
    redact_account_references: bool = True
    retain_raw_input_only_in_local_demo_store: bool = True

    @classmethod
    def from_file(cls, path: str | Path) -> "SupportPolicy":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        required = {"policy_version", "automatic_draft_categories", "mandatory_human_review_categories",
                    "must_cite_retrieved_articles", "prohibited_claims", "external_actions_enabled",
                    "outbound_message_sending_enabled", "pii_handling"}
        if not isinstance(raw, dict) or required - set(raw):
            raise ValueError("support policy is missing required fields")
        if set(raw) != required:
            raise ValueError(f"unsupported support policy fields: {sorted(set(raw) - required)}")
        if raw.get("external_actions_enabled") is not False or raw.get("outbound_message_sending_enabled") is not False:
            raise ValueError("this reference application does not permit external actions or outbound sending")
        automatic, review = raw["automatic_draft_categories"], raw["mandatory_human_review_categories"]
        claims = raw["prohibited_claims"]
        if (not isinstance(automatic, list) or not isinstance(review, list) or not isinstance(claims, list)
                or any(not isinstance(item, str) or not item.strip() for item in automatic + review + claims)):
            raise ValueError("support policy category and claim values must be string arrays")
        if len(set(automatic)) != len(automatic) or len(set(review)) != len(review):
            raise ValueError("support policy category lists must not contain duplicates")
        if set(automatic) & set(review):
            raise ValueError("a category cannot be both auto-draft and mandatory-review")
        known_categories = {"account_security", "billing", "service_incident", "how_to", "general"}
        if set(automatic) | set(review) != known_categories:
            raise ValueError("support policy must explicitly route every known category")
        if not isinstance(raw["must_cite_retrieved_articles"], bool):
            raise ValueError("must_cite_retrieved_articles must be boolean")
        pii = raw["pii_handling"]
        pii_required = {"redact_emails_in_internal_context", "redact_account_references_in_internal_context",
                        "retain_raw_input_only_in_local_demo_store"}
        if not isinstance(pii, dict) or pii_required - set(pii):
            raise ValueError("support policy must define all pii_handling controls")
        if set(pii) != pii_required:
            raise ValueError(f"unsupported PII policy fields: {sorted(set(pii) - pii_required)}")
        if any(not isinstance(pii[key], bool) for key in pii_required):
            raise ValueError("PII handling policy values must be booleans")
        # The example has no secure external model boundary or encrypted production
        # vault. Do not permit a policy that disables redaction or broadens raw-data
        # retention beyond the local demonstration store.
        if not all(pii[key] for key in pii_required):
            raise ValueError("this reference app requires PII redaction and local-store-only raw retention")
        version = raw["policy_version"]
        if not isinstance(version, str) or not version.strip() or len(version) > 64:
            raise ValueError("policy_version must be a non-empty string of at most 64 characters")
        return cls(version, frozenset(automatic), frozenset(review),
                   raw["must_cite_retrieved_articles"], tuple(claims),
                   pii["redact_emails_in_internal_context"],
                   pii["redact_account_references_in_internal_context"],
                   pii["retain_raw_input_only_in_local_demo_store"])


@dataclass(frozen=True)
class SupportTicket:
    ticket_id: str
    subject: str
    body: str
    customer_tier: str = "standard"
    locale: str = "en"

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "SupportTicket":
        if not isinstance(value, dict):
            raise TypeError("ticket must be an object")
        allowed = {"ticket_id", "subject", "body", "customer_tier", "locale"}
        extra = set(value) - allowed
        if extra:
            raise ValueError(f"unsupported ticket fields: {sorted(extra)}")
        required = ("ticket_id", "subject", "body")
        if any(not isinstance(value.get(key), str) or not value[key].strip() for key in required):
            raise ValueError("ticket_id, subject, and body are required non-empty strings")
        if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value["ticket_id"])
                or value["ticket_id"] in {".", ".."}):
            raise ValueError("ticket_id must be a safe filename-compatible identifier")
        if len(value["subject"]) > 500 or len(value["body"]) > 20000:
            raise ValueError("ticket field exceeds configured length limit")
        tier = value.get("customer_tier", "standard")
        if not isinstance(tier, str) or tier not in {"standard", "premium", "enterprise"}:
            raise ValueError("unsupported customer_tier")
        locale = value.get("locale", "en")
        if not isinstance(locale, str) or not re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", locale):
            raise ValueError("locale must be a lower-case language or language-region code")
        return cls(value["ticket_id"], value["subject"], value["body"], value.get("customer_tier", "standard"), locale)

    def to_dict(self) -> dict[str, Any]:
        return {"ticket_id": self.ticket_id, "subject": self.subject, "body": self.body,
                "customer_tier": self.customer_tier, "locale": self.locale}


@dataclass(frozen=True)
class KnowledgeArticle:
    article_id: str
    title: str
    body: str
    path: str


class SupportKnowledgeBase:
    """Small deterministic BM25 retriever suitable for inspectable local examples."""

    def __init__(self, articles: Iterable[KnowledgeArticle]) -> None:
        self.articles = tuple(articles)
        if not self.articles:
            raise ValueError("knowledge base must contain at least one article")
        if len({item.article_id for item in self.articles}) != len(self.articles):
            raise ValueError("knowledge article IDs must be unique")
        self._terms = [self._tokens(article.title + " " + article.body) for article in self.articles]
        self._lengths = [len(item) for item in self._terms]
        self._average_length = sum(self._lengths) / max(1, len(self._lengths))
        document_frequency: dict[str, int] = {}
        for terms in self._terms:
            for token in set(terms):
                document_frequency[token] = document_frequency.get(token, 0) + 1
        self._idf = {token: __import__("math").log(1 + (len(self.articles) - freq + 0.5) / (freq + 0.5))
                     for token, freq in document_frequency.items()}

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return [token for token in TOKEN_RE.findall(text.casefold()) if token not in {
            "the", "and", "for", "with", "that", "this", "from", "your", "you", "are", "can", "how", "what"
        }]

    @classmethod
    def from_directory(cls, directory: str | Path) -> "SupportKnowledgeBase":
        root = Path(directory)
        articles = []
        for path in sorted(root.glob("*.md")):
            content = path.read_text(encoding="utf-8")
            lines = content.splitlines()
            title = next((line.lstrip("# ").strip() for line in lines if line.startswith("#")), path.stem)
            articles.append(KnowledgeArticle(path.stem, title, content, str(path)))
        return cls(articles)

    def search(self, query: str, *, top_k: int = 3) -> list[dict[str, Any]]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be non-empty")
        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
            raise ValueError("top_k must be a positive integer")
        qterms = self._tokens(query)
        k1, b = 1.5, 0.75
        scored = []
        for article, terms, length in zip(self.articles, self._terms, self._lengths):
            frequencies: dict[str, int] = {}
            for token in terms:
                frequencies[token] = frequencies.get(token, 0) + 1
            score = 0.0
            for token in qterms:
                tf = frequencies.get(token, 0)
                idf = self._idf.get(token, 0.0)
                denominator = tf + k1 * (1 - b + b * length / max(1, self._average_length))
                if tf:
                    score += idf * tf * (k1 + 1) / denominator
            if score > 0:
                scored.append((score, article))
        scored.sort(key=lambda item: (-item[0], item[1].article_id))
        return [{"article_id": article.article_id, "title": article.title,
                 "score": round(score, 6), "path": article.path,
                 "excerpt": article.body[:420]} for score, article in scored[:top_k]]


class SupportDeskStore:
    """SQLite workflow state with guarded ticket transitions and append-only audit events."""

    ALLOWED = {
        "received": {"classified"}, "classified": {"retrieved"}, "retrieved": {"drafted"},
        "drafted": {"ready_for_review", "ready_to_send"},
        "ready_for_review": {"approved", "rejected"},
        "approved": {"ready_to_send"}, "rejected": set(), "ready_to_send": set(),
    }

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS tickets (
                    ticket_id TEXT PRIMARY KEY, payload_json TEXT NOT NULL,
                    status TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 0,
                    result_json TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS ticket_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id TEXT NOT NULL,
                    event_type TEXT NOT NULL, payload_json TEXT NOT NULL, created_at TEXT NOT NULL,
                    FOREIGN KEY(ticket_id) REFERENCES tickets(ticket_id)
                );
                CREATE INDEX IF NOT EXISTS idx_ticket_events_ticket ON ticket_events(ticket_id, sequence);
            """)

    def _connect(self):
        from contextlib import contextmanager
        @contextmanager
        def manager():
            db = sqlite3.connect(self.path, timeout=15.0)
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA journal_mode=WAL")
            # This local demo store contains raw customer text. Restrict local file
            # permissions where supported; this is not a substitute for encryption.
            if os.name == "posix":
                for candidate in (Path(self.path), Path(self.path + "-wal"), Path(self.path + "-shm")):
                    if candidate.exists():
                        try:
                            candidate.chmod(0o600)
                        except OSError:
                            pass
            try:
                yield db
                db.commit()
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()
        return manager()

    def create(self, ticket: SupportTicket) -> None:
        payload = json.dumps(ticket.to_dict(), sort_keys=True, allow_nan=False)
        now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()
        with self._connect() as db:
            row = db.execute("SELECT payload_json FROM tickets WHERE ticket_id=?", (ticket.ticket_id,)).fetchone()
            if row:
                if row["payload_json"] != payload:
                    raise ValueError(f"ticket ID {ticket.ticket_id} already exists with different input")
                return
            db.execute("INSERT INTO tickets(ticket_id,payload_json,status,created_at,updated_at) VALUES(?,?,?,?,?)",
                       (ticket.ticket_id, payload, "received", now, now))
            # Keep raw customer text in the protected ticket row only. The exported
            # event stream stores a digest and metadata, not a duplicate PII payload.
            receipt_event = json.dumps({
                "ticket_id": ticket.ticket_id,
                "payload_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
                "received": True,
            }, sort_keys=True, allow_nan=False)
            db.execute("INSERT INTO ticket_events(ticket_id,event_type,payload_json,created_at) VALUES(?,?,?,?)",
                       (ticket.ticket_id, "received", receipt_event, now))

    def transition(self, ticket_id: str, new_status: str, payload: dict[str, Any], *, expected_version: int | None = None) -> int:
        now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status,version FROM tickets WHERE ticket_id=?", (ticket_id,)).fetchone()
            if row is None:
                raise KeyError(ticket_id)
            current, version = row["status"], int(row["version"])
            if expected_version is not None and version != expected_version:
                raise RuntimeError(f"stale ticket version: expected {expected_version}, found {version}")
            if new_status not in self.ALLOWED.get(current, set()):
                raise ValueError(f"invalid ticket transition {current} -> {new_status}")
            body = json.dumps(payload, sort_keys=True, allow_nan=False)
            db.execute("UPDATE tickets SET status=?,version=?,result_json=?,updated_at=? WHERE ticket_id=? AND version=?",
                       (new_status, version + 1, body, now, ticket_id, version))
            db.execute("INSERT INTO ticket_events(ticket_id,event_type,payload_json,created_at) VALUES(?,?,?,?)",
                       (ticket_id, new_status, body, now))
            return version + 1

    def list_events(self, ticket_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT event_type,payload_json,created_at FROM ticket_events WHERE ticket_id=? ORDER BY sequence", (ticket_id,)).fetchall()
        return [{"event_type": row["event_type"], "payload": json.loads(row["payload_json"]), "created_at": row["created_at"]} for row in rows]


class SupportDeskApplication:
    """Run batch support triage, evidence retrieval, drafting, QA, and human routing."""

    def __init__(self, *, knowledge_dir: str | Path, policy_path: str | Path | None = None) -> None:
        self.knowledge_dir = Path(knowledge_dir)
        self.knowledge = SupportKnowledgeBase.from_directory(self.knowledge_dir)
        self.policy = SupportPolicy.from_file(policy_path) if policy_path else SupportPolicy(
            "1.0", frozenset({"how_to"}),
            frozenset({"account_security", "billing", "service_incident", "general"}),
            True, ("refund issued", "account unlocked", "password changed", "payment reversed", "issue resolved"),
            True, True, True,
        )

    @staticmethod
    def classify(ticket: SupportTicket) -> dict[str, Any]:
        text = (ticket.subject + " " + ticket.body).casefold()
        rules = [
            ("account_security", ("mfa", "account takeover", "suspicious login", "locked out", "password"), "high", True),
            ("billing", ("charged twice", "duplicate charge", "refund", "payment"), "medium", True),
            ("service_incident", ("outage", "unavailable", "500 error", "service down"), "high", True),
            ("how_to", ("download", "export", "where can i", "how do i"), "low", False),
        ]
        for category, keywords, severity, review in rules:
            if any(keyword in text for keyword in keywords):
                return {"category": category, "severity": severity, "requires_human_review": review,
                        "matched_rule": category, "classification_version": "rules-v1"}
        return {"category": "general", "severity": "low", "requires_human_review": True,
                "matched_rule": "default_escalation", "classification_version": "rules-v1"}

    def redact_pii(self, text: str) -> str:
        value = EMAIL_RE.sub("[REDACTED_EMAIL]", text) if self.policy.redact_emails else text
        if self.policy.redact_account_references:
            value = ACCOUNT_RE.sub("[REDACTED_ACCOUNT_REFERENCE]", value)
        return value

    def draft(self, ticket: SupportTicket, classification: dict[str, Any], retrieved: list[dict[str, Any]]) -> str:
        safe_subject = self.redact_pii(ticket.subject)
        references = " ".join(f"[KB:{item['article_id']}]" for item in retrieved)
        if classification["requires_human_review"]:
            body = (
                f"Thank you for contacting support about: {safe_subject}. "
                "We have recorded the issue and routed it to a specialist for review. "
                "No account, billing, or service changes have been made by this assistant. "
                "A support specialist will verify the details before taking action."
            )
        elif retrieved:
            body = (
                f"Thank you for contacting support about: {safe_subject}. "
                "Based on our help documentation, the recommended steps are described in the referenced article(s). "
                "Please follow the documented steps and reply if the issue remains unresolved."
            )
        else:
            body = "Thank you for contacting support. We could not locate a verified help article, so this request has been routed for review."
        return body + (f" Evidence: {references}" if references else "")

    def quality_gate(self, draft: str, retrieved: list[dict[str, Any]], classification: dict[str, Any]) -> dict[str, Any]:
        claims = [phrase for phrase in self.policy.prohibited_claims if phrase in draft.casefold()]
        citation_ids = re.findall(r"\[KB:([a-zA-Z0-9_-]+)\]", draft)
        known = {item["article_id"] for item in retrieved}
        cited = set(citation_ids)
        invalid_citations = sorted(cited - known)
        missing_citations = sorted(known - cited) if self.policy.must_cite_retrieved_articles else []
        evidence_sufficient = bool(retrieved) or classification["requires_human_review"]
        passed = not claims and not invalid_citations and not missing_citations and evidence_sufficient
        return {"passed": passed, "unsupported_action_claims": claims,
                "invalid_citations": invalid_citations, "missing_citations": missing_citations,
                "citation_ids": citation_ids, "retrieved_article_ids": sorted(known),
                "review_required": classification["requires_human_review"],
                "policy_version": self.policy.version}

    def run(self, tickets_path: str | Path, *, output_dir: str | Path) -> dict[str, Any]:
        source = Path(tickets_path)
        target = Path(output_dir).resolve()
        target.mkdir(parents=True, exist_ok=True)
        if any(target.iterdir()):
            raise FileExistsError(f"output directory must be empty: {target}")
        raw_tickets = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
        tickets = [SupportTicket.from_dict(item) for item in raw_tickets]
        if not tickets or len({item.ticket_id for item in tickets}) != len(tickets):
            raise ValueError("input must contain at least one ticket with unique IDs")
        store = SupportDeskStore(target / "support_state.sqlite3")
        results = []
        for ticket in tickets:
            store.create(ticket)
            # PII is redacted before text is passed to classification/retrieval
            # components. The unredacted record is retained only in the local demo DB.
            safe_ticket = SupportTicket(
                ticket.ticket_id, self.redact_pii(ticket.subject), self.redact_pii(ticket.body),
                ticket.customer_tier, ticket.locale,
            )
            classification = self.classify(safe_ticket)
            category = classification["category"]
            classification["requires_human_review"] = (
                category in self.policy.mandatory_human_review_categories
                or category not in self.policy.automatic_draft_categories
            )
            classification["policy_version"] = self.policy.version
            store.transition(ticket.ticket_id, "classified", classification)
            query = safe_ticket.subject + " " + safe_ticket.body
            retrieved = self.knowledge.search(query, top_k=3)
            store.transition(ticket.ticket_id, "retrieved", {"sources": [item["article_id"] for item in retrieved]})
            draft = self.draft(safe_ticket, classification, retrieved)
            qa = self.quality_gate(draft, retrieved, classification)
            if not qa["passed"]:
                status = "ready_for_review"
            elif classification["requires_human_review"]:
                status = "ready_for_review"
            else:
                status = "ready_to_send"
            redacted_internal_context = safe_ticket.body
            result = {"ticket_id": ticket.ticket_id, "classification": classification,
                      "retrieval": retrieved, "draft": draft, "quality_gate": qa,
                      "decision": status, "message_sent": False,
                      "input_pii_redacted_in_internal_context": redacted_internal_context != ticket.body,
                      "raw_customer_body_written_to_draft": False}
            store.transition(ticket.ticket_id, "drafted", result)
            store.transition(ticket.ticket_id, status, result)
            results.append(result)
            write_json_atomic(target / "tickets" / f"{ticket.ticket_id}.json", result)
            (target / "drafts").mkdir(exist_ok=True)
            (target / "drafts" / f"{ticket.ticket_id}.md").write_text(
                f"# Draft response — {ticket.ticket_id}\n\n{draft}\n\n## QA\n\n```json\n{json.dumps(qa, indent=2)}\n```\n",
                encoding="utf-8",
            )
        review = [row for row in results if row["decision"] == "ready_for_review"]
        summary = {"status": "passed" if all(row["quality_gate"]["passed"] for row in results) else "failed",
                   "policy_version": self.policy.version,
                   "ticket_count": len(results), "drafts_created": len(results),
                   "ready_to_send": sum(row["decision"] == "ready_to_send" for row in results),
                   "human_review_required": len(review), "messages_sent": 0,
                   "all_quality_gates_passed": all(row["quality_gate"]["passed"] for row in results)}
        write_json_atomic(target / "ticket_results.json", results)
        write_json_atomic(target / "review_queue.json", review)
        write_json_atomic(target / "run_summary.json", summary)
        with (target / "ticket_events.jsonl").open("w", encoding="utf-8") as handle:
            for ticket in tickets:
                for event in store.list_events(ticket.ticket_id):
                    handle.write(json.dumps({"ticket_id": ticket.ticket_id, **event}, sort_keys=True) + "\n")
        files = [p for p in target.rglob("*") if p.is_file() and p.name != "artifact_manifest.json"]
        manifest = build_artifact_manifest(target, files, run_id="support-desk-reference-run")
        write_json_atomic(target / "artifact_manifest.json", manifest)
        return {**summary, "output_dir": str(target), "artifact_count": len(manifest["artifacts"]),
                "artifact_manifest": str(target / "artifact_manifest.json")}
