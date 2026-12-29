/**
 * Two orders of the same product read the same on the page: the same shop
 * and items (#49). Among the rows shown together, each such row gets the
 * end of its order number, else of its tracking number, "Order …54321", to
 * tell them apart. Rows whose names don't collide get nothing, and neither
 * does someone else's private parcel, whose numbers the page doesn't show.
 */
import { itemsSummary, numberTail, sellerLine } from "./describe.ts";
import { boxParcel } from "./groups.ts";
import { STRINGS, fmt } from "./strings.ts";
import type { Parcel } from "./types.ts";

/** A row: a parcel, or the packages of a shipment shown as one box. */
export interface TwinRow {
  parcel: Parcel;
  members?: readonly Parcel[];
}

/** What a row reads as: its shop and its items. */
function nameOf(parcel: Parcel): string {
  return `${sellerLine(parcel)}\n${itemsSummary(parcel) ?? ""}`.normalize("NFC").toLocaleLowerCase();
}

/** The ends of its order number and of its tracking number, as the page writes them. */
function tagsOf(parcel: Parcel): string[] {
  const order = numberTail(parcel.order_numbers[0]);
  const number = numberTail(parcel.tracking_number);
  return [
    ...(order ? [fmt(STRINGS.orderTail, { tail: order })] : []),
    ...(number ? [fmt(STRINGS.numberTail, { tail: number })] : []),
  ];
}

/**
 * The tag of each row that reads the same as another, by the ID of the
 * row's parcel: the first of its tags that no other such row has.
 */
export function twinTags(rows: readonly TwinRow[]): Map<string, string> {
  const groups = new Map<string, Parcel[]>();
  for (const row of rows) {
    const shown = boxParcel(row.parcel, row.members ?? [row.parcel]);
    if (shown.restricted) {
      continue;
    }
    const key = nameOf(shown);
    groups.set(key, [...(groups.get(key) ?? []), shown]);
  }
  const found = new Map<string, string>();
  for (const group of groups.values()) {
    if (group.length < 2) {
      continue;
    }
    const tags = group.map(tagsOf);
    group.forEach((parcel, index) => {
      const own = tags[index] ?? [];
      const tag = own.find((candidate) =>
        tags.every((other, at) => at === index || !other.includes(candidate)),
      );
      if (tag) {
        found.set(parcel.id, tag);
      }
    });
  }
  return found;
}
