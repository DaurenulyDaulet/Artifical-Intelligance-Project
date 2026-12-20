# Scope

- Two demo profiles share one FastAPI implementation. The only supported mutation is a fixed in-memory change to the demo document read. The maximum is one. ZIP uploads support static inventory only.
- Direct select calls, where, filter, order_by chains and simple left-side tenant_id equality with a named variable are recognized heuristically. Aliases, nested functions, helpers, joins, raw SQL, complex boolean logic, assignments across statements and dynamic queries may be missed or misattributed. A file with no recognized condition gets a file-level notice. Unsupported expressions are not exhaustively enumerated.
- No writes, production authentication, RLS, live targets or arbitrary dependency installation. Downloaded tests expect the demo app module.
- The optional model proposes fixture combinations only. Generation has one attempt. The provider contract is unit tested with a mock. No live provider verification.
- Local single-process operation. The dashboard summarizes at most 100 jobs. No retention scheduler or aggregate project score. Images and demo packages may drift between builds.
