/**
 * Parcels that need attention, as the integration tells (see its
 * attention.py), and estimated deliveries: who needs attention, how many, and
 * the words the cards and the details use for them.
 */
import { compareYmd } from "./dates.ts";
import { EXPECTED_FORMAT } from "./facts.ts";
import { formatDate, formatDateRange, formatDayTime, formatWindow, type LocaleOptions } from "./format.ts";
import { carrierLabel } from "./labels.ts";
import { placeParcel, type PlacementContext } from "./placement.ts";
import { STRINGS, fmt } from "./strings.ts";
import type { Concern, Estimate, Parcel } from "./types.ts";

/**
 * Whether a parcel needs attention: the integration says why, or it's late by
 * the week's rules (as the integration would say once its day has turned).
 */
export function needsAttention(parcel: Parcel, context: PlacementContext): boolean {
  return parcel.attention.length > 0 || placeParcel(parcel, context)?.kind === "late";
}

/** How many of the parcels need attention, the packages of a shipment counting once. */
export function attentionCount(parcels: readonly Parcel[], context: PlacementContext): number {
  const boxes = new Set<string>();
  for (const parcel of parcels) {
    if (needsAttention(parcel, context)) {
      boxes.add(parcel.shipment_group ?? parcel.id);
    }
  }
  return boxes.size;
}

/**
 * The parcels that need attention after a day, the packages of a shipment
 * counting once, and the first day one of them shows on: those a week's
 * Needs attention leaves for a later week.
 */
export function attentionAfter(
  parcels: readonly Parcel[],
  day: string,
  context: PlacementContext,
): { count: number; first: string } | null {
  const boxes = new Set<string>();
  let first: string | null = null;
  for (const parcel of parcels) {
    const placement = placeParcel(parcel, context);
    if (!placement || compareYmd(placement.from, day) <= 0 || !needsAttention(parcel, context)) {
      continue;
    }
    boxes.add(parcel.shipment_group ?? parcel.id);
    if (first === null || compareYmd(placement.from, first) < 0) {
      first = placement.from;
    }
  }
  return first === null ? null : { count: boxes.size, first };
}

/** "No news for 5 working days". */
export function stuckText(days: number | null): string {
  if (days === null) {
    return STRINGS.stuckNoDays;
  }
  return days === 1 ? STRINGS.stuckOne : fmt(STRINGS.stuckDays, { count: String(days) });
}

/** What the details say of a concern, e.g. "It was expected Tue 14 Jul and isn't delivered yet." */
export function concernNotice(concern: Concern, locale: LocaleOptions): string {
  switch (concern.reason) {
    case "window_missed": {
      const window = formatWindow(concern.window_start, concern.window_end, locale);
      return window ? fmt(STRINGS.noticeWindowMissed, { window }) : STRINGS.windowMissedLabel;
    }
    case "late": {
      if (!concern.expected) {
        return STRINGS.lateGroup;
      }
      const date = formatDate(concern.expected, locale, EXPECTED_FORMAT);
      return fmt(concern.since ? STRINGS.noticeLateSince : STRINGS.noticeLate, { date });
    }
    case "stuck": {
      const stuck = stuckText(concern.days);
      const when = formatDayTime(concern.last_news, locale);
      return when ? fmt(STRINGS.noticeStuck, { stuck, when }) : fmt(STRINGS.noticeStuckNoWhen, { stuck });
    }
    case "delayed": {
      const when = formatDayTime(concern.at, locale);
      return when ? fmt(STRINGS.noticeDelayed, { when }) : STRINGS.noticeDelayedNoWhen;
    }
  }
}

/** "Estimated Tue 15 – Thu 17 Dec". */
export function estimateText(
  estimate: Estimate,
  locale: LocaleOptions,
  format?: Intl.DateTimeFormatOptions,
): string {
  return fmt(STRINGS.estimated, { date: formatDateRange(estimate.start, estimate.end, locale, format) });
}

function estimateDays({ low, high }: Estimate): string {
  if (low !== high) {
    return fmt(STRINGS.estimateDayRange, { low: String(low), high: String(high) });
  }
  if (low === 0) {
    return STRINGS.estimateSameDay;
  }
  return low === 1 ? STRINGS.estimateOneDay : fmt(STRINGS.estimateDays, { count: String(low) });
}

/**
 * Where an estimate comes from, e.g. "From 6 earlier deliveries by DPD from
 * this shop, which mostly took 2–4 working days after shipping."
 */
export function estimateReason(estimate: Estimate, parcel: Parcel): string {
  const count = String(estimate.samples);
  const carrier = carrierLabel(parcel) ?? STRINGS.estimateThisCarrier;
  const deliveries =
    estimate.scope === "shop_carrier"
      ? fmt(STRINGS.estimateShopCarrier, { count, carrier })
      : estimate.scope === "carrier"
        ? fmt(STRINGS.estimateCarrier, { count, carrier })
        : fmt(STRINGS.estimateShop, { count });
  const after = estimate.basis === "ordered" ? STRINGS.estimateAfterOrder : STRINGS.estimateAfterShipping;
  return fmt(STRINGS.estimateReason, { deliveries, days: estimateDays(estimate), after });
}
