from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_invalid_website_url_is_rejected(client, auth_headers):
    resp = await client.post(
        "/api/projects",
        headers=auth_headers,
        json={"company_name": "Bad URL Co", "website": "not a url at all"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_bare_domain_website_is_normalized_and_accepted(client, auth_headers):
    resp = await client.post(
        "/api/projects",
        headers=auth_headers,
        json={"company_name": "Bare Domain Co", "website": "example.com"},
    )
    assert resp.status_code == 201
    assert resp.json()["website"] == "https://example.com"


@pytest.mark.asyncio
async def test_full_url_website_is_accepted_unchanged(client, auth_headers):
    resp = await client.post(
        "/api/projects",
        headers=auth_headers,
        json={"company_name": "Full URL Co", "website": "https://harbourhelp.example/about"},
    )
    assert resp.status_code == 201
    assert resp.json()["website"] == "https://harbourhelp.example/about"


@pytest.mark.asyncio
async def test_missing_company_name_is_rejected(client, auth_headers):
    resp = await client.post("/api/projects", headers=auth_headers, json={"company_name": ""})
    assert resp.status_code == 422
