from tests.helpers import API, auth, category, host_with_experience, make_admin, register


async def test_categories_are_admin_managed(client):
    admin = await make_admin(client)
    customer = await register(client)
    r = await client.post(f"{API}/categories", json={"name": "Nope"}, headers=auth(customer["access_token"]))
    assert r.status_code == 403
    cat = await category(client, admin, "Wellness Test")
    names = [c["name"] for c in (await client.get(f"{API}/categories")).json()]
    assert "Wellness Test" in names
    await client.delete(f"{API}/categories/{cat['id']}", headers=auth(admin))
    names = [c["name"] for c in (await client.get(f"{API}/categories")).json()]
    assert "Wellness Test" not in names


async def test_provider_experience_lifecycle_and_search(client):
    admin = await make_admin(client)
    host, provider, experience = await host_with_experience(client, admin, name="Entoto Sunrise Hike")
    assert experience["final_price"] == 1350.0
    assert experience["provider"]["name"] == "Selam Tours"

    me = (await client.get(f"{API}/users/me", headers=auth(host))).json()
    assert me["role"] == "provider" and me["provider_id"] == provider["id"]

    found = (await client.get(f"{API}/experiences", params={"q": "sunrise"})).json()
    assert [e["id"] for e in found["items"]] == [experience["id"]]

    # Another host cannot edit it.
    other_host, _, _ = await host_with_experience(client, admin)
    r = await client.patch(f"{API}/experiences/{experience['id']}", json={"price": 1}, headers=auth(other_host))
    assert r.status_code == 403

    r = await client.patch(f"{API}/experiences/{experience['id']}", json={"price": 2000}, headers=auth(host))
    assert r.json()["final_price"] == 1800.0

    # Wrong sub-category is rejected.
    r = await client.patch(f"{API}/experiences/{experience['id']}", json={"sub_category": "Pottery"}, headers=auth(host))
    assert r.status_code == 400

    # Hidden experiences disappear from search but the owner still sees them.
    await client.delete(f"{API}/experiences/{experience['id']}", headers=auth(host))
    found = (await client.get(f"{API}/experiences", params={"q": "sunrise"})).json()
    assert found["total"] == 0
    assert (await client.get(f"{API}/experiences/{experience['id']}")).status_code == 404
    assert (await client.get(f"{API}/experiences/{experience['id']}", headers=auth(host))).status_code == 200
    mine = (await client.get(f"{API}/providers/me/experiences", headers=auth(host))).json()
    assert mine["total"] == 1


async def test_favourites(client):
    admin = await make_admin(client)
    _, _, experience = await host_with_experience(client, admin)
    customer = auth((await register(client))["access_token"])
    assert (await client.put(f"{API}/users/me/favourites/{experience['id']}", headers=customer)).status_code == 204
    assert (await client.put(f"{API}/users/me/favourites/{experience['id']}", headers=customer)).status_code == 204
    favs = (await client.get(f"{API}/users/me/favourites", headers=customer)).json()
    assert [f["id"] for f in favs] == [experience["id"]] and favs[0]["is_favourite"] is True
    detail = (await client.get(f"{API}/experiences/{experience['id']}", headers=customer)).json()
    assert detail["is_favourite"] is True
    await client.delete(f"{API}/users/me/favourites/{experience['id']}", headers=customer)
    assert (await client.get(f"{API}/users/me/favourites", headers=customer)).json() == []
