"""One registered work interface for agents, CLI and the future visual board."""
from ..registry import Card, Context, tool
from ..work_service import WorkService
from ..work_ledger import WorkError


@tool("work_contract", tier="consult", effect="read", needs_vault=False,
      card=Card("Read the versioned work specification and supported execution profiles", "constructing a development or research assignment"))
def work_contract(ctx: Context) -> dict:
    from ..work_service import specification_schema, PROFILES
    return {"schema_version": 1, "spec_schema": specification_schema(), "profiles": PROFILES,
            "commission_process": "work-ticket", "commission_inputs": ["ticket_id", "spec_sha256"],
            "idempotency": "principal and operation for create; ticket and operation thereafter; never a session"}


def service(ctx: Context) -> WorkService:
    value = ctx.extras.get("work_service")
    return value if isinstance(value, WorkService) else WorkService(ctx.vault)


@tool("work_create", tier="contribute", effect="write", scope="library",
      card=Card("Create a durable work assignment without starting paid work", "development or research needs an owned specification"))
def work_create(ctx: Context, spec: dict, request_key: str) -> dict:
    return service(ctx).create(ctx, spec, request_key)


@tool("work_update", tier="contribute", effect="write", scope="library",
      card=Card("Revise work and invalidate its previous approval", "the specification or permitted outcome changes"))
def work_update(ctx: Context, ticket_id: str, version: int, changes: dict, request_key: str,
                commission_id: str = "") -> dict:
    return service(ctx).update(ctx, ticket_id, version, changes, request_key)


@tool("work_prepare", tier="contribute", effect="write", scope="library",
      card=Card("Assemble source-bound context and obtain a bounded Lead proposal", "a draft has a planning mandate and budget"))
def work_prepare(ctx: Context, ticket_id: str, version: int, request_key: str,
                 commission_id: str = "") -> dict:
    return service(ctx).prepare(ctx, ticket_id, version, request_key)


@tool("work_approve", tier="contribute", effect="write", scope="library",
      card=Card("Approve an exact work proposal and queue its autonomous execution", "the owner or commissioned agent reviewed the pinned plan"))
def work_approve(ctx: Context, ticket_id: str, version: int, proposal_sha256: str,
                 request_key: str, commission_id: str = "") -> dict:
    return service(ctx).approve(ctx, ticket_id, version, proposal_sha256, request_key)


@tool("work_get", tier="consult", effect="read",
      card=Card("Read one work ticket, its version, next action and evidence references", "checking progress before a decision"))
def work_get(ctx: Context, ticket_id: str) -> dict:
    return service(ctx).get(ticket_id)


@tool("work_list", tier="consult", effect="read",
      card=Card("List this library's work tickets", "finding queued, blocked or completed assignments"))
def work_list(ctx: Context, status: str = "", after: str = "", limit: int = 50) -> dict:
    return service(ctx).list(status, after, limit)


@tool("work_events", tier="consult", effect="read",
      card=Card("Read durable work updates after a cursor", "collecting progress without rereading complete logs"))
def work_events(ctx: Context, ticket_id: str = "", after: int = 0, limit: int = 100) -> dict:
    return service(ctx).ledger.events(ticket_id, after, limit)


@tool("work_cancel", tier="contribute", effect="write", scope="library",
      card=Card("Request cancellation and retain partial evidence", "stopping a ticket under its existing mandate"))
def work_cancel(ctx: Context, ticket_id: str, version: int, reason: str, request_key: str,
                commission_id: str = "") -> dict:
    return service(ctx).cancel(ctx, ticket_id, version, reason, request_key)


@tool("work_reconcile", tier="curate", effect="write", scope="library",
      card=Card("Make a damaged, rewound or copied work ledger writable again; quarantine its damaged tail and withdraw unprovable approvals",
                "work_list reports an integrity problem and every work change is refused"))
def work_reconcile(ctx: Context, reason: str) -> dict:
    return service(ctx).reconcile(ctx, reason)


@tool("work_resume", tier="contribute", effect="write", scope="library",
      card=Card("Resume approved work after resolving its named blocker", "authority and evidence remain valid after a pause"))
def work_resume(ctx: Context, ticket_id: str, version: int, resolution: str, request_key: str,
                commission_id: str = "", reconciliation: list[dict] | None = None) -> dict:
    return service(ctx).resume(ctx, ticket_id, version, resolution, request_key, reconciliation)
