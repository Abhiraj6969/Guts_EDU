"""Read bearer credentials from environment or generate a local single-user token."""

import json
import os
import secrets
import tempfile
from pathlib import Path


def credentials():
    supplied = os.environ.get("GUTS_API_ACCOUNTS")
    if supplied is not None:
        accounts = json.loads(supplied)
        if (
            not isinstance(accounts, dict)
            or any(
                not isinstance(value, str) or not value.strip() or not name.strip()
                for name, value in accounts.items()
            )
            or len(set(accounts.values())) != len(accounts)
        ):
            raise ValueError("Configure one unique nonempty bearer token per student.")
        return accounts
    folder = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "GUTS_EDU"
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / "api-token"
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=folder, mode="w", delete=False, encoding="ascii") as temp:
            temp.write(secrets.token_urlsafe(32))
        try:
            os.link(temp.name, path)
        except FileExistsError:
            pass
        finally:
            os.unlink(temp.name)
    return {"local": path.read_text(encoding="ascii").strip()}
