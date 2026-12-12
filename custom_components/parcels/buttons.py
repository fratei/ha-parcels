"""Buttons on Parcels' notifications.

Which notifications
    Ordinary ones: a parcel's news on iPads, Android phones and iPhones
    without its Live Activity (an Apple Watch shows the iPhone's, with the
    Watch app), attention alerts, the heads-up about a single parcel,
    return reminders, and the doorbell's question and the nobody-home
    alerts (see :mod:`.doorstep`). Live Activities can't have buttons, so tapping one
    still opens the Parcels page; number reminders keep their own. Android
    shows three buttons at most, so each notification has three at most,
    in the same order on iPhones (see ``BUTTON_SETS``).
The buttons
    Mark delivered (Picked up, for a parcel ready for pickup) marks it as
    the page does, with Undo there. Not mine archives a parcel that isn't
    for the home: news doesn't bring it back, and the page's Undo does. Mute
    this shop adds the parcel's shop, or its marketplace seller, to the
    hub's muted shops, on administrators' phones only and never for a
    private parcel; it's unmuted in the options. These three need the phone
    unlocked. Manage delivery, Track live, Open tracking, Open order and Pay
    customs open the carrier's or the shop's page (see :mod:`.links`); Open
    order goes to the parcel's owners only, or to administrators when it has
    none. The doorbell's question has Delivered, which marks the parcel
    delivered at the time of the ring and needs the phone unlocked, and Not
    yet, which changes nothing.
Taps
    mobile_app fires ``mobile_app_notification_action`` as the user the
    companion app signed in as; the iOS app also fires an older event, which
    isn't listened to, so a tap counts once. The event names no device that
    Parcels can rely on, so a button works for its user, on any of their
    phones. A button's action is an opaque token: nothing in it names the
    parcel. It works for a day, once, for its user, on any of their phones,
    while they may still see the parcel, as on the page; muting needs an
    administrator. Without a user, or without the right, nothing happens.
    What a tap does shows as other news does: the phone that marked a parcel
    delivered hears of it quietly, and a parcel that isn't for the home, or
    whose shop is muted, leaves every phone. A tap once the parcel's status
    changed, a second tap, or one once the button expired, changes nothing
    and says so, quietly, in the notification's place; the same tap within
    two minutes, as when a phone sends it twice, says nothing, nor does a
    tap during quiet hours (see :mod:`.interruptions`).
Kept in memory
    The buttons of a notification whose sending tells something Parcels
    doesn't store, as the nobody-home alerts tell when nobody was home, are
    kept in memory only (see ``Offer.stored``): after a restart their taps
    do nothing.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
import logging
import re
import secrets
from typing import TYPE_CHECKING, Any, Final, Protocol

from homeassistant.auth import EVENT_USER_ADDED, EVENT_USER_REMOVED, EVENT_USER_UPDATED
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import CONF_MUTED_SHOPS, ParcelStatus
from .customs import asks_payment
from .links import CTT_CUSTOMS_PORTAL, ParcelLinks, parcel_links
from .models import Parcel, dt_from_str, dt_to_str, merchant_key
from .muting import Muting
from .views import Viewer, viewer_for

if TYPE_CHECKING:
    from .engine import ParcelsEngine

_LOGGER = logging.getLogger(__name__)

ACTION_EVENT: Final = "mobile_app_notification_action"
ACTION_PREFIX: Final = "PARCELS_BTN_"
STATE_KEY: Final = "buttons"
# How long a button works, and how long after that a tap still hears so.
LIFETIME: Final = timedelta(hours=24)
REMEMBER_EXPIRED: Final = timedelta(days=7)
# The same tap again so soon, as when a phone sends it twice, says nothing.
REPEAT_QUIET: Final = timedelta(minutes=2)
_TOKEN_RE: Final = re.compile(r"[0-9a-f]{20}")
_ACTION_RE: Final = re.compile(rf"{ACTION_PREFIX}([0-9a-f]{{20}})")
# The most buttons a notification has: Android shows three.
MAX_BUTTONS: Final = 3

S = ParcelStatus


class Button(StrEnum):
    """A button on a notification."""

    MARK_DELIVERED = "mark_delivered"
    NOT_MINE = "not_mine"
    MUTE_SHOP = "mute_shop"
    ARRIVED = "arrived"
    NOT_YET = "not_yet"
    MANAGE = "manage"
    TRACK_LIVE = "track_live"
    TRACKING = "tracking"
    ORDER = "order"
    PAY = "pay"


# Buttons that change something, through a token; the others open a page.
ACTIONS: Final = frozenset(
    {
        Button.MARK_DELIVERED,
        Button.NOT_MINE,
        Button.MUTE_SHOP,
        Button.ARRIVED,
        Button.NOT_YET,
    }
)
# Buttons that change nothing need no unlocked phone.
NO_UNLOCK: Final = frozenset({Button.NOT_YET})
TITLES: Final[dict[Button, str]] = {
    Button.MARK_DELIVERED: "Mark delivered",
    Button.NOT_MINE: "Not mine",
    Button.MUTE_SHOP: "Mute this shop",
    Button.MANAGE: "Manage delivery",
    Button.TRACK_LIVE: "Track live",
    Button.TRACKING: "Open tracking",
    Button.ORDER: "Open order",
    Button.ARRIVED: "Delivered",
    Button.NOT_YET: "Not yet",
    Button.PAY: "Pay customs",
}
PICKED_UP_TITLE: Final = "Picked up"

_LATE = ((Button.MARK_DELIVERED,), (Button.MANAGE, Button.TRACKING), (Button.ORDER,))
# What each notification offers, in order: each place takes the first of its
# buttons the parcel has. By a status's news, an alert's reason, "heads_up",
# "return", and the doorstep's "doorbell" question and "nobody_home" and
# "doorbell_away" alerts.
BUTTON_SETS: Final[dict[str, tuple[tuple[Button, ...], ...]]] = {
    S.OUT_FOR_DELIVERY: (
        (Button.MARK_DELIVERED,),
        (Button.TRACK_LIVE, Button.TRACKING),
        (Button.NOT_MINE,),
    ),
    S.READY_FOR_PICKUP: (
        (Button.MARK_DELIVERED,),
        (Button.TRACKING,),
        (Button.NOT_MINE,),
    ),
    S.DELIVERED: ((Button.NOT_MINE,), (Button.ORDER,), (Button.MUTE_SHOP,)),
    S.ATTEMPTED: (
        (Button.MANAGE, Button.TRACKING),
        (Button.MARK_DELIVERED,),
        (Button.NOT_MINE,),
    ),
    S.EXCEPTION: (
        (Button.MANAGE, Button.TRACKING),
        (Button.ORDER,),
        (Button.NOT_MINE,),
    ),
    "late": _LATE,
    "window_missed": _LATE,
    "stuck": _LATE,
    "delayed": (
        (Button.MANAGE, Button.TRACKING),
        (Button.ORDER,),
        (Button.NOT_MINE,),
    ),
    "heads_up": (
        (Button.MANAGE, Button.TRACKING),
        (Button.ORDER,),
        (Button.MUTE_SHOP,),
    ),
    "return": ((Button.ORDER,),),
    # Customs hold the parcel until something is paid (see customs.py).
    "customs": (
        (Button.PAY, Button.TRACKING),
        (Button.ORDER,),
        (Button.NOT_MINE,),
    ),
    # Its last day to collect it nears (see deadlines.py).
    "pickup": (
        (Button.MARK_DELIVERED,),
        (Button.TRACKING,),
        (Button.NOT_MINE,),
    ),
    "doorbell": ((Button.ARRIVED,), (Button.NOT_YET,)),
    "nobody_home": ((Button.MANAGE, Button.ORDER), (Button.MUTE_SHOP,)),
    "doorbell_away": (
        (Button.MANAGE, Button.TRACK_LIVE, Button.TRACKING, Button.ORDER),
    ),
}

# What a tap that changes nothing says.
ALREADY_MUTED: Final = "{shop} is already muted."
ALREADY_DELIVERED: Final = "Already delivered. Nothing changed."
ALREADY_ARCHIVED: Final = "Already archived. Nothing changed."
CHANGED: Final = "Its status changed, so nothing changed. See the Parcels page."
EXPIRED: Final = "This button has expired. Open the parcel on the Parcels page."
USED: Final = "Already done."
REPLY_TITLE: Final = "Parcel"


class Recipient(Protocol):
    """A device the notifier notifies."""

    device_id: str
    service: str
    persons: frozenset[str]
    user_id: str | None


@dataclass(frozen=True, slots=True)
class Offer:
    """The buttons a notification of one parcel may have."""

    key: str
    parcel: Parcel
    tag: str
    links: ParcelLinks
    muting: Muting
    # When the doorbell rang: Delivered marks the parcel delivered then.
    at: datetime | None = None
    # False keeps the buttons in memory only, and housekeeping off the stored
    # ones, for a notification whose sending tells when nobody was home.
    stored: bool = True


def shop_to_mute(parcel: Parcel) -> str | None:
    """Return the shop Mute this shop mutes: the seller, else the merchant."""
    state = parcel.state
    for name in (state.seller, state.merchant):
        if name and name.strip() and merchant_key(name):
            return name.strip()
    return None


def _sanitize(raw: Any) -> dict[str, dict[str, Any]]:
    """Return the stored buttons, without damaged ones."""
    if not isinstance(raw, Mapping):
        return {}
    now = dt_util.utcnow()
    buttons: dict[str, dict[str, Any]] = {}
    for token, record in raw.items():
        if not (
            isinstance(token, str)
            and _TOKEN_RE.fullmatch(token)
            and isinstance(record, Mapping)
        ):
            continue
        until = record.get("until")
        fields = ("button", "parcel", "status", "device", "user", "tag")
        if (
            record.get("button") not in {button.value for button in ACTIONS}
            or not all(isinstance(record.get(key), str) for key in fields)
            or not isinstance(until, str)
            or dt_from_str(until) is None
        ):
            continue
        clean = {key: record[key] for key in fields}
        clean["until"] = until
        clean["used"] = record.get("used") is True
        # A tap can't have come later than now: a clock set back, or damage.
        used_at = record.get("used_at")
        if (
            isinstance(used_at, str)
            and (moment := dt_from_str(used_at)) is not None
            and moment <= now
        ):
            clean["used_at"] = used_at
        if isinstance(shop := record.get("shop"), str):
            clean["shop"] = shop
        if (at := dt_from_str(record.get("at"))) is not None:
            clean["at"] = dt_to_str(at)
        buttons[token] = clean
    return buttons


class NotificationButtons:
    """Hand out notifications' buttons, and act on their taps."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, engine: ParcelsEngine
    ) -> None:
        """Initialise the buttons of the hub entry."""
        self.hass = hass
        self.entry = entry
        self._engine = engine
        self._state: dict[str, dict[str, Any]] = {}
        # The buttons of offers not stored (see Offer.stored).
        self._memory: dict[str, dict[str, Any]] = {}
        self._admins: frozenset[str] = frozenset()
        self._lock = asyncio.Lock()
        self._unsubs: list[CALLBACK_TYPE] = []
        self._stopped = True

    @property
    def _data(self) -> dict[str, dict[str, Any]]:
        """Return the buttons handed out, kept JSON-safe in the engine data."""
        engine = self._engine.data.engine
        if engine.get(STATE_KEY) is not self._state:
            self._state = _sanitize(engine.get(STATE_KEY))
            engine[STATE_KEY] = self._state
        return self._state

    async def async_start(self) -> None:
        """Listen for taps, and for who's an administrator."""
        if not self._stopped:
            return
        self._stopped = False
        await self._async_admins()
        self._unsubs = [
            self.hass.bus.async_listen(
                ACTION_EVENT, self._async_action, event_filter=_is_button
            ),
            *(
                self.hass.bus.async_listen(event, self._async_users_changed)
                for event in (EVENT_USER_ADDED, EVENT_USER_REMOVED, EVENT_USER_UPDATED)
            ),
        ]
        self._forget(dt_util.utcnow())

    async def async_stop(self) -> None:
        """Stop listening; the buttons sent stay valid until they expire."""
        self._stopped = True
        for unsub in self._unsubs:
            unsub()
        self._unsubs = []

    async def _async_users_changed(self, _event: Event) -> None:
        await self._async_admins()

    async def _async_admins(self) -> None:
        self._admins = frozenset(
            user.id
            for user in await self.hass.auth.async_get_users()
            if user.is_admin and not user.system_generated
        )

    def diagnostics(self) -> dict[str, Any]:
        """Return counts for the diagnostics: no tokens or IDs.

        Only the stored buttons count: those kept in memory would tell when
        their notifications went.
        """
        now = dt_util.utcnow()
        records = self._data.values()
        return {
            "valid": sum(
                1 for record in records if not record["used"] and _until(record) > now
            ),
            "used": sum(1 for record in records if record["used"]),
        }

    # -- Handing out ------------------------------------------------------

    def actions(
        self, offer: Offer, device: Recipient, *, android: bool
    ) -> list[dict[str, Any]]:
        """Return a notification's buttons for one device, as notify's ``actions``.

        Each button that acts gets a token of its own, for that device.
        """
        if self._stopped or (buttons := self._buttons(offer, device)) == []:
            return []
        now = dt_util.utcnow()
        self._forget(now, stored=offer.stored)
        records = self._data if offer.stored else self._memory
        state = offer.parcel.state
        actions: list[dict[str, Any]] = []
        for button in buttons:
            title = TITLES[button]
            if button is Button.MARK_DELIVERED and (
                state.status is S.READY_FOR_PICKUP or offer.key == "pickup"
            ):
                title = PICKED_UP_TITLE
            if button in ACTIONS:
                token = secrets.token_hex(10)
                record: dict[str, Any] = {
                    "button": button.value,
                    "parcel": offer.parcel.id,
                    "status": state.status.value,
                    "device": device.device_id,
                    "user": device.user_id or "",
                    "tag": offer.tag,
                    "until": dt_to_str(now + LIFETIME),
                    "used": False,
                }
                if button is Button.MUTE_SHOP:
                    record["shop"] = shop_to_mute(offer.parcel) or ""
                if button is Button.ARRIVED and offer.at is not None:
                    record["at"] = dt_to_str(offer.at)
                records[token] = record
                action: dict[str, Any] = {
                    "action": f"{ACTION_PREFIX}{token}",
                    "title": title,
                    "authenticationRequired": button not in NO_UNLOCK,
                }
                if button is Button.NOT_MINE and not android:
                    action["destructive"] = True
            else:
                action = {
                    "action": "URI",
                    "title": title,
                    "uri": self._uri(offer, button),
                }
            actions.append(action)
        if offer.stored and any(button in ACTIONS for button in buttons):
            self._engine.async_schedule_save()
        return actions

    def forget(self, actions: Iterable[Mapping[str, Any]]) -> None:
        """Forget the tokens of buttons that weren't sent."""
        for action in actions:
            value = action.get("action")
            if isinstance(value, str) and (found := _ACTION_RE.fullmatch(value)):
                self._data.pop(found.group(1), None)
                self._memory.pop(found.group(1), None)

    def _buttons(self, offer: Offer, device: Recipient) -> list[Button]:
        """Return the buttons a device gets, in order."""
        places = BUTTON_SETS.get(offer.key)
        if not places or not device.user_id:
            return []
        viewer = Viewer(is_admin=device.user_id in self._admins, persons=device.persons)
        parcel = offer.parcel
        if not viewer.can_see(parcel):
            return []
        chosen: list[Button] = []
        for place in places:
            button = next((b for b in place if self._has(offer, viewer, b)), None)
            if button is not None and button not in chosen:
                chosen.append(button)
        return chosen[:MAX_BUTTONS]

    def _has(self, offer: Offer, viewer: Viewer, button: Button) -> bool:
        """Return True when a parcel has a button for a viewer."""
        parcel = offer.parcel
        state = parcel.state
        if button in (Button.MARK_DELIVERED, Button.ARRIVED):
            return not state.terminal and parcel.archived is None
        if button is Button.NOT_YET:
            return True
        if button is Button.NOT_MINE:
            return parcel.archived is None
        if button is Button.MUTE_SHOP:
            return (
                viewer.is_admin
                and not parcel.private
                and shop_to_mute(parcel) is not None
                and not offer.muting.mutes(state)
            )
        if button is Button.ORDER:
            return offer.links.order is not None and viewer.owns(parcel)
        return self._uri(offer, button) is not None

    def _uri(self, offer: Offer, button: Button) -> str | None:
        links = offer.links
        if button is Button.PAY:
            return self._pay_uri(offer)
        return {
            Button.MANAGE: links.manage,
            Button.TRACK_LIVE: links.live,
            Button.TRACKING: links.tracking,
            Button.ORDER: links.order,
        }.get(button)

    def _pay_uri(self, offer: Offer) -> str | None:
        """Return where Pay customs goes: CTT's portal, else the parcel's details.

        A carrier's payment page from its notice carries the notice's token,
        which may open its invoice or change the delivery: like a PIN, it
        stays off push payloads, on the Parcels page.
        """
        pay = offer.links.pay
        if pay is None or pay == CTT_CUSTOMS_PORTAL:
            return pay
        notifier = self._engine.notifier
        return notifier.parcel_url(offer.parcel.id) if notifier is not None else None

    def _forget(self, now: datetime, *, stored: bool = True) -> None:
        """Forget buttons long expired, and those of parcels gone.

        Those kept in memory always; the stored ones with ``stored``, so that
        a notification whose buttons aren't stored changes nothing stored.
        """
        parcels = self._engine.data.parcels
        for records in (self._data, self._memory) if stored else (self._memory,):
            for token, record in list(records.items()):
                if (
                    record["parcel"] not in parcels
                    or _until(record) + REMEMBER_EXPIRED < now
                ):
                    del records[token]

    # -- Taps -------------------------------------------------------------

    async def _async_action(self, event: Event) -> None:
        """Act on a tap, as the user whose phone sent it."""
        user_id = event.context.user_id
        found = _ACTION_RE.fullmatch(str(event.data.get("action")))
        if user_id is None or found is None:
            _LOGGER.debug("A button's tap came without a user; it was ignored")
            return
        async with self._lock:
            if self._stopped:
                return
            token = found.group(1)
            record = self._data.get(token) or self._memory.get(token)
            if record is None or record["user"] != user_id:
                return
            user = await self.hass.auth.async_get_user(user_id)
            parcel = self._engine.data.parcels.get(record["parcel"])
            if user is None or not user.is_active or parcel is None:
                return
            viewer = viewer_for(self.hass, user)
            button = Button(record["button"])
            if not viewer.can_see(parcel) or (
                button is Button.MUTE_SHOP and not viewer.is_admin
            ):
                _LOGGER.debug("A button was tapped by a user without the right")
                return
            now = dt_util.utcnow()
            if record["used"]:
                used_at = dt_from_str(record.get("used_at") or "")
                repeated = used_at is not None and now < used_at + REPEAT_QUIET
                message: str | None = None if repeated else USED
            elif _until(record) <= now:
                message = EXPIRED
            else:
                message = await self._async_act(button, record, parcel)
                if record["used"]:
                    record["used_at"] = dt_to_str(now)
            if message is not None:
                await self._async_reply(record, parcel, message)
            self._engine.async_schedule_save()

    async def _async_act(
        self, button: Button, record: dict[str, Any], parcel: Parcel
    ) -> str | None:
        """Do what a button says, unless the parcel changed.

        Return what to say when it changed nothing.
        """
        engine = self._engine
        state = parcel.state
        if button is Button.MUTE_SHOP:
            # A private parcel's shop is its owners' business.
            return CHANGED if parcel.private else await self._async_mute(record)
        if button is Button.NOT_YET:
            # Nothing changes; the doorbell asks once per parcel a day.
            record["used"] = True
            return None
        if parcel.archived is not None:
            return ALREADY_ARCHIVED
        if state.status.value != record["status"]:
            return ALREADY_DELIVERED if state.status is S.DELIVERED else CHANGED
        try:
            if button is Button.MARK_DELIVERED:
                engine.mark_delivered(parcel.id)
            elif button is Button.ARRIVED:
                # Delivered when the doorbell rang, as the user said.
                engine.mark_delivered(parcel.id, dt_from_str(record.get("at")))
            else:
                engine.not_mine(parcel.id)
        except HomeAssistantError as err:
            _LOGGER.debug("A button's tap changed nothing: %s", err)
            return CHANGED
        record["used"] = True
        if (
            button in (Button.MARK_DELIVERED, Button.ARRIVED)
            and engine.notifier is not None
        ):
            # The phone that tapped hears of the delivery quietly.
            engine.notifier.note_tapped(record["device"], parcel)
        return None

    async def _async_mute(self, record: dict[str, Any]) -> str | None:
        """Add the button's shop to the muted shops."""
        shop = record.get("shop") or ""
        options = self.entry.options
        muted = list(Muting.from_options({CONF_MUTED_SHOPS: [shop]}).shops)
        if not shop or not muted:
            return CHANGED
        current = [
            name
            for name in options.get(CONF_MUTED_SHOPS) or []
            if isinstance(name, str)
        ]
        record["used"] = True
        if muted[0] in Muting.from_options(options).shops:
            return ALREADY_MUTED.format(shop=shop)
        self.hass.config_entries.async_update_entry(
            self.entry, options={**options, CONF_MUTED_SHOPS: [*current, shop]}
        )
        return None

    async def _async_reply(
        self, record: Mapping[str, Any], parcel: Parcel, message: str
    ) -> None:
        """Say why a tap changed nothing, in its notification's place.

        Not during quiet hours.
        """
        notifier = self._engine.notifier
        if notifier is None or notifier.quiet_now():
            return
        device = next(
            (
                phone
                for phone in notifier.phone_recipients()
                if phone.device_id == record["device"]
            ),
            None,
        )
        if device is None:
            return
        payload = notifier.reply_payload(device, record["tag"], parcel, message)
        await notifier.async_notify(device.service, device.kind, payload)


def _until(record: Mapping[str, Any]) -> datetime:
    until = dt_from_str(record["until"])
    return dt_util.as_utc(until) if until is not None else dt_util.utcnow()


@callback
def _is_button(event_data: Mapping[str, Any]) -> bool:
    """Return True for a tap of one of Parcels' buttons."""
    action = event_data.get("action")
    return isinstance(action, str) and action.startswith(ACTION_PREFIX)


def offers(
    key: str,
    parcels: Sequence[Parcel],
    tag: str,
    muting: Muting,
    at: datetime | None = None,
    *,
    stored: bool = True,
) -> Offer | None:
    """Return the offer of a notification about ``parcels``: one parcel only.

    ``at`` is when the doorbell rang, for the doorbell's question. Without
    ``stored``, its buttons are kept in memory only (see ``Offer.stored``).
    """
    if len(parcels) != 1:
        return None
    parcel = parcels[0]
    if key == S.EXCEPTION and asks_payment(parcel.state):
        key = "customs"
    if key not in BUTTON_SETS:
        return None
    return Offer(
        key=key,
        parcel=parcel,
        tag=tag,
        links=parcel_links(parcel),
        muting=muting,
        at=at,
        stored=stored,
    )
