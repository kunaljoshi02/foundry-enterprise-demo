"""Reversible, account-only public access. Never modifies authentication or dependencies."""

from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import time

API_VERSION = "2026-09-01"


class AccessRestorationError(RuntimeError):
    pass


def account_url(resource_id):
    if not re.fullmatch(
        r"/subscriptions/[0-9a-f-]{36}/resourceGroups/[^/?#]+/providers/"
        r"Microsoft\.CognitiveServices/accounts/[a-z0-9-]+", resource_id, re.IGNORECASE,
    ):
        raise ValueError("Expected the ARM ID of a Foundry account, not a project or another resource.")
    return f"https://management.azure.com{resource_id}?api-version={API_VERSION}"


def read_account(client, resource_id, *, require_keyless=False):
    account = client.request("GET", account_url(resource_id))
    properties = account["properties"]
    if properties.get("publicNetworkAccess") not in {"Enabled", "Disabled"}:
        raise RuntimeError("Account publicNetworkAccess is missing/unsupported; do not assume a default.")
    if require_keyless and properties.get("disableLocalAuth") is not True:
        raise RuntimeError("This access window requires local/key authentication to remain disabled.")
    return properties


def wait_for_access(client, resource_id, desired, timeout=120):
    deadline = time.monotonic() + timeout
    while True:
        properties = read_account(client, resource_id)
        if properties["publicNetworkAccess"] == desired:
            return properties
        if time.monotonic() >= deadline:
            raise RuntimeError(f"Timed out verifying publicNetworkAccess={desired}; use the recovery journal.")
        time.sleep(2)


def restore_access(client, resource_id, journal_path):
    state = json.loads(Path(journal_path).read_text(encoding="utf-8"))
    if state["resource_id"].lower() != resource_id.lower():
        raise ValueError("Access journal does not belong to the requested Foundry account.")
    original = state["original_public_network_access"]
    if original not in {"Enabled", "Disabled"}:
        raise ValueError("Access journal has no valid original network setting.")
    current = read_account(client, resource_id)
    if current["publicNetworkAccess"] != original:
        client.request("PATCH", account_url(resource_id), body={
            "properties": {"publicNetworkAccess": original},
        })
    restored = wait_for_access(client, resource_id, original)
    state["restored"] = True
    state["restored_at"] = datetime.now(timezone.utc).isoformat()
    Path(journal_path).write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    if any(restored.get(key) != state["unchanged_properties"][key] for key in state["unchanged_properties"]):
        raise RuntimeError("Public access restored, but authentication/firewall/private endpoints changed externally; review before claiming full restoration.")
    return {"status": "original_access_restored", "publicNetworkAccess": original}


def run_with_public_access(client, resource_id, journal_path, command, command_timeout=900):
    if not command:
        raise ValueError("A bounded deployment command is required; no unattended open-ended public window.")
    if not 1 <= command_timeout <= 3600:
        raise ValueError("The public-window command timeout must be between 1 and 3600 seconds.")
    journal_path = Path(journal_path)
    original = read_account(client, resource_id, require_keyless=True)
    state = {
        "resource_id": resource_id,
        "original_public_network_access": original["publicNetworkAccess"],
        "opened_at": datetime.now(timezone.utc).isoformat(),
        "restored": False,
        "unchanged_properties": {
            key: deepcopy(original.get(key))
            for key in ("disableLocalAuth", "networkAcls", "privateEndpointConnections")
        },
    }
    journal_path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation preserves the original state even after a crash or repeated invocation.
    with journal_path.open("x", encoding="utf-8") as journal:
        journal.write(json.dumps(state, indent=2) + "\n")
    try:
        if original["publicNetworkAccess"] != "Enabled":
            client.request("PATCH", account_url(resource_id), body={
                "properties": {"publicNetworkAccess": "Enabled"},
            })
        opened = wait_for_access(client, resource_id, "Enabled")
        if any(opened.get(key) != value for key, value in state["unchanged_properties"].items()):
            raise RuntimeError("Unexpected authentication/firewall/private-endpoint change; abort the access window.")
        subprocess.run(command, check=True, shell=False, timeout=command_timeout)
    finally:
        try:
            restore_access(client, resource_id, journal_path)
        except (RuntimeError, ValueError, OSError) as exc:
            raise AccessRestorationError(
                "URGENT: original Foundry access could not be verified. "
                "Use foundry-access --action restore --apply with the saved journal immediately."
            ) from exc
    return {"status": "command_completed_original_access_restored"}
