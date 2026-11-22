"""Sensors for Immich Birthdays integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_AGE,
    ATTR_BIRTH_DATE,
    ATTR_DAYS_UNTIL,
    ATTR_IS_FAVORITE,
    ATTR_IS_NEXT,
    ATTR_IS_TODAY,
    ATTR_NEXT_AGE,
    ATTR_NEXT_BIRTHDAY,
    ATTR_PERSON_ID,
    ATTR_SAME_DAY_COUNT,
    ATTR_TODAY_BIRTHDAYS,
    ATTR_UPCOMING_BIRTHDAYS,
    DOMAIN,
)
from .coordinator import ImmichBirthdaysCoordinator, ImmichPerson

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Immich birthday sensors based on config entry."""
    coordinator: ImmichBirthdaysCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    entities: list[SensorEntity] = [
        ImmichNextBirthdaysSensor(coordinator, entry),
        ImmichNextBirthdayCountSensor(coordinator, entry),
    ]

    for person in coordinator.data:
        entities.append(ImmichPersonBirthdaySensor(coordinator, entry, person.id))

    # Add dynamic upcoming birthday sensors (ranks 1 to 10)
    for rank in range(1, 11):
        entities.append(ImmichUpcomingBirthdaySensor(coordinator, entry, rank))

    async_add_entities(entities)

    known_person_ids = {person.id for person in coordinator.data}

    def _async_check_new_people() -> None:
        new_entities: list[SensorEntity] = []
        for person in coordinator.data:
            if person.id not in known_person_ids:
                known_person_ids.add(person.id)
                new_entities.append(ImmichPersonBirthdaySensor(coordinator, entry, person.id))
        if new_entities:
            async_add_entities(new_entities)

    entry.async_on_unload(coordinator.async_add_listener(_async_check_new_people))


class ImmichPersonBirthdaySensor(CoordinatorEntity[ImmichBirthdaysCoordinator], SensorEntity):
    """Sensor for an individual person's birthday."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ImmichBirthdaysCoordinator,
        entry: ConfigEntry,
        person_id: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.person_id = person_id
        self._entry_id = entry.entry_id
        self._attr_unique_id = f"{entry.entry_id}_person_{person_id}"

    @property
    def _person(self) -> ImmichPerson | None:
        """Find the matching person data from coordinator."""
        for p in self.coordinator.data:
            if p.id == self.person_id:
                return p
        return None

    @property
    def name(self) -> str:
        """Return the name of the sensor."""
        person = self._person
        return f"{person.name} Birthday" if person else "Birthday"

    @property
    def native_value(self) -> str | None:
        """Return state of sensor (e.g. 'Today', 'Tomorrow', 'in 5 days')."""
        person = self._person
        if not person:
            return None

        if person.is_today:
            return "Today"
        if person.days_until == 1:
            return "in 1 day"
        return f"in {person.days_until} days"

    @property
    def entity_picture(self) -> str | None:
        """Return the person's face thumbnail URL as the entity picture."""
        person = self._person
        return person.thumbnail_url if person else None

    @property
    def icon(self) -> str:
        """Return icon depending on whether it is today."""
        person = self._person
        if person and person.is_today:
            return "mdi:party-popper"
        return "mdi:cake-variant"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return detailed birthday attributes."""
        person = self._person
        if not person:
            return {}

        return {
            ATTR_PERSON_ID: person.id,
            "name": person.name,
            ATTR_BIRTH_DATE: str(person.birth_date),
            ATTR_NEXT_BIRTHDAY: str(person.next_birthday),
            ATTR_DAYS_UNTIL: person.days_until,
            ATTR_AGE: person.current_age,
            ATTR_NEXT_AGE: person.turning_age,
            ATTR_IS_TODAY: person.is_today,
            ATTR_IS_FAVORITE: person.is_favorite,
        }


class ImmichNextBirthdaysSensor(CoordinatorEntity[ImmichBirthdaysCoordinator], SensorEntity):
    """Aggregate sensor reporting upcoming birthdays and celebrating today."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:calendar-heart"

    def __init__(
        self,
        coordinator: ImmichBirthdaysCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the aggregate sensor."""
        super().__init__(coordinator)
        self._attr_name = "Next Birthdays"
        self._attr_unique_id = f"{entry.entry_id}_next_birthdays"

    @property
    def native_value(self) -> str | None:
        """Return summary of who is next or who has birthday today."""
        if not self.coordinator.data:
            return "No birthdays"

        min_days = self.coordinator.data[0].days_until
        next_people = [p.name for p in self.coordinator.data if p.days_until == min_days]
        names = ", ".join(next_people)

        if min_days == 0:
            return f"{names} (Today! 🎉)"
        if min_days == 1:
            return f"{names} (in 1 day)"
        return f"{names} (in {min_days} days)"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return list of upcoming birthdays."""
        upcoming = []
        today = []
        next_group = []
        min_days = self.coordinator.data[0].days_until if self.coordinator.data else None

        for p in self.coordinator.data:
            info = {
                "name": p.name,
                "birth_date": str(p.birth_date),
                "next_birthday": str(p.next_birthday),
                "days_until": p.days_until,
                "age": p.current_age,
                "turning_age": p.turning_age,
                "is_today": p.is_today,
                "thumbnail_url": p.thumbnail_url,
            }
            upcoming.append(info)
            if p.is_today:
                today.append(info)
            if p.days_until == min_days:
                next_group.append(info)

        return {
            ATTR_TODAY_BIRTHDAYS: today,
            "next_birthdays": next_group,
            "next_birthday_count": len(next_group),
            ATTR_UPCOMING_BIRTHDAYS: upcoming,
            "total_birthdays": len(upcoming),
        }


class ImmichNextBirthdayCountSensor(CoordinatorEntity[ImmichBirthdaysCoordinator], SensorEntity):
    """Sensor reporting how many people share the next upcoming birthday date."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:account-group"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self,
        coordinator: ImmichBirthdaysCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the next birthday count sensor."""
        super().__init__(coordinator)
        self._attr_name = "Next Birthday Count"
        self._attr_unique_id = f"{entry.entry_id}_next_birthday_count"

    def _next_people(self) -> list[ImmichPerson]:
        """Return all people sharing the earliest upcoming birthday date."""
        if not self.coordinator.data:
            return []
        min_days = self.coordinator.data[0].days_until
        return [p for p in self.coordinator.data if p.days_until == min_days]

    @property
    def native_value(self) -> int:
        """Return count of people sharing the next upcoming birthday."""
        return len(self._next_people())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return details about the tied next birthday group."""
        people = self._next_people()
        if not people:
            return {"days_until": None, "is_today": False, "names": []}
        return {
            ATTR_DAYS_UNTIL: people[0].days_until,
            ATTR_IS_TODAY: people[0].is_today,
            "names": [p.name for p in people],
        }


class ImmichUpcomingBirthdaySensor(CoordinatorEntity[ImmichBirthdaysCoordinator], SensorEntity):
    """Sensor for an upcoming birthday slot by chronological rank (e.g. 1st next, 2nd next)."""

    _attr_has_entity_name = False

    def __init__(
        self,
        coordinator: ImmichBirthdaysCoordinator,
        entry: ConfigEntry,
        rank: int,
    ) -> None:
        """Initialize the upcoming birthday sensor."""
        super().__init__(coordinator)
        self.rank = rank
        self._entry_id = entry.entry_id
        self._attr_unique_id = f"{entry.entry_id}_upcoming_{rank}"
        self.entity_id = f"sensor.upcoming_birthday_{rank}"

    @property
    def _person(self) -> ImmichPerson | None:
        """Get person corresponding to this rank."""
        if self.coordinator.data and len(self.coordinator.data) >= self.rank:
            return self.coordinator.data[self.rank - 1]
        return None

    @property
    def name(self) -> str:
        """Return the person name as the friendly name, or fallback if none."""
        person = self._person
        return person.name if person else f"Upcoming Birthday {self.rank}"

    @property
    def native_value(self) -> str | None:
        """Return state of sensor (e.g. 'Today', 'in 1 day', 'in X days')."""
        person = self._person
        if not person:
            return "None"

        if person.is_today:
            return "Today"
        if person.days_until == 1:
            return "in 1 day"
        return f"in {person.days_until} days"

    @property
    def entity_picture(self) -> str | None:
        """Return the person's face thumbnail URL as the entity picture."""
        person = self._person
        return person.thumbnail_url if person else None

    @property
    def icon(self) -> str:
        """Return icon depending on whether it is today."""
        person = self._person
        if person and person.is_today:
            return "mdi:party-popper"
        return "mdi:cake-variant"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return detailed birthday attributes."""
        person = self._person
        if not person:
            return {"rank": self.rank}

        min_days = self.coordinator.data[0].days_until
        same_day_count = sum(
            1 for p in self.coordinator.data if p.days_until == person.days_until
        )

        return {
            "rank": self.rank,
            ATTR_PERSON_ID: person.id,
            "name": person.name,
            ATTR_BIRTH_DATE: str(person.birth_date),
            ATTR_NEXT_BIRTHDAY: str(person.next_birthday),
            ATTR_DAYS_UNTIL: person.days_until,
            ATTR_AGE: person.current_age,
            ATTR_NEXT_AGE: person.turning_age,
            ATTR_IS_TODAY: person.is_today,
            ATTR_IS_NEXT: person.days_until == min_days,
            ATTR_SAME_DAY_COUNT: same_day_count,
            ATTR_IS_FAVORITE: person.is_favorite,
            "entity_picture": person.thumbnail_url,
        }
