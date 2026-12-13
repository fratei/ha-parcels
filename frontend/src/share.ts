/**
 * Text built from what the page knows of a parcel: to share it, to ask the
 * shop or the carrier about one shown delivered, and what customs hold it
 * for. Nothing here sends anything.
 */
import { EXPECTED_FORMAT, laterCollectDay } from "./facts.ts";
import { formatDate, formatDateRange, formatDateTime, formatWindow, type LocaleOptions } from "./format.ts";
import { carrierLabel, customsSettledLabel, leftAtLabel, parcelTitle, statusLabel } from "./labels.ts";
import { etaRange, isWaiting } from "./parcels.ts";
import { waitsAfterMiss } from "./status.ts";
import { STRINGS, fmt } from "./strings.ts";
import type { CustomsHold, Parcel } from "./types.ts";

/** What a shared text includes besides the parcel's news. */
export interface ShareChoice {
  number: boolean;
  /** The PIN or pickup code, given only when chosen. */
  code: string | null;
}

/**
 * Whether the viewer may share a parcel: one it may see, and a private one
 * only by its owners, who alone may see it.
 */
export function canShare(parcel: Parcel): boolean {
  return !parcel.restricted && (!parcel.private || parcel.owners.length > 0);
}

/** "€6.75" in the user's language; the amount as given when its currency can't be named. */
export function amountText(
  amount: string | null,
  currency: string | null,
  locale: LocaleOptions,
): string | null {
  const value = Number(amount);
  if (!amount || !Number.isFinite(value)) {
    return null;
  }
  if (!currency) {
    return amount;
  }
  try {
    return new Intl.NumberFormat(locale.language, { style: "currency", currency }).format(value);
  } catch {
    return `${amount} ${currency}`;
  }
}

/**
 * "Pay €6.75 by Wed 15 Jul 2026 (typical)", or "Held at customs" when nothing
 * is asked, "Customs paid" or "No customs to pay" once its notice says so.
 */
export function customsText(customs: CustomsHold, locale: LocaleOptions): string {
  const settled = customsSettledLabel(customs);
  if (settled) {
    return settled;
  }
  if (!customs.payment) {
    return STRINGS.customsHeld;
  }
  const amount = amountText(customs.amount, customs.currency, locale);
  const date = customs.pay_by
    ? `${formatDate(customs.pay_by, locale, EXPECTED_FORMAT)}${customs.pay_by_typical ? ` (${STRINGS.typical})` : ""}`
    : null;
  if (amount && date) {
    return fmt(STRINGS.customsPayAmountBy, { amount, date });
  }
  if (amount) {
    return fmt(STRINGS.customsPayAmount, { amount });
  }
  return date ? fmt(STRINGS.customsPayBy, { date }) : STRINGS.customsPay;
}

/** A code as a screen reader should say it at a counter: "4 8 2 9 1 3", one character at a time. */
export function spelledOut(code: string): string {
  return [...code.replace(/\s+/g, "")].join(" ");
}

/** Where to pay when Parcels has no payment page: the carrier's own site or app. */
export function payThroughText(parcel: Parcel): string {
  const carrier = carrierLabel(parcel);
  return carrier ? fmt(STRINGS.payThrough, { carrier }) : STRINGS.payThroughCarrier;
}

function newsLine(parcel: Parcel, locale: LocaleOptions): string {
  const window = formatWindow(parcel.window_start, parcel.window_end, locale);
  if (parcel.customs) {
    return customsText(parcel.customs, locale);
  }
  if (parcel.status === "delivered" && parcel.delivered_at && !parcel.delivered_undated) {
    return `${statusLabel(parcel.status)} · ${formatDateTime(parcel.delivered_at, locale)}`;
  }
  if (waitsAfterMiss(parcel)) {
    // Its point has a line of its own.
    return `${STRINGS.waitingForPickup} · ${STRINGS.afterMissedDelivery}`;
  }
  const eta = etaRange(parcel);
  if (parcel.status === "out_for_delivery" || isWaiting(parcel) || !eta) {
    return window ? `${statusLabel(parcel.status)} · ${window}` : statusLabel(parcel.status);
  }
  const expected = fmt(STRINGS.shareExpected, {
    date: formatDateRange(eta.start, eta.end, locale, EXPECTED_FORMAT),
  });
  return window ? `${expected} · ${window}` : expected;
}

/**
 * A parcel as text to share: its name and carrier, its news, its pickup
 * point, from which day it can be collected while that's later than `today`
 * and its last day to collect, and the tracking number and code when
 * chosen. Days are written in full, as the text may be read another day.
 */
export function shareText(
  parcel: Parcel,
  choice: ShareChoice,
  locale: LocaleOptions,
  today = "",
): string {
  const name = parcelTitle(parcel);
  const carrier = carrierLabel(parcel);
  const lines = [carrier && carrier !== name ? `${name} · ${carrier}` : name, newsLine(parcel, locale)];
  if (parcel.pickup_point) {
    lines.push(fmt(STRINGS.shareAt, { place: parcel.pickup_point }));
  }
  const from = laterCollectDay(parcel, today);
  if (from) {
    lines.push(fmt(STRINGS.shareCollectFrom, { date: formatDate(from, locale, EXPECTED_FORMAT) }));
  }
  if (parcel.collect_by) {
    const date = formatDate(parcel.collect_by, locale, EXPECTED_FORMAT);
    lines.push(
      fmt(STRINGS.shareCollectBy, {
        date: parcel.collect_by_typical ? `${date} (${STRINGS.typical})` : date,
      }),
    );
  }
  const number = parcel.tracking_number?.trim();
  if (choice.number && number) {
    lines.push(`${STRINGS.trackingNumber}: ${number}`);
  }
  if (choice.code?.trim()) {
    lines.push(`${STRINGS.pickupCode}: ${choice.code.trim()}`);
  }
  return lines.join("\n");
}

/**
 * A message for the shop or the carrier about a parcel shown delivered that
 * didn't arrive: when it was delivered and where it was left, its orders,
 * carrier and tracking number, from what the page knows.
 */
export function notReceivedText(parcel: Parcel, locale: LocaleOptions): string {
  const shop = parcel.merchant?.trim() || null;
  const orders = parcel.order_numbers.filter((order) => order.trim()).join(", ");
  let what: string;
  if (orders && shop) {
    what = fmt(STRINGS.notReceivedOrder, { orders, shop });
  } else if (orders) {
    what = fmt(STRINGS.notReceivedOrderNoShop, { orders });
  } else {
    what = shop ? fmt(STRINGS.notReceivedShop, { shop }) : STRINGS.notReceivedParcel;
  }
  let when = "";
  if (parcel.delivered_at && !parcel.delivered_undated) {
    when = fmt(STRINGS.notReceivedWhen, { when: formatDateTime(parcel.delivered_at, locale) });
  }
  const where = leftAtLabel(parcel.left_at);
  if (where) {
    when += fmt(STRINGS.notReceivedLeft, { where });
  }
  const lines = [STRINGS.notReceivedHello, "", fmt(STRINGS.notReceivedSays, { what, when })];
  const carrier = carrierLabel(parcel);
  const number = parcel.tracking_number?.trim();
  if (carrier || number) {
    lines.push("");
  }
  if (carrier) {
    lines.push(fmt(STRINGS.notReceivedCarrier, { carrier }));
  }
  if (number) {
    lines.push(fmt(STRINGS.notReceivedNumber, { number }));
  }
  lines.push("", STRINGS.notReceivedAsk);
  return lines.join("\n");
}
