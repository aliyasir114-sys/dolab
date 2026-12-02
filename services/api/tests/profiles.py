"""Writing the profile from the tests: read its version, then write with it (migration 0008)."""


def save_profile(client, headers, fields: dict) -> dict:
    version = client.get("/me/profile", headers=headers).json()["version"]
    saved = client.put("/me/profile", json={**fields, "base_version": version}, headers=headers)
    assert saved.status_code == 200, saved.text
    return saved.json()
