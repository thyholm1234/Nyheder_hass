"""Config flow for Nyheder integration."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN


class NyhederConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            # Basic validation: try to fetch catalog.json
            session = async_get_clientsession(self.hass)
            try:
                url = f"{user_input['base_url'].rstrip('/')}/catalog.json"
                async with session.get(url, timeout=10) as resp:
                    if resp.status != 200:
                        errors['base_url'] = 'cannot_connect'
            except Exception:
                errors['base_url'] = 'cannot_connect'

            if not errors:
                return self.async_create_entry(title="Nyheder", data=user_input)

        data_schema = vol.Schema(
            {
                vol.Required('base_url'): str,
                vol.Optional('username', default=''): str,
                vol.Optional('password', default=''): str,
            }
        )
        return self.async_show_form(step_id='user', data_schema=data_schema, errors=errors)
