/**
 * Text shown on and announced for a parcel chip: its three lines (seller,
 * carrier line, items) and the full description used as the chip's accessible
 * name and tooltip.
 */
import { estimateText, stuckText } from "./attention.ts";
import {
  formatDate,
  formatDateRange,
  formatDayTime,
  formatDayWithoutTime,
  formatWeekdayDay,
  formatWindow,
  type LocaleOptions,
} from "./format.ts";
import {
  boxCustomsLabel,
  carrierLabel,
  customsSettledLabel,
  isCustomsHold,
  parcelStatusLabel,
  parcelTitle,
  pointName,
} from "./labels.ts";
import { diffDays, localDateOf } from "./dates.ts";
import { etaRange, isActiveParcel } from "./parcels.ts";
import type { Placement } from "./placement.ts";
import { waitsAfterMiss } from "./status.ts";
import { STRINGS, fmt } from "./strings.ts";
import type { Parcel } from "./types.ts";

export interface ChipContext {
  locale: LocaleOptions;
  /** The number of packages in the box; 1 when the parcel is alone. */
  count?: number;
  /** Where the chip is in the calendar; absent in the list card. */
  placement?: Placement | null;
  continuesBefore?: boolean;
  continuesAfter?: boolean;
  /** "Possibly: …", when the items aren't known but may be a shop's parcel's. */
  possibly?: string | null;
  /** "May hold 3 orders: …", for the orders riding along with a box (#46). */
  mayHold?: string | null;
  /** "Order …54321", when another row reads the same (#49). */
  tag?: string | null;
}

export interface MetaOptions {
  locale: LocaleOptions;
  /** The number of packages in the box; 1 when the parcel is alone. */
  count?: number;
  placement?: Placement | null;
  /** Start with the status (the list card, which has no dates to show it). */
  showStatus?: boolean;
  /** Add the dates of a span over several days (the stacked layout). */
  showRange?: boolean;
  /** Add the estimated delivery of a parcel without an expected day (the list card). */
  showEstimate?: boolean;
}

/**
 * A delivery window only matters while the parcel is still on its way, and
 * not once its day has passed; a customs hold is named by what it asks.
 */
function windowText(parcel: Parcel, placement: Placement | null, locale: LocaleOptions): string | null {
  if (
    placement?.kind === "delivered" ||
    placement?.kind === "returned" ||
    placement?.kind === "late" ||
    isCustomsHold(parcel)
  ) {
    return null;
  }
  return formatWindow(parcel.window_start, parcel.window_end, locale);
}

const OLDER_DAY: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" };

/** The day a late parcel was expected: "Tue 14" within a week, else "8 Jul"; null unless late. */
function lateDate(placement: Placement | null | undefined, locale: LocaleOptions): string | null {
  if (placement?.kind !== "late" || !placement.expected) {
    return null;
  }
  return diffDays(placement.expected, placement.from) <= 6
    ? formatWeekdayDay(placement.expected, locale)
    : formatDate(placement.expected, locale, OLDER_DAY);
}

/** "Late · expected Tue 14" (or "Late · since …"), for a late placement only. */
export function lateText(placement: Placement | null | undefined, locale: LocaleOptions): string | null {
  const date = lateDate(placement, locale);
  return date && fmt(placement?.since ? STRINGS.lateSince : STRINGS.lateExpected, { date });
}

/** The accessible form of lateText, with the same date: "Late, expected Tue 14". */
function lateLabel(placement: Placement | null, locale: LocaleOptions): string | null {
  const date = lateDate(placement, locale);
  return date && fmt(placement?.since ? STRINGS.lateSinceLabel : STRINGS.lateExpectedLabel, { date });
}

/**
 * The first line of a chip that needs attention, from its first concern:
 * "Late · expected Tue 14" (the week's, when it's late there, never for a
 * customs hold), "Window missed · 13:00–14:00", "No news for 5 working days"
 * or "Delayed"; with `label`, the accessible form. Null when it needs none.
 */
function attentionLine(
  parcel: Parcel,
  placement: Placement | null,
  locale: LocaleOptions,
  label: boolean,
): string | null {
  // A customs hold carried into today isn't late: its box says what it asks.
  const late = isCustomsHold(parcel)
    ? null
    : label
      ? lateLabel(placement, locale)
      : lateText(placement, locale);
  if (late) {
    return late;
  }
  const concern = parcel.attention[0];
  switch (concern?.reason) {
    case "window_missed": {
      const window = formatWindow(concern.window_start, concern.window_end, locale);
      if (!window) {
        return label ? STRINGS.windowMissedLabel : STRINGS.windowMissed;
      }
      return fmt(label ? STRINGS.windowMissedAtLabel : STRINGS.windowMissedAt, { window });
    }
    case "late": {
      if (!concern.expected) {
        return STRINGS.lateGroup;
      }
      const date = formatDate(concern.expected, locale, OLDER_DAY);
      const template = concern.since
        ? label
          ? STRINGS.lateSinceLabel
          : STRINGS.lateSince
        : label
          ? STRINGS.lateExpectedLabel
          : STRINGS.lateExpected;
      return fmt(template, { date });
    }
    case "stuck":
      return stuckText(concern.days);
    case "delayed":
      return STRINGS.delayed;
    default:
      return null;
  }
}

/** The first line of a chip that needs attention; null when it needs none. */
export function attentionText(
  parcel: Parcel,
  placement: Placement | null | undefined,
  locale: LocaleOptions,
): string | null {
  return attentionLine(parcel, placement ?? null, locale, false);
}

/** Whether to say the carrier isn't known yet: never for another user's private parcel. */
function carrierUnknown(parcel: Parcel): boolean {
  return !parcel.restricted && carrierLabel(parcel) === null;
}

function packagesText(count: number | undefined): string | null {
  return count !== undefined && count > 1 ? fmt(STRINGS.packages, { count: String(count) }) : null;
}

/**
 * The shop, else the parcel's name in the Parcel app; null when neither is
 * known, or for another user's private parcel.
 */
export function sellerName(parcel: Parcel): string | null {
  if (parcel.restricted) {
    return null;
  }
  return clean(parcel.merchant) ?? clean(parcel.name);
}

/**
 * The first line of a chip: the shop, or the parcel's name in the Parcel app;
 * never the carrier or a tracking number.
 */
export function sellerLine(parcel: Parcel): string {
  if (parcel.restricted) {
    return STRINGS.privateParcel;
  }
  return sellerName(parcel) ?? STRINGS.unknownSeller;
}

/** "PIN 4711" while the list has the parcel's delivery PIN or pickup code. */
export function chipPin(parcel: Parcel): string | null {
  if (parcel.restricted) {
    return null;
  }
  const code = clean(parcel.pickup_code);
  return code ? fmt(STRINGS.pin, { code }) : null;
}

/**
 * The second line of a chip, e.g. "DPD · 4 packages · 13:00–14:00". The
 * carrier is the one delivering, never the shop; until an e-mail names it,
 * "Carrier not known yet" comes last, after the window. The PIN is shown
 * apart, at the end of the line (see chipPin).
 */
export function chipMeta(parcel: Parcel, options: MetaOptions): string {
  const placement = options.placement ?? null;
  const parts: string[] = [];
  const carrier = carrierLabel(parcel);
  if (carrier) {
    parts.push(carrier);
  }
  // The week's boxes show no status, but what customs ask for, they say, in
  // words a narrow column shows whole.
  if (options.showStatus || isCustomsHold(parcel)) {
    const status = options.showStatus ? parcelStatusLabel(parcel) : boxCustomsLabel(parcel);
    if (status) {
      parts.push(status);
    }
  }
  const packages = packagesText(options.count);
  if (packages) {
    parts.push(packages);
  }
  if (options.showRange && placement && placement.from !== placement.to) {
    parts.push(formatDateRange(placement.from, placement.to, options.locale));
  }
  const window = windowText(parcel, placement, options.locale);
  if (window) {
    parts.push(window);
  }
  const estimate = options.showEstimate ? estimateOf(parcel) : null;
  if (estimate) {
    parts.push(estimateText(estimate, options.locale));
  }
  if (carrierUnknown(parcel)) {
    parts.push(STRINGS.carrierNotKnown);
  }
  return parts.join(" · ");
}

/**
 * A customs hold for screen readers: "Pay customs by Fri 1 Jan", else since
 * when it's held, as "Held at customs since Sat 12 Dec"; "Customs paid" or
 * "No customs to pay". Never by a delivery window it kept.
 */
function customsLine(parcel: Parcel, since: string, locale: LocaleOptions): string {
  const customs = parcel.customs;
  const settled = customsSettledLabel(customs);
  if (settled) {
    return settled;
  }
  if (customs?.payment && customs.pay_by) {
    const date = formatDate(customs.pay_by, locale);
    return fmt(STRINGS.payCustomsBy, {
      date: customs.pay_by_typical ? `${date} (${STRINGS.typical})` : date,
    });
  }
  return fmt(customs?.payment ? STRINGS.payCustomsHeldSince : STRINGS.heldAtCustomsSince, {
    date: since,
  });
}

/** The day customs began to hold a parcel, from its status time; else `fallback`. */
function heldSince(parcel: Parcel, fallback: string, locale: LocaleOptions): string {
  const timeZone = locale.timeZone ?? Intl.DateTimeFormat().resolvedOptions().timeZone;
  const day = localDateOf(parcel.status_time, timeZone);
  return day ? formatDate(day, locale) : fallback;
}

/** The estimated delivery of a parcel without an expected day. */
function estimateOf(parcel: Parcel): Parcel["estimate"] {
  return parcel.restricted || etaRange(parcel) !== null ? null : parcel.estimate;
}

const QUANTITY = /^\d{1,3}\s*[x×]\s+/i;
const NAME_END = /\s*(?:[,;(|[]|\s[-–—]\s)/;
const MAX_NAMES = 8;

function clean(value: unknown): string | null {
  if (typeof value !== "string") {
    return null;
  }
  const text = value.replace(/\s+/g, " ").trim();
  return text ? text : null;
}

/** An item's name without a leading "2 x" or anything after a comma or bracket. */
function itemName(item: string): string {
  const name = item.replace(QUANTITY, "");
  const end = name.search(NAME_END);
  return (end > 0 ? name.slice(0, end) : name).trim() || item;
}

/** Up to three words and about 24 characters, e.g. "Lumen desk lamp". */
function shortName(item: string): string {
  const words = itemName(item).split(" ").slice(0, 3);
  while (words.length > 1 && words.join(" ").length > 24) {
    words.pop();
  }
  return words.join(" ");
}

/** The first word, or two when the first is very short, e.g. "Zeta" or "AA batteries". */
function firstWords(item: string): string {
  const words = itemName(item).split(" ");
  const first = words[0] ?? item;
  return first.length < 4 && words.length > 1 ? `${first} ${words[1]}` : first;
}

/**
 * The third line of a chip: one item in full, else the count and short names,
 * e.g. "4 items · Zeta, Brava, AA batteries, Brava". Null when no item is
 * known or the parcel is someone else's private one.
 */
export function itemsSummary(
  parcel: Pick<Parcel, "restricted" | "items"> & Partial<Pick<Parcel, "name" | "carried_orders">>,
): string | null {
  if (parcel.restricted) {
    return null;
  }
  // A box with several orders is named by them: "3 orders: Cabo, Capa, +1" (#48).
  const orders = (parcel.carried_orders ?? 0) > 1 ? clean(parcel.name ?? null) : null;
  if (orders) {
    return orders;
  }
  const items = (parcel.items ?? []).map(clean).filter((item): item is string => item !== null);
  if (items.length === 0) {
    return null;
  }
  if (items.length === 1) {
    return items[0] ?? null;
  }
  const names = items.map(items.length === 2 ? shortName : firstWords);
  const shown = names.slice(0, MAX_NAMES);
  if (names.length > MAX_NAMES) {
    shown.push("…");
  }
  return `${fmt(STRINGS.itemsCount, { count: String(items.length) })} · ${shown.join(", ")}`;
}

/**
 * A box's name split before the "+N" of its other orders, which a cut line
 * keeps: ["3 orders: Cabo USB-C 2 m; Capa;", "+1"]; null without it (#48).
 */
export function splitOrdersName(name: string): [string, string] | null {
  const match = /^(.+;)\s*(\+\d+)$/su.exec(name);
  return match?.[1] && match[2] ? [match[1], match[2]] : null;
}

/** A candidate's first item, short, with the count of the others, e.g. "Lumen lamp +2". */
function firstItem(parcel: Parcel): string | null {
  const items = (parcel.items ?? []).map(clean).filter((item): item is string => item !== null);
  const first = items[0];
  if (parcel.restricted || first === undefined) {
    return null;
  }
  const name = shortName(first);
  return items.length > 1 ? fmt(STRINGS.itemsMore, { name, count: String(items.length - 1) }) : name;
}

/**
 * The third line of a box that may be a shop's parcel its carrier's e-mails
 * don't name: "Possibly: 2 items · Lumen lamp, Brava bin", or with several
 * candidates "Possibly: Lumen lamp or Brava bin +1". Null when no
 * candidate's items are known.
 */
export function possiblyLine(candidates: readonly Parcel[]): string | null {
  const only = candidates.length === 1 ? candidates[0] : undefined;
  if (only !== undefined) {
    const items = itemsSummary(only);
    return items ? fmt(STRINGS.possibly, { items }) : null;
  }
  const names = [
    ...new Set(candidates.map(firstItem).filter((name): name is string => name !== null)),
  ];
  return names.length ? fmt(STRINGS.possibly, { items: names.join(STRINGS.possiblyOr) }) : null;
}

/**
 * Everything a chip shows, as one sentence for screen readers and the tooltip,
 * e.g. "Example Shop, carrier DPD, In transit, expected Tue 14 Jul,
 * 13:00–14:00, 2 items · Lumen lamp, Brava bin, PIN 4711, private". A parcel
 * that needs attention starts with why, as its chip does: "Late, expected Tue
 * 14". Off the calendar, an estimated delivery follows the status.
 */
export function describeParcel(parcel: Parcel, context: ChipContext): string {
  const { locale } = context;
  const placement = context.placement ?? null;
  const flag = attentionLine(parcel, placement, locale, true);
  const parts: string[] = flag ? [flag, sellerLine(parcel)] : [sellerLine(parcel)];
  const packages = packagesText(context.count);
  if (packages) {
    parts.push(packages);
  }
  const carrier = carrierLabel(parcel);
  if (carrier) {
    parts.push(fmt(STRINGS.carrierIs, { carrier }));
  } else if (carrierUnknown(parcel)) {
    parts.push(STRINGS.carrierNotKnownLabel);
  }
  const status = parcelStatusLabel(parcel);
  const day = placement ? formatDate(placement.from, locale) : "";
  switch (placement?.kind) {
    case "delivered":
      parts.push(fmt(STRINGS.deliveredOn, { date: day }));
      break;
    case "returned":
      parts.push(fmt(STRINGS.returnedOn, { date: day }));
      break;
    case "pickup": {
      const point = waitsAfterMiss(parcel) ? pointName(parcel.pickup_point) : null;
      parts.push(
        point
          ? fmt(STRINGS.waitingForPickupSince, { point, date: day })
          : fmt(STRINGS.readyForPickupSince, { date: day }),
      );
      if (waitsAfterMiss(parcel)) {
        parts.push(STRINGS.afterMissedDelivery);
      }
      break;
    }
    case "status":
      parts.push(
        isCustomsHold(parcel)
          ? customsLine(parcel, day, locale)
          : fmt(STRINGS.statusOn, { status, date: day }),
      );
      break;
    case "late":
      if (isCustomsHold(parcel)) {
        parts.push(customsLine(parcel, heldSince(parcel, day, locale), locale));
      } else if (status) {
        parts.push(status);
      }
      break;
    case "eta":
      // A hold that kept its delivery day is named by what it asks, not by
      // when it was expected.
      if (isCustomsHold(parcel)) {
        parts.push(customsLine(parcel, heldSince(parcel, day, locale), locale));
        break;
      }
      if (status) {
        parts.push(status);
      }
      parts.push(
        fmt(STRINGS.expectedOn, { date: formatDateRange(placement.from, placement.to, locale) }),
      );
      break;
    default: {
      if (status) {
        parts.push(status);
      }
      const estimate = placement ? null : estimateOf(parcel);
      if (estimate) {
        parts.push(
          fmt(STRINGS.estimatedOn, { date: formatDateRange(estimate.start, estimate.end, locale) }),
        );
      }
      break;
    }
  }
  const window = windowText(parcel, placement, locale);
  if (window) {
    parts.push(window);
  }
  const items = itemsSummary(parcel);
  if (items) {
    parts.push(items);
  } else if (context.possibly && !parcel.restricted) {
    parts.push(context.possibly);
  }
  if (context.tag && !parcel.restricted) {
    parts.push(context.tag);
  }
  if (context.mayHold && !parcel.restricted) {
    parts.push(context.mayHold);
  }
  if (!parcel.restricted) {
    if (parcel.ai) {
      parts.push(STRINGS.aiBadgeLabel);
    } else if (parcel.ai_filled) {
      parts.push(STRINGS.aiFilledLabel);
    }
    if (parcel.auto_merged) {
      parts.push(STRINGS.autoMergedLabel);
    }
    if (parcel.inferred) {
      parts.push(STRINGS.inferredLabel);
    }
    if (parcel.awaiting_number) {
      parts.push(STRINGS.awaitingNumberLabel);
    }
    const pin = chipPin(parcel);
    if (pin) {
      parts.push(pin);
    } else if (parcel.has_code) {
      parts.push(STRINGS.hasCode);
    }
  }
  if (parcel.private || parcel.restricted) {
    parts.push(STRINGS.privateLabel);
  }
  if (context.continuesBefore) {
    parts.push(STRINGS.continuesBefore);
  }
  if (context.continuesAfter) {
    parts.push(STRINGS.continuesAfter);
  }
  return parts.join(", ");
}

/**
 * "…12345": the last five letters or digits of a long tracking or order
 * number, with any "_" among them, e.g. "…4Ef5_1".
 */
export function numberTail(value: string | null | undefined): string | null {
  const text = value?.trim();
  if (!text) {
    return null;
  }
  if (text.length <= 6) {
    return text;
  }
  const kept = text.replace(/[^0-9a-z_]/gi, "");
  let tail = "";
  let count = 0;
  for (let index = kept.length - 1; index >= 0 && count < 5; index -= 1) {
    const char = kept.charAt(index);
    tail = char + tail;
    if (char !== "_") {
      count += 1;
    }
  }
  return `…${tail.replace(/^_+/, "")}`;
}

export interface CandidateLines {
  /** The shop. */
  title: string;
  /** The status, with the day and time it arrived or the expected days and window. */
  when: string;
  /** The carrier with the tails of the tracking and order numbers. */
  carrier: string;
  /** The items summary; null when the items aren't known. */
  items: string | null;
  /** Who wrote about it, e.g. "2 e-mails from DHL"; null when that isn't shown. */
  emails: string | null;
  /** What to show instead of the items when they aren't known, and why. */
  noItems: string;
}

const MAX_SENDERS = 3;

function sendersLine(parcel: Parcel): string | null {
  const senders = parcel.restricted ? [] : (parcel.senders ?? []);
  if (!senders.length) {
    return null;
  }
  const parts = senders.slice(0, MAX_SENDERS).map((sender) => {
    const update = sender.source !== "email";
    const one = sender.count <= 1;
    const template = update
      ? one
        ? STRINGS.candidateUpdate
        : STRINGS.candidateUpdates
      : one
        ? STRINGS.candidateEmail
        : STRINGS.candidateEmails;
    return fmt(template, { count: String(sender.count), name: sender.name });
  });
  if (senders.length > MAX_SENDERS) {
    parts.push(fmt(STRINGS.candidateMore, { count: String(senders.length - MAX_SENDERS) }));
  }
  return parts.join(", ");
}

/** Why the items aren't known: carriers and tracking services never list them. */
function noItemsText(parcel: Parcel): string {
  const senders = parcel.restricted ? [] : (parcel.senders ?? []);
  const tracking = (sender: Parcel["senders"][number]): boolean => sender.source !== "email";
  if (senders.length && senders.every(tracking)) {
    return STRINGS.trackingNoItems;
  }
  if (senders.some((sender) => sender.carrier) && senders.every((s) => s.carrier || tracking(s))) {
    return STRINGS.carrierEmailsNoItems;
  }
  return STRINGS.itemsNotKnown;
}

/** When a closed parcel arrived: its day and time, the day alone when the time isn't known. */
function closedWhen(parcel: Parcel, locale: LocaleOptions): string | null {
  const at = parcel.delivered_at ?? parcel.status_time;
  const undated = parcel.delivered_at ? parcel.delivered_undated : parcel.status_undated;
  const timeless = parcel.delivered_at ? parcel.delivered_timeless : parcel.status_timeless;
  if (undated) {
    return (timeless && formatDayWithoutTime(at, locale)) || STRINGS.dateNotKnownInline;
  }
  if (!parcel.inferred) {
    const dayTime = formatDayTime(at, locale);
    if (dayTime) {
      return dayTime;
    }
  }
  const timeZone = locale.timeZone ?? Intl.DateTimeFormat().resolvedOptions().timeZone;
  const day = localDateOf(at, timeZone);
  return day ? formatDateRange(day, day, locale) : null;
}

/**
 * "Amazon's tracking: delivered Wed 10 Jun at 10:27 · <town>": when and where
 * Amazon's tracking says a shipment was delivered; null without it.
 */
export function amazonTrackingLine(parcel: Parcel, locale: LocaleOptions): string | null {
  const tracking = parcel.amazon_tracking;
  if (!tracking) {
    return null;
  }
  const when = tracking.timeless
    ? formatDayWithoutTime(tracking.delivered, locale)
    : formatDayTime(tracking.delivered, locale);
  if (!when) {
    return null;
  }
  return tracking.place
    ? fmt(STRINGS.amazonTrackingAt, { when, place: tracking.place })
    : fmt(STRINGS.amazonTracking, { when });
}

/** What tells one parcel from another in the merge picker and merge suggestions. */
export function candidateLines(parcel: Parcel, locale: LocaleOptions): CandidateLines {
  const when: (string | null)[] = [parcelStatusLabel(parcel)];
  if (isActiveParcel(parcel)) {
    const eta = etaRange(parcel);
    when.push(
      eta ? formatDateRange(eta.start, eta.end, locale) : null,
      formatWindow(parcel.window_start, parcel.window_end, locale),
    );
  } else {
    when.push(closedWhen(parcel, locale));
  }
  const carrier = [carrierLabel(parcel) ?? STRINGS.carrierNotKnown];
  const number = numberTail(parcel.tracking_number);
  if (number) {
    carrier.push(fmt(STRINGS.numberTail, { tail: number }));
  }
  const order = numberTail(parcel.order_numbers[0]);
  if (order) {
    carrier.push(fmt(STRINGS.orderTail, { tail: order }));
  }
  return {
    title: sellerLine(parcel),
    when: when.filter(Boolean).join(" · "),
    carrier: carrier.join(" · "),
    items: itemsSummary(parcel),
    emails: sendersLine(parcel),
    noItems: noItemsText(parcel),
  };
}

/** "today", "tomorrow" or the date of a calendar day. */
function dayText(day: string, today: string, locale: LocaleOptions): string {
  if (today && day === today) {
    return STRINGS.dayToday;
  }
  if (today && diffDays(today, day) === 1) {
    return STRINGS.dayTomorrow;
  }
  return formatDateRange(day, day, locale);
}

/** A package by its carrier and the end of its number, "Correos Express …0011" (#46). */
export function packageName(parcel: Parcel): string {
  const carrier = carrierLabel(parcel);
  const number = numberTail(parcel.tracking_number);
  if (carrier && number) {
    return `${carrier} ${number}`;
  }
  return carrier ?? number ?? parcelTitle(parcel);
}

/**
 * An order as a question about its package names it: its first item and
 * the end of its order number, "Caderno Exemplo A5 · Order #7502", as its
 * Undo does; else its title (#54).
 */
export function orderName(parcel: Parcel): string {
  if (parcel.restricted) {
    return parcelTitle(parcel);
  }
  const item = parcel.items.find((name) => name.trim() !== "")?.trim();
  const tail = numberTail(parcel.order_numbers[0]);
  const shown = [item, tail ? fmt(STRINGS.orderTail, { tail }) : null].filter(
    (value): value is string => Boolean(value),
  );
  return shown.length ? shown.join(" · ") : parcelTitle(parcel);
}

/**
 * Whether a question names its package by carrier and number and its orders
 * by item and number: one whose package goes by the shop's name, as its
 * orders do, because the carrier's e-mails name the shop (#54).
 */
export function namesPackage(reason: string): boolean {
  return reason === "same_merchant";
}

/** The order and the package of such a question, whichever is shown (#54). */
export function orderAndPackage(one: Parcel, other: Parcel): { order: string; box: string } {
  const [box, order] = one.tracking_number || !other.tracking_number ? [one, other] : [other, one];
  return { order: orderName(order), box: packageName(box) };
}

/**
 * A package as merging may mix it up with another: "DPD …00212, due Tue 29
 * Dec", "CTT …721PT, delivered today"; without a number, its order's tail;
 * without a carrier, only the number, "…40001".
 */
export function packageLine(parcel: Parcel, locale: LocaleOptions, today: string): string {
  const carrier = carrierLabel(parcel);
  const number = numberTail(parcel.tracking_number);
  const order = numberTail(parcel.order_numbers[0]);
  const orderLine = order ? fmt(STRINGS.orderTail, { tail: order }) : null;
  let line = carrier ?? STRINGS.carrierNotKnown;
  if (number) {
    line = carrier ? `${carrier} ${number}` : number;
  } else if (orderLine) {
    line = carrier ? `${carrier} · ${orderLine}` : orderLine;
  }
  const timeZone = locale.timeZone ?? Intl.DateTimeFormat().resolvedOptions().timeZone;
  const delivered = parcel.status === "delivered" && !parcel.delivered_undated;
  const day = delivered ? localDateOf(parcel.delivered_at, timeZone) : null;
  if (day) {
    return `${line}, ${fmt(STRINGS.packageDelivered, { date: dayText(day, today, locale) })}`;
  }
  const eta = isActiveParcel(parcel) ? etaRange(parcel) : null;
  if (!eta) {
    return line;
  }
  const date =
    eta.start === eta.end ? dayText(eta.start, today, locale) : formatDateRange(eta.start, eta.end, locale);
  return `${line}, ${fmt(STRINGS.packageDue, { date })}`;
}

/** The candidate on one line, for its accessible name and the merge suggestion's button. */
export function candidateLabel(parcel: Parcel, locale: LocaleOptions): string {
  const lines = candidateLines(parcel, locale);
  return [lines.title, lines.items, lines.carrier, lines.when].filter(Boolean).join(" · ");
}

const MAX_ALSO = 3;

/**
 * The other orders a delivery whose items aren't known could also be, e.g.
 * "Could also be: Lumen desk lamp +1 (order …00002); Garden hose". Null
 * without any.
 */
export function couldAlsoBe(others: readonly Parcel[]): string | null {
  const entries = others.slice(0, MAX_ALSO).map((parcel) => {
    const items = firstItem(parcel) ?? sellerLine(parcel);
    const tail = numberTail(parcel.order_numbers[0]);
    return tail ? fmt(STRINGS.couldAlsoBeOrder, { items, tail }) : items;
  });
  if (!entries.length) {
    return null;
  }
  if (others.length > MAX_ALSO) {
    entries.push(fmt(STRINGS.candidateMore, { count: String(others.length - MAX_ALSO) }));
  }
  return fmt(STRINGS.couldAlsoBe, { list: entries.join("; ") });
}
