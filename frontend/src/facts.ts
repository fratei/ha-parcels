/**
 * The rows of the details dialog that join several fields, as text, so that
 * they can be tested without rendering the dialog.
 */
import {
  formatDate,
  formatDateTime,
  formatDayWithoutTime,
  MEDIUM_DATE,
  type LocaleOptions,
} from "./format.ts";
import { isCustomsHold, leftAtLabel, parcelStatusLabel } from "./labels.ts";
import { addDays } from "./dates.ts";
import { waitsAfterMiss } from "./status.ts";
import { STRINGS, fmt } from "./strings.ts";
import type { Parcel } from "./types.ts";

/** A day the dialog names in full, e.g. "Wed 15 Jul 2026". */
export const EXPECTED_FORMAT: Intl.DateTimeFormatOptions = {
  weekday: "short",
  day: "numeric",
  month: "short",
  year: "numeric",
};

/**
 * The day ("YYYY-MM-DD") a parcel waiting after a missed delivery can be
 * collected from, while that's later than `today`; else null.
 */
export function laterCollectDay(parcel: Parcel, today: string): string | null {
  const day = parcel.available_from;
  return day && today && day > today && waitsAfterMiss(parcel) ? day : null;
}

/** From when it can be collected, while later than `today`: "from tomorrow", or the day. */
function availableFrom(parcel: Parcel, today: string, locale: LocaleOptions): string | null {
  const day = laterCollectDay(parcel, today);
  if (!day) {
    return null;
  }
  return day === addDays(today, 1)
    ? STRINGS.fromTomorrow
    : fmt(STRINGS.fromDate, { date: formatDate(day, locale, EXPECTED_FORMAT) });
}

/**
 * The status and since when. A missed attempt whose e-mail didn't say when it
 * happened says when the e-mail reported it instead, so that the e-mail's time
 * isn't taken for the attempt's. A customs hold that was settled says since
 * its receipt, or the notice that nothing was due, came. A parcel waiting
 * after a missed delivery says so, and from when it can be collected while
 * that's later than `today`.
 */
export function statusFact(parcel: Parcel, locale: LocaleOptions, today = ""): string {
  const later = availableFrom(parcel, today, locale);
  const label = waitsAfterMiss(parcel)
    ? [parcelStatusLabel(parcel), STRINGS.afterMissedDelivery, ...(later ? [later] : [])].join(" · ")
    : parcelStatusLabel(parcel);
  const settled = isCustomsHold(parcel) && parcel.customs?.settled ? parcel.customs.settled_at : null;
  if (settled) {
    return `${label} · ${fmt(STRINGS.sinceDate, { date: formatDateTime(settled, locale) })}`;
  }
  const template =
    parcel.status === "attempted" && parcel.status_reported ? STRINGS.reportedDate : STRINGS.sinceDate;
  if (parcel.status_undated) {
    const day = parcel.status_timeless ? formatDayWithoutTime(parcel.status_time, locale, MEDIUM_DATE) : "";
    return `${label} · ${day ? fmt(template, { date: day }) : STRINGS.dateNotKnownInline}`;
  }
  if (parcel.status_time) {
    return `${label} · ${fmt(template, { date: formatDateTime(parcel.status_time, locale) })}`;
  }
  return label;
}

/** When it was delivered, then where it was left when known; null before its delivery. */
export function deliveredFact(parcel: Parcel, locale: LocaleOptions): string | null {
  let when: string;
  if (parcel.delivered_undated) {
    when =
      (parcel.delivered_timeless && formatDayWithoutTime(parcel.delivered_at, locale, MEDIUM_DATE)) ||
      STRINGS.dateNotKnown;
  } else if (parcel.delivered_at) {
    when = formatDateTime(parcel.delivered_at, locale);
  } else {
    return null;
  }
  const where = leftAtLabel(parcel.left_at);
  return where ? `${when} · ${where}` : when;
}

/** The day of the next attempt after a missed one, until that day has passed; else null. */
export function nextAttemptFact(parcel: Parcel, today: string, locale: LocaleOptions): string | null {
  const day = parcel.next_attempt;
  return day && day >= today ? formatDate(day, locale, EXPECTED_FORMAT) : null;
}

/** The last day to collect it from its pickup point; null when not known. */
export function collectByFact(parcel: Parcel, locale: LocaleOptions): string | null {
  return parcel.collect_by ? formatDate(parcel.collect_by, locale, EXPECTED_FORMAT) : null;
}
