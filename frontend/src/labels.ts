import { CARRIER_NAMES, carrierName } from "./carriers.ts";
import {
  CHECK_MEANINGS,
  HOME_LABELS,
  KIND_LABELS,
  LEFT_AT_LABELS,
  MERGE_REASON_LABELS,
  NOTE_MEANINGS,
  REASON_LABELS,
  SOURCE_LABELS,
  STATUS_LABELS,
  STRINGS,
  fmt,
} from "./strings.ts";
import { waitsAfterMiss } from "./status.ts";
import type { CustomsHold, Parcel } from "./types.ts";

function clean(value: unknown): string | null {
  if (typeof value !== "string") {
    return null;
  }
  const trimmed = value.trim();
  return trimmed ? trimmed : null;
}

/** "unknown_sender" → "Unknown sender"; other text is returned unchanged. */
export function humanize(code: string): string {
  const trimmed = code.trim();
  if (!/^[a-z0-9]+(?:[_-][a-z0-9]+)*$/.test(trimmed)) {
    return trimmed;
  }
  const words = trimmed.replace(/[_-]+/g, " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

function lookup(labels: Readonly<Record<string, string>>, code: unknown): string {
  const value = clean(code);
  if (!value) {
    return "";
  }
  return Object.hasOwn(labels, value) ? (labels[value] ?? value) : humanize(value);
}

/** The carrier's display name: carrier_name, else the name of the carrier ID, else null. */
export function carrierLabel(parcel: Pick<Parcel, "carrier" | "carrier_name">): string | null {
  const name = clean(parcel.carrier_name);
  if (name) {
    return name;
  }
  const id = clean(parcel.carrier);
  if (!id || id === "other") {
    return null;
  }
  return Object.hasOwn(CARRIER_NAMES, id) ? carrierName(id) : humanize(id);
}

type Titled = Pick<
  Parcel,
  "restricted" | "merchant" | "name" | "carrier" | "carrier_name" | "tracking_number"
>;

/**
 * The name shown for a parcel: "Private parcel" when restricted, else the
 * merchant, its name in the Parcel app, the carrier, the tracking number, or
 * "Parcel".
 */
export function parcelTitle(parcel: Titled): string {
  if (parcel.restricted) {
    return STRINGS.privateParcel;
  }
  return (
    clean(parcel.merchant) ??
    clean(parcel.name) ??
    carrierLabel(parcel) ??
    clean(parcel.tracking_number) ??
    STRINGS.unnamedParcel
  );
}

/** The carrier shown under the title, or null when the title already is the carrier. */
export function parcelSubtitle(parcel: Titled): string | null {
  const carrier = carrierLabel(parcel);
  return carrier && carrier !== parcelTitle(parcel) ? carrier : null;
}

/**
 * The parcel's name in the Parcel app, or null when hidden or already the
 * title, or when it names a box's orders (#48).
 */
export function parcelAppName(parcel: Titled & Partial<Pick<Parcel, "carried_orders">>): string | null {
  const name = clean(parcel.name);
  const orders = (parcel.carried_orders ?? 0) > 1;
  return name && !orders && !parcel.restricted && name !== parcelTitle(parcel) ? name : null;
}

/** Where the expected date comes from, shown when it's the Parcel app; else null. */
export function etaSourceLabel(parcel: Pick<Parcel, "eta_source">): string | null {
  return parcel.eta_source === "parcelapp" ? sourceLabel(parcel.eta_source) : null;
}

export function statusLabel(status: unknown): string {
  return lookup(STATUS_LABELS, status);
}

/** Whether customs hold a parcel, with or without something to pay. */
export function isCustomsHold(parcel: Pick<Parcel, "status" | "customs">): boolean {
  return parcel.status === "exception" && parcel.customs !== null;
}

/**
 * What a settled customs hold says: "Customs paid", or "No customs to pay" when
 * its notice says nothing was due from you. Null while it isn't settled.
 */
export function customsSettledLabel(customs: CustomsHold | null | undefined): string | null {
  if (!customs?.settled) {
    return null;
  }
  return customs.nothing_due ? STRINGS.customsNothingDue : STRINGS.customsPaid;
}

/**
 * What a week's box says of a customs hold, in a narrow column: as
 * parcelStatusLabel, but "Nothing to pay" for one whose notice says nothing
 * was due from you.
 */
export function boxCustomsLabel(parcel: Pick<Parcel, "status" | "customs">): string {
  if (isCustomsHold(parcel) && parcel.customs?.settled && parcel.customs.nothing_due) {
    return STRINGS.customsNothingDueShort;
  }
  return parcelStatusLabel(parcel);
}

/** A pickup point's name, without its address: "Loja CTT Exemplo, Rua Exemplo 1" → "Loja CTT Exemplo". */
export function pointName(point: string | null | undefined): string | null {
  const name = (point ?? "").replace(/\s+/g, " ").split(",")[0]?.trim();
  return name ? name : null;
}

/**
 * A parcel's status as the page names it: a customs hold says so, as "Pay
 * customs", "Held at customs" or, once its notice says so, "Customs paid" or
 * "No customs to pay"; a missed delivery the carrier took to a pickup point,
 * as "Waiting for pickup at Loja CTT Exemplo".
 */
export function parcelStatusLabel(
  parcel: Pick<Parcel, "status" | "customs"> & Partial<Pick<Parcel, "waiting" | "pickup_point">>,
): string {
  if (waitsAfterMiss(parcel)) {
    const point = pointName(parcel.pickup_point);
    return point ? fmt(STRINGS.waitingForPickupAt, { point }) : STRINGS.waitingForPickup;
  }
  if (isCustomsHold(parcel)) {
    const settled = customsSettledLabel(parcel.customs);
    if (settled) {
      return settled;
    }
    return parcel.customs?.payment ? STRINGS.payCustoms : STRINGS.customsHeld;
  }
  return statusLabel(parcel.status);
}

export function kindLabel(kind: unknown): string {
  return lookup(KIND_LABELS, kind);
}

export function sourceLabel(source: unknown): string {
  return lookup(SOURCE_LABELS, source);
}

/** What a timeline note of the door says: "Doorbell rang", "Package seen" or "Sensor triggered". */
export function homeLabel(kind: unknown): string {
  return lookup(HOME_LABELS, kind);
}

/** The notice on a parcel whose delivery is only inferred, saying why. */
export function inferredNotice(parcel: Pick<Parcel, "inferred_reason">): string {
  switch (parcel.inferred_reason) {
    case "quiet":
      return STRINGS.inferredQuietNotice;
    case "return":
      return STRINGS.inferredReturnNotice;
    case "shipment":
      return STRINGS.inferredShipmentNotice;
    default:
      return STRINGS.inferredNotice;
  }
}

/** A readable review reason: a known label, else the code made readable, else the text as sent. */
export function reasonLabel(reason: unknown): string {
  return lookup(REASON_LABELS, reason);
}

function meaning(meanings: Readonly<Record<string, string>>, code: unknown): string | null {
  const value = clean(code);
  return value && Object.hasOwn(meanings, value) ? (meanings[value] ?? null) : null;
}

/** What a note on an AI answer means, in one line; null for a code without a meaning. */
export function noteMeaning(code: unknown): string | null {
  return meaning(NOTE_MEANINGS, code);
}

/** What a failed check on an AI answer means, in one line; null for a code without a meaning. */
export function checkMeaning(code: unknown): string | null {
  return meaning(CHECK_MEANINGS, code);
}

/** Where a delivered parcel was left, e.g. "with a neighbour"; null when not known. */
export function leftAtLabel(value: unknown): string | null {
  return meaning(LEFT_AT_LABELS, value);
}

/** A person's name in Home Assistant, from the person entity; null when it isn't there. */
export function personName(
  hass: { states?: Readonly<Record<string, { attributes?: { friendly_name?: unknown } } | undefined>> } | undefined,
  personId: string,
): string | null {
  const name = hass?.states?.[personId]?.attributes?.friendly_name;
  return typeof name === "string" && name.trim() ? name.trim() : null;
}

/** Why a parcel was merged automatically, for use inside a sentence; "" without a reason. */
export function mergeReasonLabel(reason: unknown): string {
  return lookup(MERGE_REASON_LABELS, reason);
}

/**
 * Why a box's question lists an order: "delivered on the expected day" once
 * the box came, "expected the same day" before (#45).
 */
export function boxReasonLabel(reason: unknown, box: Parcel): string {
  if (reason === "same_merchant_day" || reason === "box_more") {
    return lookup(MERGE_REASON_LABELS, box.status === "delivered" ? "same_merchant_day" : "box_more");
  }
  return mergeReasonLabel(reason);
}
