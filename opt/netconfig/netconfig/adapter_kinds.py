"""The single list of typed central adapter check kinds (no imports, safe everywhere)."""

ADAPTER_KINDS = frozenset({"dns", "ntp", "sql_health", "vcenter", "hyperv", "azure_health", "cloud_read", "mail", "ldap", "script", "k8s", "radius", "http_content"})
