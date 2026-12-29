/**
 * What the Today card shows: today's parcels and return pickups, and the
 * next delivery after today.
 *
 * A parcel is expected today as the "Arriving today" sensor, the phones'
 * widgets, Live Activities and Assist count it: on the last day of the days
 * it's expected (or out for delivery since today). Before that last day it
 * can be the next delivery. Only days a shop, a carrier or a tracker gave
 * count: an estimate (`Parcel.estimate`) is never a delivery day, and
 * neither is the day a parcel was handed over to another carrier, which is
 * no expected day.
 */
import { addDays, compareYmd, localDateOf } from "./dates.ts";
import { shipmentBoxes, type ShipmentBox } from "./groups.ts";
import { parcelTitle } from "./labels.ts";
import { etaRange, isActiveParcel, isWaiting } from "./parcels.ts";
import { placeParcel, type Placement } from "./placement.ts";
import { returnTitle } from "./returns.ts";
import { foldRiders, isRider } from "./riders.ts";
import type { CustomerReturn, Parcel, Snapshot } from "./types.ts";

/** A box of today's: one parcel, or the packages of a shipment with one status. */
export interface TodayBox extends ShipmentBox {
  placement: Placement;
  /** The orders riding along that it may hold (#46); none for most. */
  riders: Parcel[];
}

/** The parcel expected next: by a day after today. */
export interface NextDelivery {
  parcel: Parcel;
  /** The day it's expected by: the last of its range, or its next attempt. */
  day: string;
  /** The first day of its range, when it spans several days. */
  from: string | null;
  /** Its time window, on a one-day estimate. */
  windowStart: string | null;
  windowEnd: string | null;
  /** The day is a carrier's next attempt after a missed delivery. */
  attempt: boolean;
  /** How many other parcels are expected by the same day. */
  more: number;
}

export interface TodayView {
  boxes: TodayBox[];
  returns: CustomerReturn[];
  next: NextDelivery | null;
}

/** Whether something belongs to a person: theirs, or no one's in particular. */
/**
 * A parcel's people: its owners and who it's for, as triggers count them. A
 * private parcel is its owners' alone, as a gift is.
 */
export function parcelPeople(
  parcel: Pick<Parcel, "owners" | "recipient" | "private">,
): readonly string[] {
  const { owners, recipient } = parcel;
  if (parcel.private) return owners;
  return recipient && !owners.includes(recipient) ? [...owners, recipient] : owners;
}

export function ofPerson(owners: readonly string[], person: string | null): boolean {
  return person === null || owners.length === 0 || owners.includes(person);
}

function windowKey(parcel: Parcel): string {
  return parcel.window_start ?? parcel.window_end ?? "~";
}

function compareText(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

function compareBoxes(a: TodayBox, b: TodayBox): number {
  return (
    Number(b.placement.kind === "late") - Number(a.placement.kind === "late") ||
    compareText(windowKey(a.parcel), windowKey(b.parcel)) ||
    compareText(parcelTitle(a.parcel).toLowerCase(), parcelTitle(b.parcel).toLowerCase()) ||
    compareText(a.parcel.id, b.parcel.id)
  );
}

/**
 * When a parcel still to come is expected, by a day after today: its next
 * attempt after a missed delivery, unless a later day came since, else the
 * last of the days it's expected. A parcel waiting at a pickup point isn't.
 */
function expected(parcel: Parcel, today: string, timeZone: string): NextDelivery | null {
  if (!isActiveParcel(parcel) || isWaiting(parcel)) {
    return null;
  }
  const eta = etaRange(parcel);
  const statusDay = localDateOf(parcel.status_time, timeZone);
  const attempt = parcel.status === "attempted" ? parcel.next_attempt : null;
  const base = {
    parcel,
    from: null,
    windowStart: null,
    windowEnd: null,
    attempt: false,
    more: 0,
  };
  if (attempt && (!eta || !statusDay || compareYmd(eta.end, statusDay) <= 0)) {
    return compareYmd(attempt, today) > 0 ? { ...base, day: attempt, attempt: true } : null;
  }
  if (!eta || compareYmd(eta.end, today) <= 0) {
    return null;
  }
  const oneDay = eta.start === eta.end;
  return {
    ...base,
    day: eta.end,
    from: oneDay ? null : eta.start,
    windowStart: oneDay ? parcel.window_start : null,
    windowEnd: oneDay ? parcel.window_end : null,
  };
}

/** The next delivery after today, the soonest by the day it's expected by. */
function nextDelivery(
  parcels: readonly Parcel[],
  today: string,
  timeZone: string,
): NextDelivery | null {
  const found = parcels
    .map((parcel) => expected(parcel, today, timeZone))
    .filter((item): item is NextDelivery => item !== null)
    .sort(
      (a, b) =>
        compareYmd(a.day, b.day) ||
        compareText(a.windowStart ?? a.windowEnd ?? "~", b.windowStart ?? b.windowEnd ?? "~") ||
        compareText(parcelTitle(a.parcel).toLowerCase(), parcelTitle(b.parcel).toLowerCase()) ||
        compareText(a.parcel.id, b.parcel.id),
    );
  const first = found[0];
  if (!first) {
    return null;
  }
  // Packages of one shipment count once.
  const groups = new Set(
    found
      .filter((item) => item.day === first.day)
      .map((item) => item.parcel.shipment_group ?? item.parcel.id),
  );
  return { ...first, more: groups.size - 1 };
}

/** Whether a placement is on a day. */
function covers(placement: Placement | null, day: string): placement is Placement {
  return (
    placement !== null && compareYmd(placement.from, day) <= 0 && compareYmd(placement.to, day) >= 0
  );
}

/**
 * Today's boxes, today's return pickups and the next delivery, of a person
 * when given. The boxes are the week card's for today, late ones first, but
 * a parcel expected over several days only on the last of them; and those
 * out for delivery since today. An order riding along with one of today's
 * boxes is in its row (see riders.ts). Archived parcels and returns aren't
 * today's.
 */
export function todayView(snapshot: Snapshot, person: string | null): TodayView {
  const { today, time_zone: timeZone } = snapshot.settings;
  const context = { today, timeZone };
  const parcels = snapshot.parcels.filter(
    (parcel) => !parcel.archived && ofPerson(parcelPeople(parcel), person),
  );
  const placements = new Map<string, Placement>();
  const todays: Parcel[] = [];
  const later: Parcel[] = [];
  for (const parcel of parcels) {
    // Out for delivery since today, it comes today, with an expected day or not.
    const out =
      parcel.status === "out_for_delivery" && localDateOf(parcel.status_time, timeZone) === today;
    let placement = placeParcel(parcel, context);
    if (out && !covers(placement, today)) {
      placement = { kind: "eta", from: today, to: today };
    }
    if (covers(placement, today) && (out || placement.kind !== "eta" || placement.to === today)) {
      placements.set(parcel.id, placement);
      todays.push(parcel);
    } else {
      later.push(parcel);
    }
  }
  const own = shipmentBoxes(todays.filter((parcel) => !isRider(parcel)));
  const riding = todays.filter(isRider);
  const { riders, folded } = foldRiders(own, riding, (_box, day) => day === today, today, timeZone);
  const boxes = [
    ...own.map((box, index) => ({ ...box, riders: riders[index] ?? [] })),
    ...shipmentBoxes(riding.filter((parcel) => !folded.has(parcel.id))).map((box) => ({
      ...box,
      riders: [],
    })),
  ]
    .map((box) => ({
      ...box,
      placement: placements.get(box.parcel.id) as Placement,
    }))
    .sort(compareBoxes);
  const returns = snapshot.returns
    .filter((ret) => !ret.archived && ret.day === today && ofPerson(ret.owners, person))
    .sort(
      (a, b) =>
        compareText(returnTitle(a).toLowerCase(), returnTitle(b).toLowerCase()) ||
        compareText(a.id, b.id),
    );
  return { boxes, returns, next: nextDelivery(later, today, timeZone) };
}

/** Nothing today and nothing next. */
export function isEmptyView(view: TodayView): boolean {
  return view.boxes.length === 0 && view.returns.length === 0 && view.next === null;
}

/** "Tomorrow", or the day's short weekday and day, decided by the caller's formatter. */
export function isTomorrow(day: string, today: string): boolean {
  return day === addDays(today, 1);
}
