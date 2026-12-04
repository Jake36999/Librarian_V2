"""Importing this package registers every tool with the registry."""
from . import authoring, batch, browse, canvas, capabilities, communities, core, delegate, desk, extract, intake, lenses, library, macros, model_catalog, model_expectations, pdf, ranking, results, sandbox, scout, sessions, staging, taxonomy, upkeep, v1_migration, vault, web, work_search, workbench, workflows  # noqa: F401,E501
from . import audited  # noqa: F401,E402  (HARNESS-06 research rounds)
from . import plan_dispatch  # noqa: F401,E402
from . import pace  # noqa: F401,E402  (the lead's own effort, up to the person's)
from . import resolve  # noqa: F401,E402  (argument resolvers, R2)
from . import source_reading  # noqa: F401,E402  (bounded original/conversion page reads)
from . import folders  # noqa: F401,E402  (folder review on every surface, M1a)
from . import envelope  # noqa: F401,E402  (the permission envelope, asked once, M2)
from . import tickets  # noqa: F401,E402  (tickets for failures and misalignments, M3)
from . import work  # noqa: F401,E402  (durable development and research assignments)
from . import repair  # noqa: F401,E402  (supervised ticket repair loop, M6 / Track D)
from . import roles  # noqa: F401,E402  (remedy R6: re-qualify and swap a role's model)

from . import source_review  # noqa: F401 (source uncertainty, separate from provenance)
from . import source_label  # noqa: F401,E402  (a person changes an authorship label, Track G4)
