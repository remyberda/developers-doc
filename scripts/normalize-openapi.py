#!/usr/bin/env python3
"""Normalise the Weglot OpenAPI spec for a clean Mintlify API reference.

Deterministic and idempotent: run on every sync so the result survives spec
updates. It does three things, and leaves everything else untouched:

  1. Renames tags to readable display names (sidebar section headers).
  2. Gives each operation a short `x-mint.metadata.sidebarTitle` so the
     sidebar reads as short verb-noun labels instead of full sentences.
  3. Strips the trailing period from operation summaries (page titles).

New endpoints that are not in the maps still work: their tag passes through
unchanged and their sidebar label falls back to the (de-periodised) summary.

Usage: python3 scripts/normalize-openapi.py api-reference/openapi.json
"""
import json
import sys

# Tag -> sidebar section header.
TAG_NAMES = {
    "OAuth 2.0": "OAuth 2.0",
    "User": "User",
    "Workspace": "Workspaces",
    "Project": "Projects",
    "ProjectSetting": "Project settings",
    "TranslationSource": "Translation",
    "TranslationTarget": "Translations",
    "SlugTranslation": "Slug translations",
    "Page": "Pages",
    "Language": "Languages",
    "LanguageModel": "Language models",
    "LanguageModelTone": "Language model tones",
    "LanguagePair": "Language pairs",
    "Deployment": "Deployments",
    "WebhookSubscription": "Webhooks",
    "WebhookSubscriptionSecret": "Webhook secrets",
}

# "METHOD path" -> short sidebar label.
SIDEBAR_TITLES = {
    "GET /public/deployments": "List deployments",
    "GET /public/languages": "List languages",
    "GET /projects/{projectUuid}/language-models": "Get language model",
    "PATCH /language-models/{uuid}": "Update language model",
    "PATCH /language-model-tones/{uuid}": "Update tone",
    "GET /projects/{projectUuid}/language-pairs": "List language pairs",
    "GET /oauth/authorize": "Authorize",
    "POST /oauth/token": "Get token",
    "GET /projects/{projectUuid}/pages": "List pages",
    "GET /workspaces/{workspaceUuid}/projects": "List projects",
    "GET /projects/settings": "Get settings",
    "PATCH /projects/settings": "Update settings",
    "GET /slug-translations/per-language": "Slug per language",
    "GET /slug-translations/per-slug": "Slug per source",
    "POST /translate": "Translate content",
    "GET /projects/{projectUuid}/translation-targets": "List translations",
    "PATCH /translation-targets/{uuid}": "Update translation",
    "GET /users/me/memberships": "List memberships",
    "DELETE /projects/webhooks/{id}": "Delete webhook",
    "GET /projects/webhooks": "List webhooks",
    "GET /projects/webhooks/{id}": "Get webhook",
    "PATCH /projects/webhooks/{id}": "Update webhook",
    "POST /projects/webhooks": "Create webhook",
    "GET /projects/webhooks/{id}/secret": "Get signing secret",
    "GET /workspaces/current": "Get current workspace",
    "GET /workspaces/{uuid}": "Get workspace",
    "GET /workspaces/{uuid}/reach": "Get reach",
    "GET /workspaces/{uuid}/usage": "Get usage",
    "GET /workspaces/{uuid}/wordcount": "Get word count",
}

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head", "trace"}


def normalise(spec: dict) -> dict:
    # 1. Rename the tags listed at the top level.
    for tag in spec.get("tags", []):
        if tag.get("name") in TAG_NAMES:
            tag["name"] = TAG_NAMES[tag["name"]]

    # 2 & 3. Walk operations.
    for path, methods in spec.get("paths", {}).items():
        for method, op in methods.items():
            if method.lower() not in HTTP_METHODS or not isinstance(op, dict):
                continue

            # Rename the tags the operation references.
            if "tags" in op:
                op["tags"] = [TAG_NAMES.get(t, t) for t in op["tags"]]

            # De-periodise the summary (page title).
            summary = op.get("summary")
            if isinstance(summary, str):
                op["summary"] = summary.strip().rstrip(".").strip()

            # Short sidebar label.
            label = SIDEBAR_TITLES.get(f"{method.upper()} {path}")
            if label:
                op.setdefault("x-mint", {}).setdefault("metadata", {})["sidebarTitle"] = label

    return spec


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: normalize-openapi.py <spec.json>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(normalise(spec), f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"normalised {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
