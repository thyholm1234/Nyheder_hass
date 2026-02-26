"""Sensor exposing the latest Nyheder entry."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType
from .const import DOMAIN


async def async_setup_platform(hass: HomeAssistant, config: ConfigType, add_entities, discovery_info=None):
    add_entities([NyhederLatestSensor(hass)])


class NyhederLatestSensor(SensorEntity):
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._state = None
        self._attrs = {}

    @property
    def name(self) -> str:
        return "Nyheder Seneste"

    @property
    def state(self):
        return self._state

    @property
    def extra_state_attributes(self):
        return self._attrs

    async def async_update(self):
        latest = self.hass.data.get(DOMAIN, {}).get("latest")
        if latest:
            self._state = latest.get("title")
            # expose useful attributes: url, pubDate, guid, localAudio
            self._attrs = {
                "title": latest.get("title"),
                "articleLink": latest.get("articleLink"),
                "pubDate": latest.get("pubDate"),
                "guid": latest.get("guid"),
                "localAudio": latest.get("localAudio"),
                "sourceAudioUrl": latest.get("sourceAudioUrl"),
            }
        else:
            self._state = None
            self._attrs = {}
