from uuid import UUID

# Demo tenant scope. In production these come from the IAM principal.
DEMO_ORG_ID = UUID("11111111-1111-4111-8111-111111111111")
DEMO_SITE_ID = UUID("22222222-2222-4222-8222-222222222222")

STATUS_VALUES = (
    "vacant",
    "reserved",
    "leased",
    "expiring",
    "maintenance",
    "disabled",
)
