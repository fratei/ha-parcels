/**
 * Search over what the page holds: every parcel Parcels keeps, archived ones
 * and those marked Not mine included, as the page shows them to this user.
 * Someone else's private parcel matches only on what the page shows of it,
 * "Private parcel", its status and its days, never on its shop, carrier,
 * items, name or numbers, even if they were there.
 */
import { compareYmd, localDateOf } from "./dates.ts";
import { formatDate, type LocaleOptions } from "./format.ts";
import { itemsSummary, numberTail } from "./describe.ts";
import { carrierLabel, parcelStatusLabel, parcelTitle, statusLabel } from "./labels.ts";
import { fmt, STRINGS } from "./strings.ts";
import type { Parcel } from "./types.ts";

/** A query shorter than this finds nothing: one letter matches nearly everything. */
export const MIN_QUERY = 2;
/** At most this many results show; a longer query narrows them. */
export const MAX_RESULTS = 50;
/** A number's query needs this many letters and digits, without spaces and dashes. */
const MIN_NUMBER = 3;

const LONG_DAY: Intl.DateTimeFormatOptions = { day: "numeric", month: "long", year: "numeric" };

/** Text compared without case or accents, its spaces collapsed: "Ação" finds "acao". */
export function foldText(text: string): string {
  return text
    .normalize("NFD")
    .replace(/\p{M}+/gu, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

/** A number compared without spaces or dashes: "RR 482-915" finds "RR482915". */
export function compactNumber(text: string): string {
  return foldText(text).replace(/[\s\-\u2010-\u2015]+/g, "");
}

/** The day a parcel shows on: delivered, else expected, else its latest news. */
export function parcelDay(parcel: Parcel, timeZone: string): string | null {
  if (parcel.delivered_at && !parcel.delivered_undated) {
    return localDateOf(parcel.delivered_at, timeZone);
  }
  if (parcel.eta_start) {
    return parcel.eta_start;
  }
  if (parcel.status_time && !parcel.status_undated) {
    return localDateOf(parcel.status_time, timeZone);
  }
  return null;
}

/**
 * What tells a result apart from others of its shop and day, as the page's
 * rows do: its items, else its tracking number's end; then ``tag``, when
 * another result reads the same (#49, see twins.ts). Null for someone
 * else's private parcel, or when nothing is known.
 */
export function resultDetail(parcel: Parcel, tag: string | null = null): string | null {
  if (parcel.restricted) {
    return null;
  }
  const tail = numberTail(parcel.tracking_number);
  const detail = itemsSummary(parcel) ?? (tail ? fmt(STRINGS.numberTail, { tail }) : null);
  if (!tag || detail === tag) {
    return detail ?? tag;
  }
  return detail ? `${detail} · ${tag}` : tag;
}

/** "Archived", "Not for this home", "Private": the badges the page shows. */
export function parcelBadges(parcel: Parcel): string[] {
  const badges: string[] = [];
  if (parcel.not_mine) {
    badges.push(STRINGS.searchNotMine);
  } else if (parcel.archived) {
    badges.push(STRINGS.archived);
  }
  if (parcel.private) {
    badges.push(STRINGS.private);
  }
  return badges;
}

interface Entry {
  parcel: Parcel;
  day: string | null;
  text: string;
  numbers: string[];
}

function present(values: readonly (string | null | undefined)[]): string[] {
  return values.filter((value): value is string => typeof value === "string" && value.trim() !== "");
}

/** The days the page shows for a parcel, as written and in words. */
function dayTexts(parcel: Parcel, locale: LocaleOptions, timeZone: string): string[] {
  const days = present([
    parcel.eta_start,
    parcel.eta_end,
    parcel.delivered_at && !parcel.delivered_undated
      ? localDateOf(parcel.delivered_at, timeZone)
      : null,
  ]);
  return [...new Set(days)].flatMap((day) => [day, formatDate(day, locale, LONG_DAY)]);
}

function entry(parcel: Parcel, locale: LocaleOptions, timeZone: string): Entry {
  const shown = [
    parcelTitle(parcel),
    statusLabel(parcel.status),
    parcelStatusLabel(parcel),
    ...parcelBadges(parcel),
    ...dayTexts(parcel, locale, timeZone),
  ];
  // Only what the page shows of someone else's private parcel.
  const numbers = parcel.restricted
    ? []
    : present([parcel.tracking_number, ...parcel.order_numbers, ...parcel.references]);
  if (!parcel.restricted) {
    shown.push(
      ...present([parcel.merchant, parcel.seller, parcel.name, carrierLabel(parcel)]),
      ...present(parcel.items),
      // Where it waits or waited: a point or a locker, the page shows it.
      ...present([parcel.pickup_point]),
      ...numbers,
    );
  }
  return {
    parcel,
    day: parcelDay(parcel, timeZone),
    text: foldText(shown.join("\n")),
    numbers: numbers.map(compactNumber),
  };
}

const indexes = new WeakMap<readonly Parcel[], { key: string; entries: Entry[] }>();

function index(parcels: readonly Parcel[], locale: LocaleOptions, timeZone: string): Entry[] {
  const key = `${locale.language}|${timeZone}`;
  const cached = indexes.get(parcels);
  if (cached && cached.key === key) {
    return cached.entries;
  }
  const entries = parcels.map((parcel) => entry(parcel, locale, timeZone));
  indexes.set(parcels, { key, entries });
  return entries;
}

function matches(found: Entry, words: readonly string[], number: string): boolean {
  if (words.every((word) => found.text.includes(word))) {
    return true;
  }
  return number.length >= MIN_NUMBER && /\d/.test(number) && found.numbers.some((n) => n.includes(number));
}

/**
 * The parcels whose shown words hold every word of the query, or one of whose
 * numbers holds the query without spaces and dashes; newest day first, then
 * those without one. Case and accents don't count.
 */
export function searchParcels(
  parcels: readonly Parcel[],
  query: string,
  locale: LocaleOptions,
  timeZone: string,
): Parcel[] {
  const folded = foldText(query);
  if (folded.length < MIN_QUERY) {
    return [];
  }
  const words = folded.split(" ");
  const number = compactNumber(query);
  return index(parcels, locale, timeZone)
    .filter((found) => matches(found, words, number))
    .sort((a, b) => {
      if (a.day !== b.day) {
        if (a.day === null) {
          return 1;
        }
        if (b.day === null) {
          return -1;
        }
        return compareYmd(b.day, a.day);
      }
      return a.parcel.id < b.parcel.id ? -1 : a.parcel.id > b.parcel.id ? 1 : 0;
    })
    .map((found) => found.parcel);
}
