"""The Immich Birthdays integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall

from .const import (
    CONF_API_KEY,
    CONF_HOST,
    CONF_SSL_VERIFY,
    DOMAIN,
    SERVICE_SEND_TEST_NOTIFICATION,
)
from .coordinator import ImmichBirthdaysCoordinator
from .notifications import (
    async_send_test_notification,
    async_setup_daily_notifications,
)
from .view import ImmichThumbnailView

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.CALENDAR]
VIEW_REGISTERED_KEY = f"{DOMAIN}_view_registered"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Immich Birthdays from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    host = entry.options.get(CONF_HOST, entry.data.get(CONF_HOST))
    api_key = entry.options.get(CONF_API_KEY, entry.data.get(CONF_API_KEY))
    ssl_verify = entry.options.get(CONF_SSL_VERIFY, entry.data.get(CONF_SSL_VERIFY, True))

    coordinator = ImmichBirthdaysCoordinator(
        hass=hass,
        host=host,
        api_key=api_key,
        ssl_verify=ssl_verify,
    )

    await coordinator.async_config_entry_first_refresh()

    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
    }

    # Register the thumbnail HTTP proxy view once
    if not hass.data[DOMAIN].get(VIEW_REGISTERED_KEY):
        hass.http.register_view(ImmichThumbnailView(hass))
        hass.data[DOMAIN][VIEW_REGISTERED_KEY] = True

    # Register daily birthday notification schedule if enabled
    unsub_notifications = async_setup_daily_notifications(hass, entry, coordinator)
    if unsub_notifications is not None:
        entry.async_on_unload(unsub_notifications)

    # Register test notification service once
    if not hass.services.has_service(DOMAIN, SERVICE_SEND_TEST_NOTIFICATION):

        async def _handle_send_test_notification(_call: ServiceCall) -> None:
            await async_send_test_notification(hass)

        hass.services.async_register(
            DOMAIN,
            SERVICE_SEND_TEST_NOTIFICATION,
            _handle_send_test_notification,
        )

    # Register update listener to reload when options are changed
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        has_active_entries = any(
            isinstance(value, dict) and "coordinator" in value
            for value in hass.data.get(DOMAIN, {}).values()
        )
        if not has_active_entries and hass.services.has_service(
            DOMAIN, SERVICE_SEND_TEST_NOTIFICATION
        ):
            hass.services.async_remove(DOMAIN, SERVICE_SEND_TEST_NOTIFICATION)

    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)
