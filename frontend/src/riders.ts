/**
 * Orders riding along with a package of their day (#46).
 *
 * Shops pack orders together, and carriers' e-mails don't name them: an
 * order Parcels can't tie to a package may still be in one that comes the
 * same day. The integration says which of the day's packages may hold each
 * order (`Parcel.rides_with`), worked out on what the viewer may see in
 * full, as the notifications count them. The cards fold such an order into
 * the row of one of those packages when it shows in the same view on that
 * day: the order has no row of its own there, and the package's row says it
 * may hold it. An order none of whose packages shows there keeps its row, so
 * no order is ever hidden. Nothing here changes an order's status.
 */
import { localDateOf } from "./dates.ts";
import { byId } from "./groups.ts";
import { statusRank } from "./status.ts";
import { STRINGS, fmt } from "./strings.ts";
import type { Parcel } from "./types.ts";

/** As a box is named by the orders it carries (#48): two names, then "+N". */
const SHOWN = 2;
const SEP = "; ";

/** Whether a parcel rides along with a package on its day. */
export function isRider(parcel: Parcel): boolean {
  return parcel.rides_with.length > 0 && !parcel.restricted;
}

/** The day an order rides along: the day it came, else today. */
export function ridingDay(parcel: Parcel, today: string, timeZone: string): string | null {
  if (parcel.status !== "delivered") {
    return today;
  }
  return localDateOf(parcel.delivered_at, timeZone) ?? localDateOf(parcel.status_time, timeZone);
}

/** A row of packages: one parcel, or the packages of a shipment shown as one box. */
export interface Holder {
  members: readonly Parcel[];
}

export interface Folded {
  /** The orders riding along with each box, by the box's index. */
  riders: Parcel[][];
  /** The orders folded into a box, by ID: they have no row of their own. */
  folded: Set<string>;
}

function compareText(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

/** Named orders first, by name, then by ID: the row names the first ones. */
function compareRiders(a: Parcel, b: Parcel): number {
  const nameA = orderLabel(a)?.toLowerCase() ?? null;
  const nameB = orderLabel(b)?.toLowerCase() ?? null;
  if (nameA === null || nameB === null) {
    return Number(nameA === null) - Number(nameB === null) || byId(a, b);
  }
  return compareText(nameA, nameB) || byId(a, b);
}

/**
 * Folds the orders riding along into the boxes shown that may hold them, on
 * the day each rides along: `shows(box, day)` tells whether a box shows on a
 * day. An order several shown boxes may hold rides with each of them.
 */
export function foldRiders<T extends Holder>(
  boxes: readonly T[],
  orders: readonly Parcel[],
  shows: (box: T, day: string) => boolean,
  today: string,
  timeZone: string,
): Folded {
  const byMember = new Map<string, number[]>();
  boxes.forEach((box, index) => {
    for (const member of box.members) {
      const found = byMember.get(member.id);
      if (found) {
        found.push(index);
      } else {
        byMember.set(member.id, [index]);
      }
    }
  });
  const riders: Parcel[][] = boxes.map(() => []);
  const folded = new Set<string>();
  for (const order of orders) {
    if (!isRider(order)) {
      continue;
    }
    const day = ridingDay(order, today, timeZone);
    if (day === null) {
      continue;
    }
    const holding = new Set<number>();
    for (const packageId of order.rides_with) {
      for (const index of byMember.get(packageId) ?? []) {
        const box = boxes[index];
        if (box && shows(box, day)) {
          holding.add(index);
        }
      }
    }
    for (const index of holding) {
      riders[index]?.push(order);
      folded.add(order.id);
    }
  }
  for (const list of riders) {
    list.sort(compareRiders);
  }
  return { riders, folded };
}

/** What a package's row calls an order that may ride in it; null when nothing is known. */
export function orderLabel(parcel: Parcel): string | null {
  const label = parcel.order_label?.replace(/\s+/gu, " ").trim();
  return label || null;
}

/**
 * How the orders riding along with a box stand against it, where it
 * matters (#46 review): "out" while some are out for delivery and the box
 * isn't yet, "unconfirmed" once the box came and some didn't say they came;
 * with how many.
 */
export interface RidersState {
  state: "out" | "unconfirmed" | null;
  count: number;
}

/**
 * Whether a box shows as out for delivery before its own news says so: an
 * order out for delivery rides with it alone (#46 review 3). In doubt, it's
 * coming now; one order doesn't make every box of the day "out".
 */
export function liftsBox(box: Pick<Parcel, "status">, riders: readonly Parcel[]): boolean {
  return (
    statusRank(box.status) < statusRank("out_for_delivery") &&
    riders.some((rider) => rider.status === "out_for_delivery" && rider.rides_with.length === 1)
  );
}

export function ridersState(box: Pick<Parcel, "status">, riders: readonly Parcel[]): RidersState {
  if (box.status === "delivered") {
    const count = riders.filter((rider) => rider.status !== "delivered").length;
    return { state: count ? "unconfirmed" : null, count };
  }
  if (statusRank(box.status) < statusRank("out_for_delivery")) {
    const count = riders.filter((rider) => rider.status === "out_for_delivery").length;
    return { state: count ? "out" : null, count };
  }
  return { state: null, count: 0 };
}

export interface HoldLineOptions {
  /** The box: once it came, its orders "may have" been in it. */
  box?: Pick<Parcel, "status">;
  /** The box's own line names what it carries: the others are "more". */
  more?: boolean;
  /** Only how many, for a narrow column. */
  short?: boolean;
  /** For screen readers: "and 5 more" for "+5". */
  spoken?: boolean;
}

/**
 * A box's line for the orders it may hold, named as a box is by the orders
 * it carries (#48): "May hold 3 orders: Cabo USB-C 2 m; Capa; +1", or "May
 * hold 2 orders" when none is named; "May hold 4 more: …" under what it
 * carries. Where their status matters it says so: "May hold 3 orders, out
 * for delivery: …" before the box is out, "May have held 2 orders, not
 * confirmed: …" once it came (#46 review), naming only those not confirmed
 * once some are; in short, "May hold 3 · 1 out" (#46 review 3). Null
 * without any.
 */
export function mayHoldLine(riders: readonly Parcel[], options: HoldLineOptions = {}): string | null {
  if (!riders.length) {
    return null;
  }
  const count = riders.length;
  const came = options.box?.status === "delivered";
  const verb = came ? STRINGS.heldVerb : STRINGS.holdVerb;
  const more = options.more ? fmt(STRINGS.holdMore, { count: String(count) }) : null;
  const { state, count: some } = options.box
    ? ridersState(options.box, riders)
    : { state: null, count: 0 };
  if (options.short && state) {
    // What fits a narrow column: "May hold 3 · 1 out" (#46 review 3).
    return fmt(STRINGS.holdShort, {
      line: fmt(verb, { orders: more ?? String(count) }),
      state: fmt(state === "out" ? STRINGS.holdShortOut : STRINGS.holdUnconfirmedSome, {
        count: String(some),
      }),
    });
  }
  const orders =
    more ??
    (count === 1 ? STRINGS.holdOrdersOne : fmt(STRINGS.holdOrdersMany, { count: String(count) }));
  let line = fmt(verb, { orders });
  if (state) {
    const all = some === count;
    const words =
      state === "out"
        ? all
          ? STRINGS.holdOut
          : fmt(STRINGS.holdOutSome, { count: String(some) })
        : all
          ? STRINGS.holdUnconfirmed
          : fmt(STRINGS.holdUnconfirmedSome, { count: String(some) });
    line = fmt(STRINGS.holdState, { line, state: words });
  }
  if (options.short) {
    return line;
  }
  // Once some came, it names only those that didn't (#46 review 3).
  const named =
    state === "unconfirmed" && some < count
      ? riders.filter((rider) => rider.status !== "delivered")
      : riders;
  const names = named
    .map(orderLabel)
    .filter((name): name is string => name !== null)
    .slice(0, SHOWN);
  if (!names.length) {
    return line;
  }
  const rest = named.length - names.length;
  const others = options.spoken
    ? fmt(STRINGS.holdRestSpoken, { count: String(rest) })
    : `+${rest}`;
  return `${line}: ${names.join(SEP)}${rest ? `${SEP}${others}` : ""}`;
}

/** The orders riding along with a package, as its details list them. */
export function ridersOf(parcels: readonly Parcel[], parcel: Parcel): Parcel[] {
  if (parcel.restricted) {
    return [];
  }
  return parcels
    .filter((other) => isRider(other) && other.rides_with.includes(parcel.id))
    .sort(compareRiders);
}

/** The packages an order may be in, as its details name them. */
export function holdersOf(parcels: readonly Parcel[], parcel: Parcel): Parcel[] {
  if (!isRider(parcel)) {
    return [];
  }
  const ids = new Set(parcel.rides_with);
  return parcels.filter((other) => ids.has(other.id) && !other.restricted).sort(byId);
}
