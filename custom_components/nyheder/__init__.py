"""Nyheder integration: fetch catalog.json and expose play/refresh services."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.components import http
from aiohttp import web, BasicAuth
from homeassistant.helpers.network import get_url
from pathlib import Path
import asyncio

from .const import DOMAIN, DEFAULT_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    conf = config.get(DOMAIN, {}) if config else {}
    base_url = conf.get("base_url")
    username = conf.get("username")
    password = conf.get("password")
    if not base_url:
        _LOGGER.error("`base_url` not configured for nyheder integration")
        return False

    data: dict[str, Any] = {"base_url": base_url.rstrip("/"), "latest": None, "auth": {}}
    if username and password:
        data["auth"] = {"username": username, "password": password}
    hass.data[DOMAIN] = data

    session = aiohttp_client.async_get_clientsession(hass)

    async def async_fetch(now=None):
        try:
            url = f"{data['base_url']}/catalog.json"
            async with session.get(url, timeout=30) as resp:
                if resp.status == 200:
                    catalog = await resp.json()
                    entries = catalog.get("entries", [])
                    if entries:
                        data["latest"] = entries[0]
                        _LOGGER.debug("Nyheder: opdateret latest: %s", data["latest"].get("title"))
                else:
                    _LOGGER.warning("Nyheder: hentning fejlede med status %s", resp.status)
        except Exception as ex:  # keep running
            _LOGGER.exception("Nyheder: fejl ved hentning af katalog: %s", ex)

    # initial fetch
    await async_fetch()

    # periodic fetch every DEFAULT_SCAN_INTERVAL
    async_track_time_interval(hass, async_fetch, DEFAULT_SCAN_INTERVAL)

    async def async_play_latest(call: ServiceCall) -> None:
        target = call.data.get("entity_id")
        if not target:
            _LOGGER.error("nyheder.play_latest kræver en `entity_id` (media_player)")
            return
        latest = hass.data[DOMAIN].get("latest")
        if not latest:
            _LOGGER.error("nyheder.play_latest: ingen seneste artikel tilgængelig")
            return
        local = latest.get("localAudio")
        if not local:
            _LOGGER.error("nyheder.play_latest: ingen lokal lydfil fundet for seneste artikel")
            return
        # If credentials were configured, use the local proxy so media players don't need auth
        filename = Path(local).name
        if hass.data[DOMAIN].get("auth"):
            try:
                base = get_url(hass, prefer_external=True)
                url = f"{base}/api/nyheder/audio/{filename}"
            except Exception:
                url = f"/api/nyheder/audio/{filename}"
        else:
            url = f"{hass.data[DOMAIN]['base_url']}/{local.lstrip('/')}"
        # Fire media_player.play_media on the target device
        hass.async_create_task(
            hass.services.async_call(
                "media_player",
                "play_media",
                {
                    "entity_id": target,
                    "media_content_id": url,
                    "media_content_type": "music",
                },
            )
        )

    async def async_stream_latest_all(call: ServiceCall) -> None:
        """Stream the latest article audio to all media_player entities."""
        latest = hass.data[DOMAIN].get("latest")
        if not latest:
            _LOGGER.error("nyheder.stream_latest_all: ingen seneste artikel tilgængelig")
            return
        local = latest.get("localAudio")
        if not local:
            _LOGGER.error("nyheder.stream_latest_all: ingen lokal lydfil fundet for seneste artikel")
            return
        filename = Path(local).name
        if hass.data[DOMAIN].get("auth"):
            try:
                base = get_url(hass, prefer_external=True)
                url = f"{base}/api/nyheder/audio/{filename}"
            except Exception:
                url = f"/api/nyheder/audio/{filename}"
        else:
            url = f"{hass.data[DOMAIN]['base_url']}/{local.lstrip('/')}"
        players = [s.entity_id for s in hass.states.async_all() if s.domain == "media_player"]
        if not players:
            _LOGGER.warning("nyheder.stream_latest_all: ingen media_player enheder fundet")
            return
        _LOGGER.info("Nyheder: streamer seneste til %s enheder", len(players))
        tasks = []
        for entity_id in players:
            tasks.append(
                hass.services.async_call(
                    "media_player",
                    "play_media",
                    {
                        "entity_id": entity_id,
                        "media_content_id": url,
                        "media_content_type": "music",
                    },
                )
            )
        # Fire them concurrently and don't block the service call for long.
        try:
            await asyncio.gather(*tasks)
        except Exception:
            _LOGGER.exception("Fejl ved streaming til alle enheder")

    async def async_stream_url_all(call: ServiceCall) -> None:
        """Stream a provided URL to all media_player entities."""
        url = call.data.get("url")
        if not url:
            _LOGGER.error("nyheder.stream_url_all kræver `url`")
            return
        players = [s.entity_id for s in hass.states.async_all() if s.domain == "media_player"]
        if not players:
            _LOGGER.warning("nyheder.stream_url_all: ingen media_player enheder fundet")
            return
        _LOGGER.info("Nyheder: streamer url til %s enheder", len(players))
        tasks = []
        for entity_id in players:
            tasks.append(
                hass.services.async_call(
                    "media_player",
                    "play_media",
                    {
                        "entity_id": entity_id,
                        "media_content_id": url,
                        "media_content_type": "music",
                    },
                )
            )
        try:
            await asyncio.gather(*tasks)
        except Exception:
            _LOGGER.exception("Fejl ved streaming url til alle enheder")

    async def async_refresh(call: ServiceCall) -> None:
        await async_fetch()

    hass.services.async_register(DOMAIN, "play_latest", async_play_latest)
    hass.services.async_register(DOMAIN, "refresh", async_refresh)
    hass.services.async_register(DOMAIN, "stream_latest_all", async_stream_latest_all)
    hass.services.async_register(DOMAIN, "stream_url_all", async_stream_url_all)

    # --- Proxy view to stream authenticated audio through Home Assistant ---
    class NyhederAudioProxy(http.HomeAssistantView):
        url = "/api/nyheder/audio/{filename}"
        name = "api:nyheder:audio_proxy"
        requires_auth = False

        async def get(self, request, filename):
            hass = request.app["hass"]
            session = aiohttp_client.async_get_clientsession(hass)
            remote_base = hass.data[DOMAIN]["base_url"].rstrip("/")
            remote = f"{remote_base}/audio/{filename}"

            headers = {}
            # Forward Range header if present so clients can seek / resume
            if "Range" in request.headers:
                headers["Range"] = request.headers.get("Range")

            auth = None
            if hass.data[DOMAIN].get("auth"):
                a = hass.data[DOMAIN]["auth"]
                auth = BasicAuth(a.get("username"), a.get("password"))

            try:
                async with session.get(remote, headers=headers, auth=auth) as resp:
                    status = resp.status
                    content_type = resp.headers.get("Content-Type", "audio/mpeg")
                    stream_resp = web.StreamResponse(status=status, headers={
                        "Content-Type": content_type,
                    })
                    # Pass through relevant headers
                    for h in ("Content-Length", "Content-Range", "Accept-Ranges"):
                        if h in resp.headers:
                            stream_resp.headers[h] = resp.headers[h]

                    await stream_resp.prepare(request)
                    async for chunk in resp.content.iter_chunked(8192):
                        await stream_resp.write(chunk)
                    await stream_resp.write_eof()
                    return stream_resp
            except Exception:
                _LOGGER.exception("Nyheder: fejl ved proxying af lydfil %s", filename)
                raise web.HTTPInternalServerError()

    hass.http.register_view(NyhederAudioProxy())

    return True


async def async_setup_entry(hass: HomeAssistant, entry) -> bool:
    """Set up Nyheder from a config entry."""
    conf = entry.data
    # reuse YAML-style setup by passing a minimal config dict
    return await async_setup(hass, {DOMAIN: conf})


async def async_unload_entry(hass: HomeAssistant, entry) -> bool:
    """Unload config entry (no heavy cleanup implemented)."""
    # Not fully implemented: this integration currently does not track unloads.
    return True
