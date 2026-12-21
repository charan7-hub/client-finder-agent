# Architecture and implementation plan

The browser uses a FastAPI JSON API. SQLAlchemy's async session persists CRM records. PostgreSQL is the intended deployment database; SQLite is available for local development.

## Delivery phases

1. Foundation: local lead, research, draft, activity and follow-up records. Authentication, role ownership and migrations remain outstanding.
2. Apollo discovery and selected enrichment, with provider credit tracking.
3. Public research and Nemotron analysis with evidence records.
4. Deterministic scoring and personalized draft generation. Manual drafts and approval records are available.
5. Gmail connection and approved sending.
6. Reply classification, suppression and scheduled follow-up processing.
7. Analytics, Telegram notifications and operational readiness.

The local application does not connect to external providers or send email. The current approval status records a local decision only. Production deployment requires completion of the outstanding phases and independent review of access controls and data handling.

