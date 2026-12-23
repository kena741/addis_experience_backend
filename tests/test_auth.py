from tests.helpers import API, auth, register


async def test_register_login_refresh_and_me(client):
    data = await register(client, email="Abel@Example.com", phone="+251 911 000 111")
    assert data["user"]["email"] == "abel@example.com"
    assert data["user"]["phone"] == "+251911000111"
    assert data["user"]["role"] == "customer"

    for identifier in ("abel@example.com", "0911000111", "911000111"):
        r = await client.post(f"{API}/users/login", json={"identifier": identifier, "password": "secret123"})
        assert r.status_code == 200, (identifier, r.text)

    r = await client.post(f"{API}/users/login", json={"identifier": "abel@example.com", "password": "wrong"})
    assert r.status_code == 401

    r = await client.post(f"{API}/users/refresh", json={"refresh_token": data["refresh_token"]})
    assert r.status_code == 200
    # An access token is not accepted as a refresh token.
    r = await client.post(f"{API}/users/refresh", json={"refresh_token": data["access_token"]})
    assert r.status_code == 401

    r = await client.get(f"{API}/users/me", headers=auth(data["access_token"]))
    assert r.status_code == 200 and r.json()["full_name"].startswith("Abel")
    assert (await client.get(f"{API}/users/me")).status_code == 401


async def test_duplicate_and_validation(client):
    await register(client, email="dup@example.com", phone="0922000001")
    r = await client.post(
        f"{API}/users/register",
        json={"first_name": "A", "last_name": "B", "email": "DUP@example.com", "password": "secret123"},
    )
    assert r.status_code == 409
    r = await client.post(
        f"{API}/users/register", json={"first_name": "A", "last_name": "B", "phone": "12345", "password": "secret123"}
    )
    assert r.status_code == 400
    r = await client.post(f"{API}/users/register", json={"first_name": "A", "last_name": "B", "password": "secret123"})
    assert r.status_code == 422


async def test_profile_password_and_addresses(client):
    data = await register(client)
    h = auth(data["access_token"])
    r = await client.patch(f"{API}/users/me", json={"first_name": "Abebe", "language_code": "am"}, headers=h)
    assert r.json()["first_name"] == "Abebe" and r.json()["language_code"] == "am"

    r = await client.post(
        f"{API}/users/me/password", json={"current_password": "secret123", "new_password": "newsecret1"}, headers=h
    )
    assert r.status_code == 204
    r = await client.post(f"{API}/users/login", json={"identifier": data["user"]["email"], "password": "newsecret1"})
    assert r.status_code == 200

    home = (await client.post(f"{API}/users/me/addresses", json={"label": "Home", "line": "Bole"}, headers=h)).json()
    assert home["is_default"] is True
    hotel = (
        await client.post(
            f"{API}/users/me/addresses", json={"label": "Hotel", "line": "Sheraton", "is_default": True}, headers=h
        )
    ).json()
    listed = (await client.get(f"{API}/users/me/addresses", headers=h)).json()
    assert [a["label"] for a in listed if a["is_default"]] == ["Hotel"]
    assert (await client.delete(f"{API}/users/me/addresses/{hotel['id']}", headers=h)).status_code == 204
    listed = (await client.get(f"{API}/users/me/addresses", headers=h)).json()
    assert listed[0]["id"] == home["id"] and listed[0]["is_default"] is True

    other = await register(client)
    r = await client.delete(f"{API}/users/me/addresses/{home['id']}", headers=auth(other["access_token"]))
    assert r.status_code == 403
