"""Publish the fixed policy advisor through Foundry's scoped Microsoft 365 channel."""

import argparse
import base64
import copy
import io
import json
from pathlib import Path
import zipfile

from refresh_demo import Client, CloudError, PROJECT, completed_assistant_text

AGENT = "policy-coverage-advisor"
VERSION = "11"
REPO_URL = "https://github.com/kunaljoshi02/foundry-enterprise-demo"
REQUEST = {
    "agentDisplayName": "Contoso Policy Coverage Advisor",
    "performBotRegistration": True,
    "publishScope": "Shared",
    "publishAsAutopilot": False,
    "appVersion": "1.0.0",
    "shortDescription": "Synthetic insurance policy Q&A with clause citations and human-review boundaries.",
    "fullDescription": (
        "A learning demo grounded in synthetic Contoso policy wordings. "
        "Explains coverage, excesses, limits and exclusions with citations. "
        "Not insurance advice, a payment system or an autonomous claims handler. "
        "Use synthetic questions only; do not submit real policyholder or claim information."
    ),
    "developerName": "Foundry Enterprise Demo",
    "developerWebsiteUrl": REPO_URL,
    "privacyUrl": REPO_URL + "/blob/refresh-ignite-2026/docs/channel-data-use.md",
    "termsOfUseUrl": REPO_URL + "/blob/refresh-ignite-2026/docs/channel-demo-terms.md",
}


def channel_endpoint(original):
    """Preserve routing/direct protocols and fail on a conflicting channel scheme."""
    endpoint = copy.deepcopy(original)
    bot_schemes = [
        item for item in endpoint.get("authorization_schemes", [])
        if item.get("type", "").startswith("BotService")
    ]
    if any(item.get("type") != "BotServiceRbac" for item in bot_schemes):
        raise ValueError("Existing Bot Service authorization conflicts with Shared publishing.")
    protocols = endpoint.setdefault("protocols", [])
    if "activity" not in protocols:
        protocols.append("activity")
    configuration = endpoint.setdefault("protocol_configuration", {})
    configuration.setdefault("activity", {})["enable_m365_public_endpoint"] = True
    for protocol in protocols:
        configuration.setdefault(protocol, {})
    schemes = endpoint.setdefault("authorization_schemes", [])
    if not schemes:
        raise ValueError("Missing existing direct-client authorization; refusing to invent it.")
    if not bot_schemes:
        schemes.append({"type": "BotServiceRbac"})
    return endpoint


def validate_package(content):
    with zipfile.ZipFile(io.BytesIO(content)) as package:
        manifest = json.loads(package.read("manifest.json"))
        for name in ("color", "outline"):
            package.read(manifest["icons"][name])
    if manifest["name"]["short"] != REQUEST["agentDisplayName"]:
        raise ValueError("Generated manifest display name differs.")
    if manifest["version"] != REQUEST["appVersion"]:
        raise ValueError("Unexpected initial package version; inspect previous publication.")
    bot_id = manifest["bots"][0]["botId"]
    if manifest["webApplicationInfo"]["id"] != bot_id:
        raise ValueError("Generated application and bot identities differ.")
    if manifest["copilotAgents"]["customEngineAgents"][0]["id"] != bot_id:
        raise ValueError("Generated Copilot identity differs.")
    return manifest


def require_delegated_token(token):
    # Credential provenance comes from AzureCliCredential; never log the token.
    claims = json.loads(base64.urlsafe_b64decode(token.split(".")[1] + "==="))
    if claims.get("idtyp") == "app" or not claims.get("scp"):
        raise ValueError("Microsoft 365 requires a delegated user token, not managed identity.")
    if claims.get("tid") != "48640a7a-0e09-4f2d-87c1-d483b3c9519d":
        raise ValueError("Publishing identity belongs to a different tenant.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "package", "publish", "status", "restore"))
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--user-auth", action="store_true", help="Use the jump host's signed-in Azure CLI user exclusively.")
    parser.add_argument(
        "--publisher-user-confirmed", action="store_true",
        help="Confirm execution uses the intended interactive user's Azure identity, not VM MI.",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.action != "status" and not args.apply:
        print(json.dumps({"status": "plan_only", "action": args.action, "request": REQUEST}))
        return
    if args.action in ("package", "publish") and not args.user_auth:
        raise ValueError("Package validation and catalog publication require --user-auth.")
    if args.action == "publish" and not args.publisher_user_confirmed:
        raise ValueError("Shared catalog ownership requires the intended user's publishing identity.")
    if args.action == "publish" and (args.output_dir / "publish-response.json").exists():
        raise ValueError("A publish response already exists; inspect catalog state before republishing.")
    client = Client()
    if args.user_auth:
        from azure.identity import AzureCliCredential

        client.credential.close()
        client.credential = AzureCliCredential(
            tenant_id="48640a7a-0e09-4f2d-87c1-d483b3c9519d", process_timeout=60,
        )
    url = PROJECT + f"/agents/{AGENT}"
    result = {"action": args.action, "agent": AGENT, "expected_version": VERSION}
    try:
        current = client.request("GET", url + "?api-version=v1")
        original = current["agent_endpoint"]
        if args.action in ("package", "publish"):
            require_delegated_token(client.credential.get_token("https://ai.azure.com/.default").token)
            if not original.get("protocol_configuration", {}).get("activity", {}).get("enable_m365_public_endpoint"):
                raise ValueError("Prepare the private-project Activity endpoint first.")
            if {"type": "BotServiceRbac"} not in original.get("authorization_schemes", []):
                raise ValueError("Expected Shared BotServiceRbac authorization is missing.")
        expected = [{"type": "FixedRatio", "agent_version": VERSION, "traffic_percentage": 100}]
        if original["version_selector"]["version_selection_rules"] != expected:
            raise ValueError("Advisor serving route changed; inspect before publishing.")
        snapshot = args.output_dir / "endpoint-before.json"
        if args.action == "restore":
            saved = json.loads(snapshot.read_text())
            client.request("PATCH", url + "?api-version=v1", body={"agent_endpoint": saved})
            result["status"] = "endpoint_restored_catalog_not_unpublished"
        elif args.action == "status":
            result.update(status="read_back", endpoint=original)
        elif args.action == "prepare":
            if snapshot.exists():
                raise ValueError("Preparation snapshot exists; inspect status instead of blindly retrying.")
            snapshot.write_text(json.dumps(original, indent=2))
            desired = channel_endpoint(original)
            client.request("PATCH", url + "?api-version=v1", body={"agent_endpoint": desired})
            after = client.request("GET", url + "?api-version=v1")["agent_endpoint"]
            if not after["protocol_configuration"]["activity"]["enable_m365_public_endpoint"]:
                raise ValueError("Activity public exception read-back failed.")
            if after["version_selector"] != original["version_selector"]:
                raise ValueError("Publication preparation changed serving version.")
            response = client.request("POST", url + "/endpoint/protocols/openai/responses?api-version=v1", body={
                "input": "Synthetic HO-3: which clauses cover sudden washing-machine escape of water, excess and trace/access?",
                "stream": False,
            })
            text = completed_assistant_text(response)
            if "2.3" not in text or "2.4" not in text:
                raise ValueError("Advisor preparation smoke lacks governing citations.")
            result.update(status="channel_configured", endpoint=after, response_id=response["id"])
        elif args.action == "package":
            # Client.request parses JSON; packages require an authenticated binary read.
            token = client.credential.get_token("https://ai.azure.com/.default").token
            package = client.http.post(
                url + "/microsoft365/zip?api-version=v1",
                headers={"Authorization": f"Bearer {token}"}, json=REQUEST,
            )
            if not package.is_success:
                raise CloudError(f"Package generation HTTP {package.status_code}: {package.text[:2000]}", package.status_code)
            manifest = validate_package(package.content)
            (args.output_dir / "policy-advisor-teams.zip").write_bytes(package.content)
            (args.output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
            result.update(status="package_validated_not_published", app_id=manifest["id"])
        else:
            response = client.request("POST", url + "/microsoft365/publish?api-version=v1", body=REQUEST)
            (args.output_dir / "publish-response.json").write_text(json.dumps(response, indent=2))
            if not response.get("titleId"):
                raise ValueError("Publish response lacks titleId; inspect catalog before retrying.")
            result.update(status="published_client_installation_not_verified", response=response)
    except Exception as error:
        result.update(status="failed_inspect_state_before_retry", error=str(error))
        raise
    finally:
        (args.output_dir / f"{args.action}-result.json").write_text(json.dumps(result, indent=2))
        print(json.dumps(result))
        client.close()


if __name__ == "__main__":
    main()
