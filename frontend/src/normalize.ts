/**
 * Defensive conversion of WebSocket payloads into the typed data contract, so a
 * missing or malformed field can never break rendering.
 */
import { isYmd, localDateOf } from "./dates.ts";
import { ATTENTION_REASONS, HOME_KINDS, LEFT_AT } from "./types.ts";
import { safeHttpsUrl } from "./url.ts";
import type {
  AiMode,
  AmazonTracking,
  AttentionReason,
  AutoMerged,
  Concern,
  CustomerReturn,
  CustomsHold,
  Estimate,
  FilteredItem,
  HandMerged,
  IgnoredSender,
  InferredReason,
  LeftAt,
  MergeSuggestion,
  OrderInfo,
  OrderLink,
  OriginInfo,
  Parcel,
  ParcelDetails,
  ParcelSender,
  ParcelSource,
  ParcelStatus,
  PickupRule,
  RetryResult,
  ReturnEmail,
  ReturnWindow,
  ReviewItem,
  SenderChecks,
  Settings,
  Snapshot,
  Suggestion,
  TimelineEntry,
  TimelineSource,
  UnignoreResult,
  UnreadEmails,
} from "./types.ts";

type Obj = Record<string, unknown>;

function isObj(value: unknown): value is Obj {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function str(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function text(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function strs(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
}

function id(value: unknown): string | null {
  return typeof value === "string" && value !== "" ? value : null;
}

function count(value: unknown): number {
  return Number.isSafeInteger(value) && (value as number) > 0 ? (value as number) : 0;
}

function seconds(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : null;
}

function list<T>(value: unknown, convert: (item: unknown) => T | null): T[] {
  if (!Array.isArray(value)) {
    return [];
  }
  const result: T[] = [];
  for (const item of value) {
    const converted = convert(item);
    if (converted !== null) {
      result.push(converted);
    }
  }
  return result;
}

/** A shop's page of an order, only when its link is a safe https: one. */
function orderLink(value: unknown): OrderLink | null {
  if (!isObj(value)) {
    return null;
  }
  const url = safeHttpsUrl(value.url);
  return url ? { url, order: str(value.order) } : null;
}

function inferredReason(value: unknown): InferredReason | null {
  return value === "shop" || value === "return" || value === "shipment" || value === "quiet" ? value : null;
}

function leftAt(value: unknown): LeftAt | null {
  return (LEFT_AT as readonly unknown[]).includes(value) ? (value as LeftAt) : null;
}

function day(value: unknown): string | null {
  return isYmd(value) ? value : null;
}

function source(value: unknown): ParcelSource {
  return value === "ai" || value === "manual" || value === "seventeentrack" || value === "parcelapp"
    ? value
    : "parser";
}

function etaSource(value: unknown): ParcelSource | null {
  return typeof value === "string" && value ? source(value) : null;
}

function autoMerged(value: unknown): AutoMerged | null {
  if (!isObj(value) || !id(value.origin)) {
    return null;
  }
  return {
    origin: text(value.origin),
    at: text(value.at),
    reason: text(value.reason),
    parts: mergeParts(value.parts),
  };
}

/** What each Undo of one part of a merge takes out: non-empty lists of origin IDs. */
function mergeParts(value: unknown): string[][] {
  return Array.isArray(value)
    ? value.map((part) => strs(part)).filter((part) => part.length > 0)
    : [];
}

function handMerged(value: unknown): HandMerged | null {
  if (!isObj(value) || typeof value.parcels !== "number" || value.parcels < 1) {
    return null;
  }
  return { at: text(value.at), parcels: Math.floor(value.parcels), parts: mergeParts(value.parts) };
}

function amazonTracking(value: unknown): AmazonTracking | null {
  if (!isObj(value)) {
    return null;
  }
  const delivered = id(value.delivered);
  if (!delivered) {
    return null;
  }
  return { delivered, timeless: value.timeless === true, place: id(value.place) };
}

function wholeNumber(value: unknown): number | null {
  return Number.isSafeInteger(value) && (value as number) >= 0 ? (value as number) : null;
}

function concern(raw: unknown): Concern | null {
  if (!isObj(raw) || !(ATTENTION_REASONS as readonly unknown[]).includes(raw.reason)) {
    return null;
  }
  return {
    reason: raw.reason as AttentionReason,
    expected: day(raw.expected),
    since: raw.since === true,
    days: wholeNumber(raw.days),
    last_news: id(raw.last_news),
    window_start: id(raw.window_start),
    window_end: id(raw.window_end),
    at: id(raw.at),
  };
}

function estimate(raw: unknown): Estimate | null {
  if (!isObj(raw)) {
    return null;
  }
  const start = day(raw.start);
  const end = day(raw.end);
  const low = wholeNumber(raw.low);
  const high = wholeNumber(raw.high);
  const basis = raw.basis === "shipped" || raw.basis === "ordered" ? raw.basis : null;
  const scope =
    raw.scope === "shop_carrier" || raw.scope === "carrier" || raw.scope === "shop" ? raw.scope : null;
  if (!start || !end || end < start || low === null || high === null || low > high || !basis || !scope) {
    return null;
  }
  return { start, end, low, high, samples: count(raw.samples), basis, scope };
}

function returnWindow(raw: unknown): ReturnWindow | null {
  if (!isObj(raw)) {
    return null;
  }
  const lastDay = day(raw.last_day);
  if (!lastDay) {
    return null;
  }
  return { last_day: lastDay, typical: raw.typical === true, report: raw.report === true };
}

function sender(raw: unknown): ParcelSender | null {
  if (!isObj(raw)) {
    return null;
  }
  const name = id(raw.name);
  if (!name) {
    return null;
  }
  return {
    name,
    source: raw.source === "seventeentrack" || raw.source === "parcelapp" ? raw.source : "email",
    carrier: raw.carrier === true,
    count: Math.max(1, count(raw.count)),
  };
}

const AMOUNT = /^\d{1,7}(?:\.\d{1,2})?$/;
const CURRENCY = /^[A-Z]{3}$/;

function customsHold(raw: unknown): CustomsHold | null {
  if (!isObj(raw)) {
    return null;
  }
  const amount = typeof raw.amount === "string" && AMOUNT.test(raw.amount) ? raw.amount : null;
  return {
    payment: raw.payment === true,
    amount,
    currency:
      amount && typeof raw.currency === "string" && CURRENCY.test(raw.currency) ? raw.currency : null,
    pay_by: day(raw.pay_by),
    pay_by_typical: raw.pay_by_typical === true,
    settled: raw.settled === true,
    nothing_due: raw.settled === true && raw.nothing_due === true,
    settled_at: raw.settled === true ? str(raw.settled_at) : null,
  };
}

export function normalizeParcel(raw: unknown): Parcel | null {
  if (!isObj(raw)) {
    return null;
  }
  const parcelId = id(raw.id);
  if (!parcelId) {
    return null;
  }
  return {
    id: parcelId,
    merchant: str(raw.merchant),
    seller: str(raw.seller),
    name: str(raw.name),
    carried_orders: count(raw.carried_orders),
    rides_with: strs(raw.rides_with),
    order_label: str(raw.order_label),
    carrier: str(raw.carrier),
    carrier_name: str(raw.carrier_name),
    tracking_number: str(raw.tracking_number),
    tracking_url: str(raw.tracking_url),
    manage_url: safeHttpsUrl(raw.manage_url),
    live_url: safeHttpsUrl(raw.live_url),
    order_links: list(raw.order_links, orderLink),
    // Unknown statuses are kept as sent; the cards treat them like an active status.
    status: text(raw.status) as ParcelStatus,
    status_time: str(raw.status_time),
    status_undated: raw.status_undated === true,
    status_timeless: raw.status_timeless === true,
    eta_start: str(raw.eta_start),
    eta_end: str(raw.eta_end),
    window_start: str(raw.window_start),
    window_end: str(raw.window_end),
    eta_source: etaSource(raw.eta_source),
    delivered_at: str(raw.delivered_at),
    delivered_undated: raw.delivered_undated === true,
    delivered_timeless: raw.delivered_timeless === true,
    status_reported: raw.status_reported === true,
    next_attempt: day(raw.next_attempt),
    waiting: raw.waiting === true,
    available_from: day(raw.available_from),
    collect_by: day(raw.collect_by),
    collect_by_typical: raw.collect_by_typical === true,
    collect_soon: raw.collect_soon === true,
    pickup_map_url: safeHttpsUrl(raw.pickup_map_url),
    bring_id: raw.bring_id === true,
    customs: customsHold(raw.customs),
    pay_url: safeHttpsUrl(raw.pay_url),
    left_at: leftAt(raw.left_at),
    inferred: raw.inferred === true,
    inferred_reason: inferredReason(raw.inferred_reason),
    delivered_by_hand: raw.delivered_by_hand === true,
    delivered_by_shop: str(raw.delivered_by_shop) || null,
    pickup_point: str(raw.pickup_point),
    pickup_code: str(raw.pickup_code),
    has_code: raw.has_code === true,
    order_numbers: strs(raw.order_numbers),
    references: strs(raw.references),
    items: strs(raw.items),
    private: raw.private === true,
    owners: strs(raw.owners),
    source: source(raw.source),
    ai: raw.ai === true,
    ai_filled: raw.ai_filled === true,
    auto_merged: autoMerged(raw.auto_merged),
    hand_merged: handMerged(raw.hand_merged),
    provisional: raw.provisional === true,
    archived: raw.archived === true,
    not_mine: raw.not_mine === true,
    origins: strs(raw.origins),
    shipment_group: id(raw.shipment_group),
    restricted: raw.restricted === true,
    senders: list(raw.senders, sender),
    ordered_at: id(raw.ordered_at),
    shipped_at: id(raw.shipped_at),
    amazon_tracking: amazonTracking(raw.amazon_tracking),
    awaiting_number: raw.awaiting_number === true,
    order_link: safeHttpsUrl(raw.order_link),
    attention: list(raw.attention, concern),
    estimate: estimate(raw.estimate),
    return_window: returnWindow(raw.return_window),
    return_reminder: raw.return_reminder === true,
    home_event_at: id(raw.home_event_at),
    translated:
      typeof raw.translated === "number" && raw.translated > 0 ? Math.floor(raw.translated) : 0,
    recipient: personId(raw.recipient),
    recipient_automatic: raw.recipient_automatic === true,
    recipient_answerable: raw.recipient_answerable === true,
    recipient_question: personId(raw.recipient_question),
  };
}

/** A person entity's ID, or null for anything else. */
function personId(value: unknown): string | null {
  return typeof value === "string" && /^person\.[a-z0-9_]+$/.test(value) ? value : null;
}

export function normalizeSuggestion(raw: unknown): Suggestion | null {
  if (!isObj(raw)) {
    return null;
  }
  return {
    kind: text(raw.kind),
    merchant: str(raw.merchant),
    carrier: str(raw.carrier),
    tracking_numbers: strs(raw.tracking_numbers),
    order_numbers: strs(raw.order_numbers),
    eta_start: str(raw.eta_start),
    eta_end: str(raw.eta_end),
    window_start: str(raw.window_start),
    window_end: str(raw.window_end),
    pickup_point: str(raw.pickup_point),
    pickup_code: str(raw.pickup_code),
    items: strs(raw.items),
    amazon_shipment_id: str(raw.amazon_shipment_id),
    reference: str(raw.reference),
  };
}

export function normalizeReviewItem(raw: unknown): ReviewItem | null {
  if (!isObj(raw)) {
    return null;
  }
  const itemId = id(raw.id);
  if (!itemId) {
    return null;
  }
  return {
    id: itemId,
    created: text(raw.created),
    received: str(raw.received),
    sender: text(raw.sender),
    sender_domain: text(raw.sender_domain),
    sender_org: text(raw.sender_org),
    subject: text(raw.subject),
    mailbox_owner: str(raw.mailbox_owner),
    reason: text(raw.reason),
    authenticated: raw.authenticated === true,
    trusted_sender: raw.trusted_sender === true,
    known_sender: raw.known_sender === true,
    free_mail: raw.free_mail === true,
    checks: senderChecks(raw.checks),
    fill: raw.fill === true,
    errors: checkCodes(raw.errors),
    notes: checkCodes(raw.notes),
    source: raw.source === "ai" ? "ai" : "parser",
    suggestion: normalizeSuggestion(raw.suggestion),
  };
}

const CHECK_CODE = /^[a-z0-9_]{1,40}$/;

/** The codes of the checks an AI answer failed, or of its notes; anything else is dropped. */
function checkCodes(raw: unknown): string[] {
  if (!Array.isArray(raw)) {
    return [];
  }
  const codes = raw.filter((code): code is string => typeof code === "string" && CHECK_CODE.test(code));
  return [...new Set(codes)];
}

/** How the sender checks went; null when the item has none. */
function senderChecks(raw: unknown): SenderChecks | null {
  if (!isObj(raw)) {
    return null;
  }
  const headers = count(raw.headers);
  const used = raw.used;
  return {
    headers,
    // Kept in order and position: an empty name is a header that named no server.
    servers: Array.isArray(raw.servers)
      ? raw.servers.map((server) => (typeof server === "string" ? server : ""))
      : [],
    used: Number.isSafeInteger(used) && (used as number) >= 0 && (used as number) < headers ? (used as number) : null,
    dkim: text(raw.dkim),
    dmarc: text(raw.dmarc),
    spf: text(raw.spf),
    originals: count(raw.originals),
  };
}

export function normalizeFilteredItem(raw: unknown): FilteredItem | null {
  if (!isObj(raw)) {
    return null;
  }
  const itemId = id(raw.id);
  if (!itemId) {
    return null;
  }
  return {
    id: itemId,
    created: text(raw.created),
    received: str(raw.received),
    sender: text(raw.sender),
    sender_domain: text(raw.sender_domain),
    subject: text(raw.subject),
    removed: raw.removed === true,
  };
}

/** A merge suggestion; null without an id, its parcel or any candidate. */
export function normalizeMergeSuggestion(raw: unknown): MergeSuggestion | null {
  if (!isObj(raw)) {
    return null;
  }
  const suggestionId = id(raw.id);
  const parcel = normalizeParcel(raw.parcel);
  const candidates = list(raw.candidates, normalizeParcel);
  if (!suggestionId || !parcel || !candidates.length) {
    return null;
  }
  return {
    id: suggestionId,
    reason: text(raw.reason),
    merchant: str(raw.merchant),
    day: isYmd(raw.day) ? raw.day : null,
    parcel,
    candidates,
  };
}

function aiMode(value: unknown): AiMode {
  return value === "suggest" || value === "auto" ? value : "off";
}

/**
 * `now` is only used when the server didn't send `today` (it always should):
 * then today is the current date in the server's time zone.
 */
export function normalizeSettings(raw: unknown, now: number = Date.now()): Settings {
  const settings = isObj(raw) ? raw : {};
  const timeZone = id(settings.time_zone) ?? "UTC";
  const today = isYmd(settings.today)
    ? settings.today
    : (localDateOf(new Date(now).toISOString(), timeZone) ?? "1970-01-01");
  return {
    user_is_admin: settings.user_is_admin === true,
    ai_enabled: settings.ai_enabled === true,
    ai_mode: aiMode(settings.ai_mode),
    ai_queue: count(settings.ai_queue),
    ai_queue_seconds: seconds(settings.ai_queue_seconds),
    dashboard_url: text(settings.dashboard_url),
    seventeentrack: settings.seventeentrack === true,
    time_zone: timeZone,
    today,
  };
}

function normalizeUnreadEmails(raw: unknown): UnreadEmails {
  const unread = isObj(raw) ? raw : {};
  return {
    count: count(unread.count),
    senders: strs(unread.senders).filter(Boolean),
    unnamed: count(unread.unnamed),
    newest: str(unread.newest),
  };
}

/** The answer of `parcels/mail/retry_failed`. */
export function normalizeRetryResult(raw: unknown): RetryResult {
  const result = isObj(raw) ? raw : {};
  return { read: count(result.read), failed: count(result.failed), gone: count(result.gone) };
}

function ignoredSender(raw: unknown): IgnoredSender | null {
  if (!isObj(raw)) {
    return null;
  }
  const domain = id(raw.domain);
  return domain ? { domain, updated: str(raw.updated) } : null;
}

/** The answer of `parcels/sender/unignore`. */
export function normalizeUnignoreResult(raw: unknown): UnignoreResult {
  const result = isObj(raw) ? raw : {};
  return { domain: text(result.domain), rechecking: count(result.rechecking) };
}

export function normalizeSnapshot(raw: unknown, now: number = Date.now()): Snapshot {
  const snapshot = isObj(raw) ? raw : {};
  return {
    parcels: list(snapshot.parcels, normalizeParcel),
    returns: list(snapshot.returns, normalizeReturn),
    review: list(snapshot.review, normalizeReviewItem),
    merge_suggestions: list(snapshot.merge_suggestions, normalizeMergeSuggestion),
    filtered: list(snapshot.filtered, normalizeFilteredItem),
    ignored_senders: list(snapshot.ignored_senders, ignoredSender),
    unread_emails: normalizeUnreadEmails(snapshot.unread_emails),
    settings: normalizeSettings(snapshot.settings, now),
  };
}

function pickupRule(value: unknown): PickupRule | null {
  return value === "email" || value === "next_working_day" || value === "assumed" ? value : null;
}

function returnEmail(raw: unknown): ReturnEmail | null {
  if (!isObj(raw)) {
    return null;
  }
  return { time: str(raw.time), label: text(raw.label), source: source(raw.source) };
}

/** A customer return; null without an id or a day to show it on. */
export function normalizeReturn(raw: unknown): CustomerReturn | null {
  if (!isObj(raw)) {
    return null;
  }
  const returnId = id(raw.id);
  if (!returnId || !isYmd(raw.day)) {
    return null;
  }
  return {
    id: returnId,
    merchant: str(raw.merchant),
    carrier: str(raw.carrier),
    carrier_name: str(raw.carrier_name),
    tracking_number: str(raw.tracking_number),
    tracking_url: str(raw.tracking_url),
    day: raw.day,
    pickup: isYmd(raw.pickup) ? raw.pickup : null,
    pickup_rule: pickupRule(raw.pickup_rule),
    started: str(raw.started),
    received: raw.received === true,
    picked_up: str(raw.picked_up),
    order_numbers: strs(raw.order_numbers),
    items: strs(raw.items),
    parcel_ids: strs(raw.parcel_ids),
    emails: list(raw.emails, returnEmail),
    private: raw.private === true,
    owners: strs(raw.owners),
    archived: raw.archived === true,
    restricted: raw.restricted === true,
  };
}

function timelineSource(value: unknown): TimelineSource {
  return value === "inferred" ||
    value === "inferred_return" ||
    value === "inferred_shipment" ||
    value === "quiet" ||
    value === "home"
    ? value
    : source(value);
}

function timelineEntry(raw: unknown): TimelineEntry | null {
  if (!isObj(raw)) {
    return null;
  }
  const entry: TimelineEntry = {
    time: text(raw.time),
    status: text(raw.status) as ParcelStatus,
    source: timelineSource(raw.source),
    label: text(raw.label),
    translated: typeof raw.translated === "string" && raw.translated.trim() ? raw.translated : null,
    undated: raw.undated === true,
    timeless: raw.timeless === true,
  };
  if (raw.status !== "home") {
    return entry;
  }
  // A note of what Home Assistant saw at the door: one of an unknown kind is left out.
  const home = HOME_KINDS.find((kind) => kind === raw.home);
  return home
    ? { ...entry, source: "home", label: "", translated: null, undated: false, timeless: false, home }
    : null;
}

function orderInfo(raw: unknown): OrderInfo | null {
  if (!isObj(raw)) {
    return null;
  }
  return {
    id: text(raw.id),
    merchant: str(raw.merchant),
    number: text(raw.number),
    placed_at: str(raw.placed_at),
    parcel_ids: strs(raw.parcel_ids),
  };
}

/** [n, total] with 1 <= n <= total, else null. */
function shipment(value: unknown): [number, number] | null {
  if (!Array.isArray(value) || value.length !== 2) {
    return null;
  }
  const [n, total] = value.map(count);
  return n && total && n <= total ? [n, total] : null;
}

function originInfo(raw: unknown): OriginInfo | null {
  if (!isObj(raw)) {
    return null;
  }
  const originId = id(raw.id);
  if (!originId) {
    return null;
  }
  return {
    id: originId,
    label: text(raw.label),
    source: source(raw.source),
    sender_name: id(raw.sender_name),
    name: id(raw.name),
    time: str(raw.time),
    status: id(raw.status) as ParcelStatus | null,
    kind: id(raw.kind),
    event_time: id(raw.event_time),
    undated: raw.undated === true,
    timeless: raw.timeless === true,
    dayless: raw.dayless === true,
    eta_start: isYmd(raw.eta_start) ? raw.eta_start : null,
    eta_end: isYmd(raw.eta_end) ? raw.eta_end : null,
    window_start: id(raw.window_start),
    window_end: id(raw.window_end),
    carrier: id(raw.carrier),
    carrier_name: id(raw.carrier_name),
    tracking_number: id(raw.tracking_number),
    reference: id(raw.reference),
    merchant: id(raw.merchant),
    sent_by: id(raw.sent_by),
    seller: id(raw.seller),
    order_numbers: strs(raw.order_numbers),
    items: strs(raw.items),
    pickup_point: id(raw.pickup_point),
    shipment: shipment(raw.shipment),
    email: raw.email === true,
    email_url: safeHttpsUrl(raw.email_url),
    edits: raw.edits === true,
    part_of: id(raw.part_of),
    split_blocked: id(raw.split_blocked),
  };
}

/** Converts a `parcels/get` result; null when it has no usable parcel. */
export function normalizeDetails(raw: unknown): ParcelDetails | null {
  if (!isObj(raw)) {
    return null;
  }
  const parcel = normalizeParcel(raw.parcel);
  if (!parcel) {
    return null;
  }
  return {
    parcel,
    timeline: list(raw.timeline, timelineEntry),
    orders: list(raw.orders, orderInfo),
    origins: list(raw.origins, originInfo),
    contradicted: list(raw.contradicted, id),
    elsewhere: list(raw.elsewhere, id),
    merged_items_differ: raw.merged_items_differ === true,
  };
}
