"""Changing an item from the tests: read its version, then PATCH with it (step D1)."""


def patch_item(client, item_id: str, fields: dict, headers: dict):
    """PATCH the item based on the version a GET returns now. For an item the caller cannot read
    (another user's), any well-formed version: the answer is 404 before the version is looked at."""
    read = client.get(f"/items/{item_id}", headers=headers)
    version = read.json()["version"] if read.status_code == 200 else "0.1"
    return client.patch(f"/items/{item_id}", json={**fields, "base_version": version}, headers=headers)
