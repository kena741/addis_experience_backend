from tests.helpers import API, auth, host_with_experience, make_admin, register, tomorrow


async def _customer_with_money(client, amount=5000):
    data = await register(client)
    h = auth(data["access_token"])
    r = await client.post(f"{API}/wallet/top-up", json={"amount": amount}, headers=h)
    assert r.status_code == 200 and r.json()["balance"] == amount
    return data, h


async def _book(client, h, experience, **extra):
    body = {
        "experience_id": experience["id"],
        "scheduled_date": tomorrow(),
        "time_slot": "09:00 AM",
        "address": "Bole Atlas",
        "quantity": 2,
    } | extra
    return await client.post(f"{API}/bookings", json=body, headers=h)


async def test_full_booking_flow_with_payout_and_review(client):
    admin = await make_admin(client)
    host, provider, experience = await host_with_experience(client, admin, prepay_percent=30)
    _, h = await _customer_with_money(client)

    r = await _book(client, h, experience)
    assert r.status_code == 201, r.text
    booking = r.json()
    assert booking["status"] == "pending"
    assert booking["subtotal"] == 2700.0 and booking["total"] == 2700.0
    assert booking["deposit_amount"] == 810.0
    otp = booking["start_otp"]
    assert otp and len(otp) == 4

    # Host sees the booking without the start code, and got a notification.
    host_view = (await client.get(f"{API}/providers/me/bookings", headers=auth(host))).json()["items"][0]
    assert host_view["id"] == booking["id"] and host_view["start_otp"] is None
    notes = (await client.get(f"{API}/notifications", headers=auth(host))).json()
    assert notes["unread"] == 1 and notes["items"][0]["title"] == "New booking request"

    # Deposit, then the rest.
    r = await client.post(f"{API}/bookings/{booking['id']}/pay", json={"option": "deposit"}, headers=h)
    assert r.json()["paid_amount"] == 810.0 and r.json()["remaining_amount"] == 1890.0
    r = await client.post(f"{API}/bookings/{booking['id']}/pay", json={"option": "deposit"}, headers=h)
    assert r.status_code == 409

    b = f"{API}/bookings/{booking['id']}"
    assert (await client.post(f"{b}/start", json={"otp": otp}, headers=auth(host))).status_code == 409  # not accepted
    assert (await client.post(f"{b}/accept", headers=auth(host))).json()["status"] == "accepted"
    assert (await client.post(f"{b}/start", json={"otp": "0000" if otp != "0000" else "1111"}, headers=auth(host))).status_code == 400
    assert (await client.post(f"{b}/start", json={"otp": otp}, headers=auth(host))).json()["status"] == "on_going"

    r = await client.post(f"{b}/pay", json={"option": "full"}, headers=h)
    assert r.json()["remaining_amount"] == 0.0
    wallet = (await client.get(f"{API}/wallet", headers=h)).json()
    assert wallet["balance"] == 2300.0

    r = await client.post(f"{b}/complete", headers=auth(host))
    assert r.json()["status"] == "completed"
    host_wallet = (await client.get(f"{API}/wallet", headers=auth(host))).json()
    assert host_wallet["balance"] == 2430.0  # 2700 minus 10% commission
    txns = (await client.get(f"{API}/wallet/transactions", headers=h)).json()
    assert [t["kind"] for t in txns["items"]] == ["booking_payment", "booking_payment", "top_up"]

    r = await client.post(f"{API}/reviews", json={"booking_id": booking["id"], "rating": 4, "comment": "Great"}, headers=h)
    assert r.status_code == 201 and r.json()["customer_name"].startswith("Abel ")
    r = await client.post(f"{API}/reviews", json={"booking_id": booking["id"], "rating": 5}, headers=h)
    assert r.status_code == 409
    detail = (await client.get(f"{API}/experiences/{experience['id']}")).json()
    assert detail["rating"] == 4.0 and detail["review_count"] == 1
    prov = (await client.get(f"{API}/providers/{provider['id']}")).json()
    assert prov["rating"] == 4.0 and prov["completed_jobs"] == 1


async def test_cancel_refunds_and_access_rules(client):
    admin = await make_admin(client)
    host, _, experience = await host_with_experience(client, admin)
    _, h = await _customer_with_money(client, 3000)
    booking = (await _book(client, h, experience)).json()

    stranger = auth((await register(client))["access_token"])
    assert (await client.get(f"{API}/bookings/{booking['id']}", headers=stranger)).status_code == 404
    assert (await client.post(f"{API}/bookings/{booking['id']}/pay", json={}, headers=stranger)).status_code == 404

    r = await client.post(f"{API}/bookings/{booking['id']}/pay", json={}, headers=h)
    assert r.status_code == 200 and r.json()["paid_amount"] == 2700.0
    r = await client.post(f"{API}/bookings/{booking['id']}/cancel", json={"reason": "Plans changed"}, headers=h)
    assert r.json()["status"] == "cancelled" and r.json()["cancelled_by"] == "customer"
    assert (await client.get(f"{API}/wallet", headers=h)).json()["balance"] == 3000.0
    assert (await client.post(f"{API}/bookings/{booking['id']}/accept", headers=auth(host))).status_code == 409


async def test_insufficient_balance_and_validation(client):
    admin = await make_admin(client)
    host, _, experience = await host_with_experience(client, admin)
    _, h = await _customer_with_money(client, 100)
    booking = (await _book(client, h, experience)).json()
    r = await client.post(f"{API}/bookings/{booking['id']}/pay", json={}, headers=h)
    assert r.status_code == 402
    assert (await client.get(f"{API}/wallet", headers=h)).json()["balance"] == 100.0

    assert (await _book(client, h, experience, time_slot="11:11 PM")).status_code == 400
    assert (await _book(client, h, experience, scheduled_date="2020-01-01")).status_code == 400
    assert (await _book(client, auth(host), experience)).status_code == 400  # own experience


async def test_coupons(client):
    admin = await make_admin(client)
    _, _, experience = await host_with_experience(client, admin)
    r = await client.post(
        f"{API}/coupons", json={"code": "addis10", "title": "10% off", "percent": 10, "max_uses": 5}, headers=auth(admin)
    )
    assert r.status_code == 201 and r.json()["code"] == "ADDIS10"

    _, h = await _customer_with_money(client)
    quote = (
        await client.post(
            f"{API}/coupons/validate", json={"code": "Addis10", "experience_id": experience["id"], "quantity": 2}, headers=h
        )
    ).json()
    assert quote["discount"] == 270.0 and quote["total"] == 2430.0

    booking = (await _book(client, h, experience, coupon_code="ADDIS10")).json()
    assert booking["coupon_discount"] == 270.0 and booking["total"] == 2430.0
    r = await _book(client, h, experience, coupon_code="ADDIS10")
    assert r.status_code == 400  # once per customer

    await client.post(f"{API}/bookings/{booking['id']}/cancel", json={}, headers=h)
    r = await _book(client, h, experience, coupon_code="ADDIS10")
    assert r.status_code == 201  # cancelling gives the use back

    all_coupons = (await client.get(f"{API}/coupons/all", headers=auth(admin))).json()
    assert next(c for c in all_coupons if c["code"] == "ADDIS10")["used_count"] == 1
