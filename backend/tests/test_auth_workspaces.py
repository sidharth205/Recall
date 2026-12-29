def register(client, email):
    body = {"email": email, "password": "correct-horse"}
    response = client.post("/auth/register", json=body)
    assert response.status_code == 201
    return response.json()


def bearer(tokens):
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_auth_flow(client):
    tokens = register(client, "a@example.com")
    again = {"email": "A@example.com", "password": "correct-horse"}
    assert client.post("/auth/register", json=again).status_code == 409
    assert client.post("/auth/login", json=again).status_code == 200
    wrong = again | {"password": "wrong-password"}
    assert client.post("/auth/login", json=wrong).status_code == 401

    old = {"refresh_token": tokens["refresh_token"]}
    new = client.post("/auth/refresh", json=old).json()
    assert client.post("/auth/refresh", json=old).status_code == 401
    current = {"refresh_token": new["refresh_token"]}
    assert client.post("/auth/logout", json=current).status_code == 204
    assert client.post("/auth/refresh", json=current).status_code == 401


def test_workspaces_are_isolated(client):
    a = bearer(register(client, "a@example.com"))
    b = bearer(register(client, "b@example.com"))
    created = client.post("/workspaces", json={"name": "Academics"}, headers=a)
    url = f"/workspaces/{created.json()['id']}"

    assert client.get("/workspaces").status_code == 401
    assert client.get("/workspaces", headers=b).json() == []
    assert client.get(url, headers=b).status_code == 404
    assert client.patch(url, json={"name": "x"}, headers=b).status_code == 404
    assert client.delete(url, headers=b).status_code == 404
    assert client.patch(url, json={"name": "Study"}, headers=a).json()["name"] == "Study"
    assert client.delete(url, headers=a).status_code == 204
