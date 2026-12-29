"""Sensors of Parcels: parcel counts, the next delivery, the soonest pickup
deadline, the returns waiting, the AI queue and mailbox syncs, and the
community cards' lists (see :mod:`.contract`), off until turned on.

None of them shows item names, PINs or estimates (see :mod:`.estimates`). The
next delivery and the pickup deadline leave private parcels out; the other
lists show them without what they are. The cards' lists leave them out, and
show item names only with the option that shows them on the lock screen.

The counts count deliveries: an order that rides along today with a
carrier's package that may hold it counts with that package, which says how
many orders it may hold (see :mod:`.riding`). It isn't arriving today once
its package came, but it stays in transit, as its own status says, so that
no order is in no count. Worked out on what everyone may see: a private
parcel counts on its own.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import contract, summary
from .const import (
    CONF_ENTRY_TYPE,
    CONF_ITEM_NAMES,
    ENTRY_TYPE_MAILBOX,
    SIGNAL_AI_UPDATED,
    ParcelStatus,
)
from .coordinator import MailboxCoordinator
from .customer_returns import linked_parcels, order_index
from .engine import MailboxRuntime, ParcelsEngine
from .entity import ParcelsEntity, mailbox_device_info
from .models import Parcel, ReturnEntry, time_to_str
from .riding import NO_RIDES, Rides, day_rides, shared

PARALLEL_UPDATES = 0


@dataclass(frozen=True, slots=True)
class Counted:
    """The deliveries a sensor counts, the orders riding along today, and
    those of them out for delivery."""

    parcels: list[Parcel]
    rides: Rides = NO_RIDES
    out: frozenset[str] = frozenset()
    came: frozenset[str] = frozenset()


@dataclass(frozen=True, kw_only=True)
class ParcelCountDescription(SensorEntityDescription):
    """A sensor that counts the deliveries matching a rule."""

    parcels: Callable[[ParcelsEngine], Counted]


def _deliveries(
    engine: ParcelsEngine,
    rule: Callable[..., bool],
    *args: Any,
    with_package: bool = False,
) -> Counted:
    """Return the parcels matching a rule, but the orders riding along today.

    With ``with_package``, an order folds only into a package the rule
    matches too: one still on its way after its package came counts in
    transit, as its own status says, so that no order is in no count.
    """
    visible = engine.visible_parcels()
    rides = day_rides(engine.data, shared(visible), summary.today())
    parcels = engine.data.parcels
    matched = summary.count(visible, rule, *args)
    ids = {parcel.id for parcel in matched}
    return Counted(
        [
            parcel
            for parcel in matched
            if not (
                (packages := rides.with_(parcel.id))
                and (not with_package or any(pid in ids for pid in packages))
            )
        ],
        rides,
        frozenset(
            order_id
            for order_id in rides.packages
            if parcels[order_id].state.status is ParcelStatus.OUT_FOR_DELIVERY
        ),
        frozenset(
            order_id
            for order_id in rides.packages
            if parcels[order_id].state.status is ParcelStatus.DELIVERED
        ),
    )


def _today_rule(rule: Callable[..., bool]) -> Callable[[ParcelsEngine], Counted]:
    def parcels(engine: ParcelsEngine) -> Counted:
        return _deliveries(engine, rule, summary.today())

    return parcels


def _rule(rule: Callable[..., bool]) -> Callable[[ParcelsEngine], Counted]:
    def parcels(engine: ParcelsEngine) -> Counted:
        return _deliveries(engine, rule, with_package=True)

    return parcels


COUNT_SENSORS: tuple[ParcelCountDescription, ...] = (
    ParcelCountDescription(
        key="arriving_today",
        translation_key="arriving_today",
        state_class=SensorStateClass.MEASUREMENT,
        parcels=_today_rule(summary.arriving_today),
    ),
    ParcelCountDescription(
        key="in_transit",
        translation_key="in_transit",
        state_class=SensorStateClass.MEASUREMENT,
        parcels=_rule(summary.in_transit),
    ),
    ParcelCountDescription(
        key="ready_for_pickup",
        translation_key="ready_for_pickup",
        state_class=SensorStateClass.MEASUREMENT,
        parcels=_rule(summary.ready_for_pickup),
    ),
    ParcelCountDescription(
        key="delivered_today",
        translation_key="delivered_today",
        state_class=SensorStateClass.MEASUREMENT,
        parcels=_today_rule(summary.delivered_today),
    ),
)

# The community cards' lists, by their contract's translation keys: off
# until turned on (see contract.py).
CONTRACT_SENSORS: tuple[SensorEntityDescription, ...] = tuple(
    SensorEntityDescription(
        key=key,
        translation_key=key,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    )
    for key in contract.LISTS
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors of the hub or of a mailbox."""
    if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_MAILBOX:
        mailbox: MailboxRuntime = entry.runtime_data
        if mailbox.coordinator is not None:
            async_add_entities([MailboxLastSyncSensor(mailbox, mailbox.coordinator)])
        return
    engine: ParcelsEngine = entry.runtime_data
    async_add_entities(
        [
            *(ParcelCountSensor(engine, description) for description in COUNT_SENSORS),
            NextDeliverySensor(engine),
            PickupDeadlineSensor(engine),
            ReturnsWaitingSensor(engine),
            ReturnDeadlineSensor(engine),
            AIQueueSensor(engine),
            *(ContractSensor(engine, description) for description in CONTRACT_SENSORS),
        ]
    )


def _holds(parcel: Parcel, riders: tuple[str, ...], counted: Counted) -> dict[str, int]:
    """Return how many orders riding along a package may hold, how many of
    them are out for delivery, and, once it came, how many didn't say they
    came: in doubt, they aren't delivered (#46)."""
    came = parcel.state.status is ParcelStatus.DELIVERED
    return {
        "may_hold_orders": len(riders),
        "may_hold_out_for_delivery": sum(rider in counted.out for rider in riders),
        "may_hold_not_confirmed": sum(rider not in counted.came for rider in riders)
        if came
        else 0,
    }


class ParcelCountSensor(ParcelsEntity, SensorEntity):
    """How many deliveries match a rule; the parcels are in an attribute, each
    with how many orders riding along today it may hold (see :func:`_holds`)."""

    entity_description: ParcelCountDescription
    _unrecorded_attributes = frozenset({"parcels"})

    def __init__(
        self, engine: ParcelsEngine, description: ParcelCountDescription
    ) -> None:
        """Initialise the sensor."""
        super().__init__(engine, description.key)
        self.entity_description = description
        self._counted = Counted([])

    @callback
    def _async_compute(self) -> None:
        self._counted = self.entity_description.parcels(self.engine)

    async def async_added_to_hass(self) -> None:
        """Count the parcels before the first state is written."""
        self._async_compute()
        await super().async_added_to_hass()

    @callback
    def _async_data_updated(self) -> None:
        self._async_compute()
        super()._async_data_updated()

    @property
    def native_value(self) -> int:
        """Return the number of deliveries."""
        return len(self._counted.parcels)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the parcels, without item names."""
        counted = self._counted
        return {
            "parcels": [
                {
                    **summary.parcel_attributes(parcel),
                    **_holds(parcel, counted.rides.holds(parcel.id), counted),
                }
                for parcel in counted.parcels
            ]
        }


class _ComputedSensor(ParcelsEntity, SensorEntity):
    """A sensor worked out again from the parcels at each change, and at midnight."""

    @callback
    def _async_compute(self) -> None:
        raise NotImplementedError

    async def async_added_to_hass(self) -> None:
        """Work it out before the first state is written."""
        self._async_compute()
        await super().async_added_to_hass()

    @callback
    def _async_data_updated(self) -> None:
        self._async_compute()
        super()._async_data_updated()


class NextDeliverySensor(_ComputedSensor):
    """When the next parcel is expected: its window's start, or its day's.

    Its text, such as "Zalando, today 13:00-14:00", and the parcel are in
    attributes, for widgets, watches and automations.
    """

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _unrecorded_attributes = frozenset({"parcel", "text"})

    def __init__(self, engine: ParcelsEngine) -> None:
        """Initialise the sensor."""
        super().__init__(engine, "next_delivery")
        self._next: summary.NextDelivery | None = None

    @callback
    def _async_compute(self) -> None:
        now = dt_util.now()
        self._next = summary.next_delivery(
            self.engine.visible_parcels(), now.date(), now
        )

    @property
    def native_value(self) -> datetime | None:
        """Return when the next parcel is expected."""
        return self._next.at if self._next is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the text, the day and window, and the parcel."""
        found = self._next
        if found is None:
            return {
                "text": None,
                "day": None,
                "all_day": None,
                "window_start": None,
                "window_end": None,
                "count": 0,
                "parcel": None,
            }
        return {
            "text": found.text,
            "day": found.day.isoformat(),
            "all_day": found.window_start is None,
            "window_start": time_to_str(found.window_start),
            "window_end": time_to_str(found.window_end),
            "count": found.count,
            "parcel": summary.parcel_attributes(found.parcel),
        }


class PickupDeadlineSensor(_ComputedSensor):
    """The last day to collect the parcel whose deadline comes first."""

    _attr_device_class = SensorDeviceClass.DATE
    _unrecorded_attributes = frozenset({"parcel", "text", "pickup_point"})

    def __init__(self, engine: ParcelsEngine) -> None:
        """Initialise the sensor."""
        super().__init__(engine, "pickup_deadline")
        self._deadline: summary.PickupDeadline | None = None
        self._today = summary.today()

    @callback
    def _async_compute(self) -> None:
        self._today = summary.today()
        self._deadline = summary.pickup_deadline(
            self.engine.visible_parcels(), self._today
        )

    @property
    def native_value(self) -> date | None:
        """Return the last day to collect it."""
        return self._deadline.day if self._deadline is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the text, the days left, the pickup point and the parcel."""
        found = self._deadline
        if found is None:
            return {
                "text": None,
                "days_left": None,
                "pickup_point": None,
                "count": 0,
                "parcel": None,
            }
        return {
            "text": found.text,
            "days_left": (found.day - self._today).days,
            "pickup_point": found.parcel.state.pickup_point,
            "count": found.count,
            "parcel": summary.parcel_attributes(found.parcel),
        }


class ContractSensor(_ComputedSensor):
    """A community cards' list: how many parcels, and the parcels in the
    contract's shape (see :mod:`.contract`).
    """

    _unrecorded_attributes = frozenset({"parcels"})

    def __init__(
        self, engine: ParcelsEngine, description: SensorEntityDescription
    ) -> None:
        """Initialise the sensor."""
        super().__init__(engine, description.key)
        self.entity_description = description
        self._parcels: list[dict[str, Any]] = []
        self._count = 0

    @callback
    def _async_compute(self) -> None:
        engine = self.engine
        key = self.entity_description.key
        found = contract.lists(
            engine.data.parcels.values(),
            items=bool(engine.options.get(CONF_ITEM_NAMES)),
            now=dt_util.now(),
            workdays=engine.workdays,
        )[key]
        self._count = len(found)
        self._parcels = found[: contract.MAX_LISTED[key]]

    @property
    def native_value(self) -> int:
        """Return the number of parcels, also those the attribute leaves out."""
        return self._count

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the parcels."""
        return {"parcels": self._parcels}


class ReturnDeadlineSensor(_ComputedSensor):
    """The last day to return the delivered parcel whose window closes first."""

    _attr_device_class = SensorDeviceClass.DATE
    _unrecorded_attributes = frozenset({"parcel", "text"})

    def __init__(self, engine: ParcelsEngine) -> None:
        """Initialise the sensor."""
        super().__init__(engine, "return_deadline")
        self._deadline: summary.ReturnDeadline | None = None
        self._today = summary.today()

    @callback
    def _async_compute(self) -> None:
        self._today = summary.today()
        data = self.engine.data
        self._deadline = summary.return_deadline(
            data.parcels.values(), self._today, data
        )

    @property
    def native_value(self) -> date | None:
        """Return the last day."""
        return self._deadline.window.last_day if self._deadline is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the text, the days left, whether it's typical and the parcel."""
        found = self._deadline
        if found is None:
            return {
                "text": None,
                "days_left": None,
                "typical": None,
                "report": None,
                "count": 0,
                "parcel": None,
            }
        return {
            "text": found.text,
            "days_left": (found.window.last_day - self._today).days,
            "typical": found.window.typical,
            "report": found.window.report,
            "count": found.count,
            "parcel": summary.parcel_attributes(found.parcel),
        }


class ReturnsWaitingSensor(_ComputedSensor):
    """How many customer returns wait for their pickup; they're in an attribute."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"returns"})

    def __init__(self, engine: ParcelsEngine) -> None:
        """Initialise the sensor."""
        super().__init__(engine, "returns_waiting")
        self._returns: list[dict[str, Any]] = []

    @callback
    def _async_compute(self) -> None:
        data = self.engine.data
        waiting: list[ReturnEntry] = summary.returns_waiting(data, summary.today())
        index = order_index(data) if waiting else {}
        self._returns = [
            summary.return_attributes(entry, linked_parcels(entry, index))
            for entry in waiting
        ]

    @property
    def native_value(self) -> int:
        """Return the number of returns waiting."""
        return len(self._returns)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the returns, without item names."""
        return {"returns": self._returns}


class AIQueueSensor(ParcelsEntity, SensorEntity):
    """E-mails waiting for the local AI, with its status and today's counts."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, engine: ParcelsEngine) -> None:
        """Initialise the sensor."""
        super().__init__(engine, "ai_queue")

    async def async_added_to_hass(self) -> None:
        """Also follow the AI worker."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_AI_UPDATED, self._async_data_updated
            )
        )

    @property
    def native_value(self) -> int:
        """Return the number of queued e-mails."""
        return self.engine.ai.queue_size

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the AI mode, the worker status and today's counters."""
        return {
            "mode": self.engine.ai_mode.value,
            "status": self.engine.ai.status,
            **dict(self.engine.ai.today()),
        }


class MailboxLastSyncSensor(CoordinatorEntity[MailboxCoordinator], SensorEntity):
    """When a mailbox was last checked successfully."""

    _attr_has_entity_name = True
    _attr_translation_key = "last_sync"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, mailbox: MailboxRuntime, coordinator: MailboxCoordinator
    ) -> None:
        """Initialise the sensor of a mailbox."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{mailbox.entry_id}_last_sync"
        self._attr_device_info = mailbox_device_info(mailbox.entry)

    @property
    def available(self) -> bool:
        """Keep showing the last successful check while checks fail."""
        return self.coordinator.data is not None

    @property
    def native_value(self) -> datetime | None:
        """Return the time of the last successful check."""
        data = self.coordinator.data
        return data.last_sync if data is not None else None
