from tests.helpers import API, auth, host_with_experience, make_admin, register


async def test_chat_thread_flow(client):
    admin = await make_admin(client)
    host, provider, experience = await host_with_experience(client, admin)
    customer = auth((await register(client))["access_token"])

    thread = (await client.post(f"{API}/chats", json={"experience_id": experience["id"]}, headers=customer)).json()
    assert thread["name"] == "Selam Tours" and thread["service_name"] == experience["name"]
    again = (await client.post(f"{API}/chats", json={"provider_id": provider["id"], "experience_id": experience["id"]}, headers=customer)).json()
    assert again["id"] == thread["id"]

    t = f"{API}/chats/{thread['id']}"
    hello = (await client.post(f"{t}/messages", json={"text": "Where do we meet?"}, headers=customer)).json()
    assert hello["mine"] is True
    reply = (
        await client.post(f"{t}/messages", json={"text": "St. George at 9", "reply_to_id": hello["id"]}, headers=auth(host))
    ).json()
    assert reply["reply_to"]["preview"] == "Where do we meet?"

    inbox = (await client.get(f"{API}/chats", headers=customer)).json()
    assert inbox[0]["unread"] == 1 and inbox[0]["last_message"]["text"] == "St. George at 9"
    host_inbox = (await client.get(f"{API}/chats", headers=auth(host))).json()
    assert host_inbox[0]["name"].startswith("Abel") and host_inbox[0]["unread"] == 0

    await client.post(f"{t}/read", headers=customer)
    assert (await client.get(t, headers=customer)).json()["unread"] == 0

    r = await client.post(f"{API}/chats/messages/{reply['id']}/reactions", json={"emoji": "👍"}, headers=customer)
    assert r.json()["reactions"] == {"👍": 1} and r.json()["my_reaction"] == "👍"
    r = await client.post(f"{API}/chats/messages/{reply['id']}/reactions", json={"emoji": "👍"}, headers=customer)
    assert r.json()["reactions"] == {}

    assert (await client.patch(f"{API}/chats/messages/{reply['id']}", json={"text": "x"}, headers=customer)).status_code == 403
    r = await client.patch(f"{API}/chats/messages/{hello['id']}", json={"text": "Where exactly?"}, headers=customer)
    assert r.json()["edited"] is True

    r = await client.put(f"{t}/pin", json={"message_id": reply["id"]}, headers=customer)
    assert r.json()["pinned_message"]["id"] == reply["id"]

    stranger = auth((await register(client))["access_token"])
    assert (await client.get(f"{t}/messages", headers=stranger)).status_code == 404

    # Deleting hides it for the customer only.
    await client.delete(t, headers=customer)
    assert (await client.get(f"{API}/chats", headers=customer)).json() == []
    assert len((await client.get(f"{t}/messages", headers=auth(host))).json()) == 2
    # A new message from the host brings it back, with only the new message.
    await client.post(f"{t}/messages", json={"text": "See you tomorrow"}, headers=auth(host))
    inbox = (await client.get(f"{API}/chats", headers=customer)).json()
    assert len(inbox) == 1
    assert [m["text"] for m in (await client.get(f"{t}/messages", headers=customer)).json()] == ["See you tomorrow"]


async def test_admin_endpoints(client):
    admin = await make_admin(client)
    host, provider, experience = await host_with_experience(client, admin)
    customer = await register(client)

    stats = (await client.get(f"{API}/admin/stats", headers=auth(admin))).json()
    assert stats["providers_pending_verification"] >= 1
    assert (await client.get(f"{API}/admin/stats", headers=auth(host))).status_code == 403

    r = await client.patch(f"{API}/admin/providers/{provider['id']}", json={"verified": True}, headers=auth(admin))
    assert r.json()["verified"] is True
    r = await client.patch(f"{API}/admin/experiences/{experience['id']}", json={"featured": True}, headers=auth(admin))
    assert r.json()["featured"] is True
    featured = (await client.get(f"{API}/experiences", params={"featured": True})).json()
    assert experience["id"] in [e["id"] for e in featured["items"]]

    r = await client.post(
        f"{API}/admin/wallets/{customer['user']['id']}/adjust",
        json={"amount": 50, "direction": "credit", "title": "Goodwill"},
        headers=auth(admin),
    )
    assert r.json()["balance"] == 50.0

    r = await client.patch(f"{API}/admin/users/{customer['user']['id']}", json={"is_active": False}, headers=auth(admin))
    assert r.json()["is_active"] is False
    assert (await client.get(f"{API}/users/me", headers=auth(customer["access_token"]))).status_code == 403

    banner = (
        await client.post(f"{API}/banners", json={"image_url": "https://example.com/b.jpg"}, headers=auth(admin))
    ).json()
    await client.post(f"{API}/banners/{banner['id']}/click")
    banners = (await client.get(f"{API}/banners/all", headers=auth(admin))).json()
    assert next(b for b in banners if b["id"] == banner["id"])["click_count"] == 1
