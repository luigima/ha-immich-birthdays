"""Daily birthday notifications for Immich Birthdays."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, time
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_change
import homeassistant.util.dt as dt_util

from .const import (
    CONF_NOTIFY_ENABLED,
    CONF_NOTIFY_TIME,
    DEFAULT_NOTIFY_ENABLED,
    DEFAULT_NOTIFY_TIME,
    DOMAIN,
)
from .coordinator import ImmichBirthdaysCoordinator, ImmichPerson, _get_next_birthday

_LOGGER = logging.getLogger(__name__)

MOBILE_APP_SERVICE_PREFIX = "mobile_app_"


def parse_notify_time(time_value: str | time | None) -> tuple[int, int, int]:
    """Parse a configured notification time into (hour, minute, second)."""
    if isinstance(time_value, time):
        return time_value.hour, time_value.minute, time_value.second

    if isinstance(time_value, str):
        parts = time_value.strip().split(":")
        if len(parts) in (2, 3):
            try:
                hour = int(parts[0])
                minute = int(parts[1])
                second = int(parts[2]) if len(parts) == 3 else 0
                if 0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59:
                    return hour, minute, second
            except ValueError:
                pass

    if time_value is not None:
        _LOGGER.warning(
            "Invalid notification time '%s'; falling back to %s",
            time_value,
            DEFAULT_NOTIFY_TIME,
        )
    return 9, 0, 0


def get_mobile_app_notify_services(hass: HomeAssistant) -> list[str]:
    """Return all installed Companion App notify services across all users."""
    notify_services = hass.services.async_services().get("notify", {})
    return sorted(
        service_name
        for service_name in notify_services
        if service_name.startswith(MOBILE_APP_SERVICE_PREFIX)
    )


def _is_german(language: str | None) -> bool:
    """Return True if the Home Assistant UI language is German."""
    return bool(language and language.lower().startswith("de"))


def format_birthday_notification(
    language: str | None,
    person: ImmichPerson,
    turning_age: int,
    *,
    is_test: bool = False,
) -> tuple[str, str]:
    """Build localized (title, message) for a birthday notification."""
    if _is_german(language):
        title = f"🎂 {person.name} hat heute Geburtstag!"
        if turning_age > 0:
            year_word = "Jahr" if turning_age == 1 else "Jahre"
            message = f"{person.name} wird heute {turning_age} {year_word} alt."
        else:
            message = f"Alles Gute zum Geburtstag, {person.name}!"
    else:
        title = f"🎂 Happy Birthday, {person.name}!"
        if turning_age > 0:
            message = f"{person.name} turns {turning_age} today."
        else:
            message = f"Wish {person.name} a wonderful birthday!"

    if is_test:
        message = f"{message} (Test)"

    return title, message


def format_fallback_test_notification(language: str | None) -> tuple[str, str]:
    """Build localized (title, message) when testing with no people loaded."""
    if _is_german(language):
        return (
            "🎂 Immich Geburtstage (Test)",
            "Dies ist eine Test-Benachrichtigung.",
        )
    return (
        "🎂 Immich Birthdays (Test)",
        "This is a test notification.",
    )


async def async_send_person_notification(
    hass: HomeAssistant,
    person: ImmichPerson,
    turning_age: int,
    targets: list[str],
    *,
    is_test: bool = False,
) -> int:
    """Send a single person's birthday notification with face thumbnail to all targets."""
    title, message = format_birthday_notification(
        hass.config.language,
        person,
        turning_age,
        is_test=is_test,
    )
    image_url = f"{person.thumbnail_url}.jpg"
    tag = f"immich_birthday_{person.id}_test" if is_test else f"immich_birthday_{person.id}"

    payload: dict[str, Any] = {
        "title": title,
        "message": message,
        "data": {
            "image": image_url,
            "tag": tag,
            "group": "immich_birthdays",
        },
    }

    delivered = 0
    for service_name in targets:
        try:
            await hass.services.async_call(
                "notify",
                service_name,
                payload,
                blocking=True,
            )
            delivered += 1
        except Exception as err:  # pylint: disable=broad-except
            _LOGGER.warning(
                "Failed to send birthday notification for %s via notify.%s: %s",
                person.name,
                service_name,
                err,
            )

    return delivered


async def async_notify_todays_birthdays(
    hass: HomeAssistant,
    coordinator: ImmichBirthdaysCoordinator,
) -> int:
    """Refresh birthdays and send one notification per birthday person to all mobile apps."""
    await coordinator.async_refresh()

    if not coordinator.data:
        return 0

    today = dt_util.now().date()
    todays_people: list[tuple[ImmichPerson, int]] = []
    for person in coordinator.data:
        _, days_until, turning_age = _get_next_birthday(person.birth_date, today)
        if days_until == 0:
            todays_people.append((person, turning_age))

    if not todays_people:
        _LOGGER.debug("No Immich birthdays today (%s); skipping notifications", today)
        return 0

    targets = get_mobile_app_notify_services(hass)
    if not targets:
        _LOGGER.debug(
            "No mobile_app notify services installed; skipping birthday notifications"
        )
        return 0

    notified_people = 0
    for person, turning_age in todays_people:
        delivered = await async_send_person_notification(
            hass,
            person,
            turning_age,
            targets,
        )
        if delivered > 0:
            notified_people += 1

    return notified_people


async def async_send_test_notification(hass: HomeAssistant) -> int:
    """Send a test birthday notification to all installed Companion Apps."""
    targets = get_mobile_app_notify_services(hass)
    if not targets:
        _LOGGER.warning(
            "No mobile_app notify services found; cannot send test birthday notification"
        )
        return 0

    sample_person: ImmichPerson | None = None
    for entry_data in hass.data.get(DOMAIN, {}).values():
        if isinstance(entry_data, dict) and "coordinator" in entry_data:
            coordinator: ImmichBirthdaysCoordinator = entry_data["coordinator"]
            if coordinator.data:
                sample_person = coordinator.data[0]
                break

    if sample_person is not None:
        return await async_send_person_notification(
            hass,
            sample_person,
            sample_person.turning_age,
            targets,
            is_test=True,
        )

    title, message = format_fallback_test_notification(hass.config.language)
    payload: dict[str, Any] = {
        "title": title,
        "message": message,
        "data": {
            "tag": "immich_birthday_test",
            "group": "immich_birthdays",
        },
    }

    delivered = 0
    for service_name in targets:
        try:
            await hass.services.async_call(
                "notify",
                service_name,
                payload,
                blocking=True,
            )
            delivered += 1
        except Exception as err:  # pylint: disable=broad-except
            _LOGGER.warning(
                "Failed to send test birthday notification via notify.%s: %s",
                service_name,
                err,
            )

    return delivered


def async_setup_daily_notifications(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: ImmichBirthdaysCoordinator,
) -> Callable[[], None] | None:
    """Register the daily notification schedule if enabled in options."""
    notify_enabled = entry.options.get(
        CONF_NOTIFY_ENABLED,
        entry.data.get(CONF_NOTIFY_ENABLED, DEFAULT_NOTIFY_ENABLED),
    )
    if not notify_enabled:
        return None

    notify_time = entry.options.get(
        CONF_NOTIFY_TIME,
        entry.data.get(CONF_NOTIFY_TIME, DEFAULT_NOTIFY_TIME),
    )
    hour, minute, second = parse_notify_time(notify_time)

    async def _handle_scheduled_notification(_now: datetime) -> None:
        await async_notify_todays_birthdays(hass, coordinator)

    _LOGGER.info(
        "Scheduled daily Immich birthday notifications at %02d:%02d:%02d",
        hour,
        minute,
        second,
    )
    return async_track_time_change(
        hass,
        _handle_scheduled_notification,
        hour=hour,
        minute=minute,
        second=second,
    )
