"""Convert the Postman collection and environments into an Insomnia v4 export.

Usage: uv run python scripts/gen_insomnia.py  (run after scripts/gen_postman.py)
Reads postman/collections/nirede.postman_collection.json and
postman/environments/*.postman_environment.json. Writes insomnia/nirede.insomnia.json
(workspace, base environment, all sub-environments, requests) and one
insomnia/environments/<name>.insomnia.json per Postman environment.
"""

import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
COLLECTION = ROOT / "postman/collections/nirede.postman_collection.json"
POSTMAN_ENVIRONMENTS = ROOT / "postman/environments"
OUT = ROOT / "insomnia/nirede.insomnia.json"
OUT_ENVIRONMENTS = ROOT / "insomnia/environments"

# Fixed ids: Insomnia matches re-imports by _id, and regenerating must not churn the diff.
WORKSPACE_ID = "wrk_nirede"
BASE_ENV_ID = "env_nirede_base"
# Placeholder the Insomnia importer replaces with the target workspace's base environment.
IMPORT_BASE_ENV = "__BASE_ENVIRONMENT_ID__"

INSOMNIA_NOTE = """
**Insomnia**
- Переменные коллекции лежат в Base Environment; `baseUrl` и `phone` задаёт
  выбранное окружение (`Nirede local` / `Nirede server`).
- After-response скрипты сохраняют токены и id в Base Environment.
"""


def _id(prefix: str, *parts: str) -> str:
    return f"{prefix}_{hashlib.md5('/'.join(parts).encode()).hexdigest()[:16]}"


def _template(text: str) -> str:
    """Postman `{{var}}` -> Insomnia `{{ _.var }}`."""
    return re.sub(r"\{\{\s*([\w.-]+)\s*\}\}", r"{{ _.\1 }}", text)


def _script(item: dict) -> str:
    lines = [
        line
        for event in item.get("event", [])
        if event["listen"] == "test"
        for line in event["script"]["exec"]
    ]
    return "\n".join(lines).replace("pm.", "insomnia.")


def _auth(auth: dict | None) -> dict:
    if auth is None:
        return {}  # inherit from parent folder
    if auth["type"] == "bearer":
        token = next(b["value"] for b in auth["bearer"] if b["key"] == "token")
        return {"type": "bearer", "token": _template(token), "prefix": ""}
    return {"type": "none"}


def _url(url: dict) -> str:
    raw = url["raw"].split("?")[0]
    for var in url.get("variable", []):
        raw = raw.replace(f":{var['key']}", var["value"])
    return _template(raw)


def _body(body: dict | None) -> dict:
    if not body:
        return {}
    if body["mode"] == "formdata":
        return {
            "mimeType": "multipart/form-data",
            "params": [
                {"name": p["key"], "type": "file", "fileName": ""}
                if p.get("type") == "file"
                else {"name": p["key"], "value": _template(p.get("value", ""))}
                for p in body["formdata"]
            ],
        }
    return {"mimeType": "application/json", "text": _template(body["raw"])}


def _request(item: dict, parent_id: str, sort: int, auth: dict | None = None) -> dict:
    request = item["request"]
    return {
        "_id": _id("req", item["name"]),
        "_type": "request",
        "parentId": parent_id,
        "name": item["name"],
        "description": request.get("description", ""),
        "method": request["method"],
        "url": _url(request["url"]),
        "parameters": [
            {
                "name": q["key"],
                "value": _template(q.get("value", "")),
                "disabled": q.get("disabled", False),
                "description": q.get("description", ""),
            }
            for q in request["url"].get("query", [])
        ],
        "headers": [
            {"name": h["key"], "value": _template(h["value"])} for h in request.get("header", [])
        ],
        "body": _body(request.get("body")),
        "authentication": _auth(auth or request.get("auth")),
        "afterResponseScript": _script(item),
        "metaSortKey": sort,
    }


def _environment(env: dict, parent_id: str, sort: int) -> dict:
    data = {v["key"]: v["value"] for v in env["values"] if v.get("enabled", True)}
    return {
        "_id": _id("env", env["id"]),
        "_type": "environment",
        "parentId": parent_id,
        "name": env["name"],
        "data": data,
        "dataPropertyOrder": {"&": list(data)},
        "isPrivate": False,
        "metaSortKey": sort,
    }


def _export(resources: list[dict]) -> dict:
    return {
        "_type": "export",
        "__export_format": 4,
        "__export_source": "nirede.gen_insomnia",
        "resources": resources,
    }


def build() -> tuple[dict, dict[str, dict]]:
    collection = json.loads(COLLECTION.read_text())
    postman_envs = [
        json.loads(p.read_text())
        for p in sorted(POSTMAN_ENVIRONMENTS.glob("*.postman_environment.json"))
    ]
    variables = {v["key"]: v["value"] for v in collection["variable"]}
    resources: list[dict[str, Any]] = [
        {
            "_id": WORKSPACE_ID,
            "_type": "workspace",
            "parentId": None,
            "name": collection["info"]["name"],
            "description": _template(collection["info"]["description"]) + INSOMNIA_NOTE,
            "scope": "collection",
        },
        {
            "_id": BASE_ENV_ID,
            "_type": "environment",
            "parentId": WORKSPACE_ID,
            "name": "Base Environment",
            "data": variables,
            "dataPropertyOrder": {"&": list(variables)},
            "isPrivate": False,
            "metaSortKey": 0,
        },
    ]
    resources += [_environment(env, BASE_ENV_ID, i) for i, env in enumerate(postman_envs)]

    for i, item in enumerate(collection["item"]):
        sort = (i + 1) * 100
        if "item" not in item:
            # Top-level requests (Health) need no token.
            resources.append(_request(item, WORKSPACE_ID, sort, auth={"type": "noauth"}))
            continue
        folder_id = _id("fld", item["name"])
        resources.append(
            {
                "_id": folder_id,
                "_type": "request_group",
                "parentId": WORKSPACE_ID,
                "name": item["name"],
                "description": item.get("description", ""),
                "authentication": _auth(item.get("auth")),
                "environment": {},
                "metaSortKey": sort,
            }
        )
        resources += [_request(r, folder_id, j) for j, r in enumerate(item["item"])]

    environments = {
        env["name"].lower().replace(" ", "-"): _export([_environment(env, IMPORT_BASE_ENV, i)])
        for i, env in enumerate(postman_envs)
    }
    return _export(resources), environments


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def main() -> None:
    export, environments = build()
    _write(OUT, export)
    for name, env in environments.items():
        _write(OUT_ENVIRONMENTS / f"{name}.insomnia.json", env)
    count = sum(r["_type"] == "request" for r in export["resources"])
    print(f"{OUT.relative_to(ROOT)}: {count} requests, {len(environments)} environments")


if __name__ == "__main__":
    main()
