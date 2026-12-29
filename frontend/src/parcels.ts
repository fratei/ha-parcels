import { carrierFamily } from "./carriers.ts";
import { compareYmd, diffDays, isYmd, localDateOf, parseInstant } from "./dates.ts";
import { carrierLabel } from "./labels.ts";
import { isActiveStatus } from "./status.ts";
import { STRINGS } from "./strings.ts";
import type { MergeSuggestion, Parcel } from "./types.ts";

export interface DateRange {
  start: string;
  end: string;
}

/**
 * The expected delivery days of a parcel: eta_start..eta_end, a single day when
 * only one of them is set (or the end is before the start), null without an ETA.
 */
export function etaRange(parcel: Pick<Parcel, "eta_start" | "eta_end">): DateRange | null {
  const start = isYmd(parcel.eta_start) ? parcel.eta_start : null;
  const end = isYmd(parcel.eta_end) ? parcel.eta_end : null;
  const first = start ?? end;
  if (!first) {
    return null;
  }
  return { start: first, end: end && compareYmd(end, first) >= 0 ? end : first };
}

/** Not delivered, returned or cancelled. */
export function isActiveParcel(parcel: Pick<Parcel, "status">): boolean {
  return isActiveStatus(parcel.status);
}

/**
 * It waits at a pickup point: ready for pickup, or taken to one after a
 * missed delivery (the server's `waiting`). It isn't expected anywhere.
 */
export function isWaiting(parcel: Pick<Parcel, "status" | "waiting">): boolean {
  return parcel.status === "ready_for_pickup" || parcel.waiting;
}

function newestFirst(a: Parcel, b: Parcel): number {
  const timeA = parseInstant(a.status_time);
  const timeB = parseInstant(b.status_time);
  if (timeA !== timeB) {
    if (timeA === null) {
      return 1;
    }
    if (timeB === null) {
      return -1;
    }
    return timeB - timeA;
  }
  return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
}

/**
 * A missed delivery or a problem with its day: the week shows it on that day,
 * and carries it into today once it's late.
 */
function inTheWeek(parcel: Parcel): boolean {
  return (
    (parcel.status === "attempted" || parcel.status === "exception") &&
    parseInstant(parcel.status_time) !== null
  );
}

/**
 * Active, not archived parcels without an ETA, newest status first: the "No
 * date yet" list. A missed delivery or a problem with its day is in the week
 * instead.
 */
export function undatedParcels(parcels: readonly Parcel[]): Parcel[] {
  return parcels
    .filter(
      (parcel) =>
        isActiveParcel(parcel) && !parcel.archived && etaRange(parcel) === null && !inTheWeek(parcel),
    )
    .sort(newestFirst);
}

/** Today and the server's time zone, to tell recent parcels from old ones. */
export interface DayContext {
  today: string;
  timeZone: string;
}

/** Parcels delivered or returned longer ago than this go behind "Show older". */
const RECENT_DAYS = 7;
/** The day distance of a parcel without any day. */
const NO_DAY = 9999;

export interface MergeCandidates {
  /** Open parcels and ones closed this week, likely matches first. */
  likely: Parcel[];
  /** Archived, cancelled and long-closed parcels, newest first. */
  older: Parcel[];
}

function orderKey(value: string): string {
  return value.replace(/[^0-9a-z]/gi, "").toUpperCase();
}

function sellerKey(parcel: Parcel): string {
  return parcel.merchant?.trim().toLowerCase() ?? "";
}

/** Delivered on a known day, not just inferred from another parcel. */
function deliveredDay(parcel: Parcel, timeZone: string): string | null {
  const unknown = parcel.delivered_undated && !parcel.delivered_timeless;
  if (parcel.status !== "delivered" || parcel.inferred || unknown) {
    return null;
  }
  return localDateOf(parcel.delivered_at, timeZone);
}

/** The days a parcel is about: the day it was delivered, else its ETA, else the day its status last changed. */
function daysOf(parcel: Parcel, timeZone: string): { start: string; end: string } | null {
  const delivered = deliveredDay(parcel, timeZone);
  if (delivered) {
    return { start: delivered, end: delivered };
  }
  const eta = etaRange(parcel);
  if (eta) {
    return eta;
  }
  const day = localDateOf(parcel.delivered_at ?? parcel.status_time, timeZone);
  return day ? { start: day, end: day } : null;
}

/** Whether merging two parcels makes the one that isn't private private (#38). */
export function makesPrivate(a: Pick<Parcel, "private">, b: Pick<Parcel, "private">): boolean {
  return a.private !== b.private;
}

/**
 * Whether one of the two was delivered on a day before the other was
 * shipped (or ordered), so it can't have held it.
 */
function deliveredBeforeSent(a: Parcel, b: Parcel, timeZone: string): boolean {
  const before = (box: Parcel, other: Parcel): boolean => {
    const delivered = deliveredDay(box, timeZone);
    const sent = localDateOf(other.shipped_at ?? other.ordered_at, timeZone);
    return delivered !== null && sent !== null && compareYmd(delivered, sent) < 0;
  };
  return before(a, b) || before(b, a);
}

function dayDistance(a: Parcel, b: Parcel, timeZone: string): number {
  const first = daysOf(a, timeZone);
  const second = daysOf(b, timeZone);
  if (!first || !second) {
    return NO_DAY;
  }
  if (compareYmd(first.end, second.start) < 0) {
    return diffDays(first.end, second.start);
  }
  if (compareYmd(second.end, first.start) < 0) {
    return diffDays(second.end, first.start);
  }
  return 0;
}

/**
 * Orders candidates for merging with the given parcel: the same order first,
 * then the same shop, then the rest; open before closed; nearby days first.
 */
export function compareLikelihood(
  parcel: Parcel,
  { timeZone }: DayContext,
): (a: Parcel, b: Parcel) => number {
  const orders = new Set(parcel.order_numbers.map(orderKey).filter(Boolean));
  const seller = sellerKey(parcel);
  const tier = (candidate: Parcel): number => {
    if (candidate.order_numbers.some((number) => orders.has(orderKey(number)))) {
      return 0;
    }
    return seller && sellerKey(candidate) === seller ? 1 : 2;
  };
  return (a, b) =>
    tier(a) - tier(b) ||
    Number(!isActiveParcel(a)) - Number(!isActiveParcel(b)) ||
    dayDistance(parcel, a, timeZone) - dayDistance(parcel, b, timeZone) ||
    newestFirst(a, b);
}

/** Closed long enough ago, or put away, to be left out until asked for. */
function isOlder(parcel: Parcel, { today, timeZone }: DayContext): boolean {
  if (parcel.archived || parcel.status === "cancelled") {
    return true;
  }
  if (isActiveParcel(parcel)) {
    return false;
  }
  const day = localDateOf(parcel.delivered_at ?? parcel.status_time, timeZone);
  return day !== null && diffDays(day, today) > RECENT_DAYS;
}

function numberKey(value: string | null): string {
  return (value ?? "").replace(/[^0-9a-z]/gi, "").toUpperCase();
}

/**
 * Whether two parcels look like two packages, so merging them is likely a
 * mistake (#45): both have tracking numbers and they differ; one has its
 * own tracking number and their carriers are of other networks; or both
 * were delivered, on other days.
 */
export function packagesConflict(parcel: Parcel, other: Parcel, timeZone: string): boolean {
  const own = numberKey(parcel.tracking_number);
  const theirs = numberKey(other.tracking_number);
  if (own && theirs && own !== theirs) {
    return true;
  }
  const families = [carrierFamily(parcel.carrier), carrierFamily(other.carrier)];
  if ((own || theirs) && families[0] && families[1] && families[0] !== families[1]) {
    return true;
  }
  const days = [deliveredDay(parcel, timeZone), deliveredDay(other, timeZone)];
  return days[0] !== null && days[1] !== null && days[0] !== days[1];
}

/**
 * The parcels the given one can be merged with: every other parcel the viewer
 * may see. Ones delivered before the other was shipped go behind "Show older".
 * Ones that look like another package (see `packagesConflict`) are never
 * likely: they come after the others, and the ones in `ruledOut` (Amazon's
 * tracking has them delivered at another time, or points to another
 * package) come last in each list.
 */
export function rankMergeCandidates(
  parcels: readonly Parcel[],
  parcel: Parcel,
  context: DayContext,
  ruledOut: ReadonlySet<string> = new Set(),
): MergeCandidates {
  const likely: Parcel[] = [];
  const older: Parcel[] = [];
  for (const candidate of parcels) {
    if (candidate.id === parcel.id || candidate.restricted) {
      continue;
    }
    const old =
      isOlder(candidate, context) || deliveredBeforeSent(parcel, candidate, context.timeZone);
    (old ? older : likely).push(candidate);
  }
  likely.sort(compareLikelihood(parcel, context));
  older.sort(newestFirst);
  const weight = (candidate: Parcel): number =>
    ruledOut.has(candidate.id) ? 2 : packagesConflict(parcel, candidate, context.timeZone) ? 1 : 0;
  const last = (a: Parcel, b: Parcel): number => weight(a) - weight(b);
  return { likely: likely.sort(last), older: older.sort(last) };
}

/** What Amazon's tracking says against a merge candidate. */
export type AmazonMark = "ruled_out" | "elsewhere";

/**
 * The warning a merge candidate gets from Amazon's tracking, if any. A
 * delivery at another time rules it out, which outweighs tracking that
 * points to another package.
 */
export function amazonMark(
  id: string,
  ruledOut: ReadonlySet<string>,
  elsewhere: ReadonlySet<string>,
): AmazonMark | null {
  if (ruledOut.has(id)) {
    return "ruled_out";
  }
  return elsewhere.has(id) ? "elsewhere" : null;
}

/** The parcels whose shop, items, order or tracking number, or carrier contain every word. */
export function searchCandidates(parcels: readonly Parcel[], query: string): Parcel[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) {
    return [...parcels];
  }
  return parcels.filter((parcel) => {
    const text = [
      parcel.merchant,
      carrierLabel(parcel),
      parcel.tracking_number,
      ...parcel.order_numbers,
      ...parcel.items,
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
    return words.every((word) => text.includes(word));
  });
}

/** For each parcel a merge suggestion is about, the parcels it may be, each once. */
export function suggestedCandidates(
  suggestions: readonly MergeSuggestion[] | undefined,
): Map<string, Parcel[]> {
  const map = new Map<string, Parcel[]>();
  for (const suggestion of suggestions ?? []) {
    const list = map.get(suggestion.parcel.id) ?? [];
    for (const candidate of suggestion.candidates) {
      if (!list.some((parcel) => parcel.id === candidate.id)) {
        list.push(candidate);
      }
    }
    map.set(suggestion.parcel.id, list);
  }
  return map;
}

export interface PossibleMatch {
  suggestionId: string;
  /** The parcel the given one may be. */
  parcel: Parcel;
  /** The suggestion's candidate, as `suggestion/accept` and `suggestion/dismiss` take it. */
  candidateId: string;
  /** Why the suggestion was made, e.g. "same_merchant_day". */
  reason: string;
}

/**
 * The parcels merge suggestions say the given one may be: a suggestion's
 * candidates when it's about this parcel, else the parcel a suggestion is
 * about when this one is among its candidates.
 */
export function possibleMatches(
  suggestions: readonly MergeSuggestion[] | undefined,
  parcelId: string,
): PossibleMatch[] {
  const matches: PossibleMatch[] = [];
  const seen = new Set<string>();
  const add = (suggestion: MergeSuggestion, parcel: Parcel, candidateId: string): void => {
    if (!seen.has(parcel.id)) {
      seen.add(parcel.id);
      matches.push({ suggestionId: suggestion.id, parcel, candidateId, reason: suggestion.reason });
    }
  };
  for (const suggestion of suggestions ?? []) {
    if (suggestion.parcel.id === parcelId) {
      for (const candidate of suggestion.candidates) {
        add(suggestion, candidate, candidate.id);
      }
    } else if (suggestion.candidates.some((candidate) => candidate.id === parcelId)) {
      add(suggestion, suggestion.parcel, parcelId);
    }
  }
  return matches;
}

/**
 * The possible matches nearest to the parcel's day first, without the ones
 * delivered before the other was shipped.
 */
export function rankPossible(
  parcel: Parcel,
  matches: readonly PossibleMatch[],
  { timeZone }: DayContext,
): PossibleMatch[] {
  const distance = (match: PossibleMatch): number => dayDistance(parcel, match.parcel, timeZone);
  return matches
    .filter((match) => !deliveredBeforeSent(parcel, match.parcel, timeZone))
    .sort((a, b) => distance(a) - distance(b) || newestFirst(a.parcel, b.parcel));
}

/**
 * The other parcels with known items or orders that a possible match of the
 * given parcel may also be, to rule them out: still open or delivered, not
 * put away.
 */
export function alsoPossible(
  suggestions: readonly MergeSuggestion[] | undefined,
  matchId: string,
  parcelId: string,
): Parcel[] {
  return possibleMatches(suggestions, matchId)
    .map((match) => match.parcel)
    .filter(
      (other) =>
        other.id !== parcelId &&
        !other.archived &&
        !other.restricted &&
        other.status !== "cancelled" &&
        other.status !== "returned" &&
        (other.items.length > 0 || other.order_numbers.length > 0),
    );
}

/** Why the possible matches of a parcel aren't merged yet, from its side of the suggestions. */
export function possibleHint(matches: readonly PossibleMatch[]): string {
  const many = matches.length > 1;
  // Suggestions are about a tracked delivery; their candidates are what it may have brought.
  const delivery = matches.some((match) => match.candidateId === match.parcel.id);
  if (matches.length && matches.every((match) => match.reason === "same_reference")) {
    if (delivery) {
      return STRINGS.possibleHintShipment;
    }
    return many ? STRINGS.possibleHintStemMany : STRINGS.possibleHintStemOne;
  }
  // Several Amazon shipments may share one package: from its side, each can be right.
  if (matches.length && matches.every((match) => match.reason === "amazon_tracking")) {
    if (delivery) {
      return many ? STRINGS.possibleHintAmazonDeliveryMany : STRINGS.possibleHintAmazonDeliveryOne;
    }
    return many ? STRINGS.possibleHintAmazonMany : STRINGS.possibleHintAmazonOne;
  }
  if (matches.length && matches.every((match) => match.reason === "same_order")) {
    return many ? STRINGS.possibleHintSameOrderMany : STRINGS.possibleHintSameOrderOne;
  }
  // The carrier's e-mails name the shop, not one of its orders (#54).
  if (matches.length && matches.every((match) => match.reason === "same_merchant")) {
    if (delivery) {
      return many ? STRINGS.possibleHintShopPackageMany : STRINGS.possibleHintShopPackageOne;
    }
    return many ? STRINGS.possibleHintShopMany : STRINGS.possibleHintShopOne;
  }
  // An order was merged into the box: others may have come in it too.
  if (matches.length && matches.every((match) => match.reason === "box_more")) {
    return delivery ? STRINGS.possibleHintBoxMore : STRINGS.possibleHintBoxMoreOrder;
  }
  if (delivery) {
    return many ? STRINGS.possibleHintDeliveryMany : STRINGS.possibleHintDeliveryOne;
  }
  return many ? STRINGS.possibleHintOrderMany : STRINGS.possibleHintOrderOne;
}

/** Whether a suggestion asks which orders a carrier's box holds (#45). */
export function boxQuestion(suggestion: Pick<MergeSuggestion, "reason">): boolean {
  return suggestion.reason === "same_merchant_day" || suggestion.reason === "box_more";
}

/**
 * Whether a group of possible matches is the rest of a box's question, seen
 * from the box: Done keeps them all apart (#45).
 */
export function boxDone(matches: readonly PossibleMatch[]): boolean {
  return (
    matches.length > 0 &&
    matches.every((match) => match.reason === "box_more" && match.candidateId === match.parcel.id)
  );
}

/** The reasons with a hint of their own; the others share the carrier's hint. */
const OWN_HINT = new Set(["same_reference", "amazon_tracking", "same_order", "box_more", "same_merchant"]);

export interface PossibleGroup {
  /** Tells the group from the others, for a list kept by key. */
  key: string;
  hint: string;
  matches: PossibleMatch[];
}

/**
 * The possible matches by why they're possible, each group with its hint,
 * e.g. the packages of the same order apart from the others. The groups and
 * their matches keep the given order.
 */
export function possibleGroups(matches: readonly PossibleMatch[]): PossibleGroup[] {
  const groups = new Map<string, PossibleMatch[]>();
  for (const match of matches) {
    const key = OWN_HINT.has(match.reason) ? match.reason : "";
    const group = groups.get(key);
    if (group) {
      group.push(match);
    } else {
      groups.set(key, [match]);
    }
  }
  return [...groups].map(([key, group]) => ({ key, hint: possibleHint(group), matches: group }));
}

/**
 * The parcel that now holds the e-mails of one gone from the snapshot, as
 * when it joined another (#54): the one holding most of them; null when none
 * does. Someone else's private parcel lists no e-mails, so it's never found,
 * nor followed into.
 */
export function holderOf(
  before: readonly Parcel[],
  after: readonly Parcel[],
  parcelId: string,
): Parcel | null {
  const gone = before.find((parcel) => parcel.id === parcelId);
  const origins = new Set(gone && !gone.restricted ? gone.origins : []);
  let best: Parcel | null = null;
  let most = 0;
  for (const parcel of after) {
    const held = parcel.restricted ? 0 : parcel.origins.filter((id) => origins.has(id)).length;
    if (held > most) {
      best = parcel;
      most = held;
    }
  }
  return best;
}
