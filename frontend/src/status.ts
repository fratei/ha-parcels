import type { Parcel, ParcelStatus } from "./types.ts";

const GREY = "var(--secondary-text-color, #727272)";
const BLUE = "var(--info-color, #039be5)";
const ORANGE = "var(--warning-color, #ffa600)";
const GREEN = "var(--success-color, #43a047)";
const RED = "var(--error-color, #db4437)";
const PURPLE = "var(--purple-color, #926bc7)";

export const STATUS_COLORS: Readonly<Record<ParcelStatus, string>> = {
  ordered: GREY,
  shipped: BLUE,
  in_transit: BLUE,
  out_for_delivery: ORANGE,
  delivered: GREEN,
  attempted: RED,
  exception: RED,
  ready_for_pickup: PURPLE,
  returned: GREY,
  cancelled: GREY,
};

/** The icon of each status, as on the lock screen (ICONS in notifier.py). */
const STATUS_ICONS: Readonly<Partial<Record<ParcelStatus, string>>> = {
  ordered: "mdi:cart-outline",
  shipped: "mdi:truck-fast",
  in_transit: "mdi:truck-fast",
  out_for_delivery: "mdi:truck-delivery",
  delivered: "mdi:package-check",
  ready_for_pickup: "mdi:storefront",
  attempted: "mdi:alert-circle-outline",
  exception: "mdi:alert-circle-outline",
};

/** A missed delivery the carrier took to a pickup point, where it waits (the server's `waiting`). */
export function waitsAfterMiss(parcel: Pick<Parcel, "status"> & { waiting?: boolean }): boolean {
  return parcel.status === "attempted" && parcel.waiting === true;
}

/**
 * The status a parcel shows as, by its colour and icon: a missed delivery
 * waiting at a pickup point shows as one ready for pickup, as Parcels counts it.
 */
export function shownStatus(parcel: Pick<Parcel, "status"> & { waiting?: boolean }): ParcelStatus {
  return waitsAfterMiss(parcel) ? "ready_for_pickup" : parcel.status;
}

/** The icon of a status; others get a closed parcel, as on the lock screen. */
export function statusIcon(status: string): string {
  return (
    (Object.hasOwn(STATUS_ICONS, status) ? STATUS_ICONS[status as ParcelStatus] : undefined) ??
    "mdi:package-variant-closed"
  );
}

/** CSS colour (an HA theme variable with a fallback) for a status; unknown statuses are grey. */
export function statusColor(status: string): string {
  return Object.hasOwn(STATUS_COLORS, status) ? STATUS_COLORS[status as ParcelStatus] : GREY;
}

/** Progress of a status, as STATUS_RANK in const.py; unknown statuses rank first. */
const STATUS_RANK: Readonly<Record<ParcelStatus, number>> = {
  ordered: 0,
  shipped: 1,
  in_transit: 2,
  exception: 2,
  attempted: 3,
  out_for_delivery: 3,
  ready_for_pickup: 3,
  delivered: 4,
  returned: 4,
  cancelled: 4,
};

export function statusRank(status: string): number {
  return Object.hasOwn(STATUS_RANK, status) ? STATUS_RANK[status as ParcelStatus] : 0;
}

const TERMINAL: ReadonlySet<string> = new Set(["delivered", "returned", "cancelled"]);

/** True for statuses where the parcel is still on its way (not delivered, returned or cancelled). */
export function isActiveStatus(status: string): boolean {
  return !TERMINAL.has(status);
}
