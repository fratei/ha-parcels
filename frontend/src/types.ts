/**
 * Data contract of the Parcels integration (WebSocket API and services) and the
 * small part of Home Assistant's frontend `hass` object that the cards use.
 */

export const PARCEL_STATUSES = [
  "ordered",
  "shipped",
  "in_transit",
  "out_for_delivery",
  "delivered",
  "attempted",
  "exception",
  "ready_for_pickup",
  "returned",
  "cancelled",
] as const;

export type ParcelStatus = (typeof PARCEL_STATUSES)[number];

export type ParcelSource = "parser" | "ai" | "manual" | "seventeentrack" | "parcelapp";

/**
 * A timeline entry's source. Inferred deliveries: "inferred" when worked out
 * from another parcel's, "inferred_return" from a return of its order,
 * "inferred_shipment" from another package of its shipment, "quiet" after
 * three weeks without news. "home": a note of what Home Assistant saw at the
 * door (see `HomeKind`).
 */
export type TimelineSource =
  | ParcelSource
  | "inferred"
  | "inferred_return"
  | "inferred_shipment"
  | "quiet"
  | "home";

/** What Home Assistant saw at the door near a delivery: a doorbell, a camera's package, a sensor. */
export const HOME_KINDS = ["doorbell", "camera", "sensor"] as const;

export type HomeKind = (typeof HOME_KINDS)[number];

/** Why a delivery was inferred; see `TimelineSource`. */
export type InferredReason = "shop" | "return" | "shipment" | "quiet";

/** Where a delivered parcel was left: fixed categories, never names or numbers. */
export const LEFT_AT = ["neighbour", "mailbox", "door", "reception", "garage", "locker"] as const;

export type LeftAt = (typeof LEFT_AT)[number];

export type AiMode = "off" | "suggest" | "auto";

/** Who told about a parcel: a sender of e-mails, 17TRACK or the Parcel app. */
export interface ParcelSender {
  /** The known sender's name, else the e-mail's sender domain or the source's name. */
  name: string;
  source: "email" | "seventeentrack" | "parcelapp";
  /** The carrier's own e-mails. */
  carrier: boolean;
  /** How many e-mails or updates; at least 1. */
  count: number;
}

export interface AutoMerged {
  origin: string;
  at: string;
  reason: string;
  /** What each Undo of one part takes out, by origin ID (#51); one part when they leave together. */
  parts: string[][];
}

/** What the user merged into a parcel by hand: Undo takes it apart (#49). */
export interface HandMerged {
  at: string;
  /** How many parcels were merged in. */
  parcels: number;
  /** What each Undo of one part takes out, by origin ID (#51). */
  parts: string[][];
}

/** When and where Amazon's tracking, via the Parcel app, says a shipment was delivered. */
export interface AmazonTracking {
  delivered: string;
  /** Amazon gave the day but not the time. */
  timeless: boolean;
  place: string | null;
}

/** Why a parcel needs attention, by priority: a parcel's first concern is the one shown. */
export const ATTENTION_REASONS = ["window_missed", "late", "stuck", "delayed"] as const;
export type AttentionReason = (typeof ATTENTION_REASONS)[number];

/**
 * Why a parcel needs attention: its delivery window passed, its expected day
 * passed, it has had no news for days, or the carrier said it's delayed.
 */
export interface Concern {
  reason: AttentionReason;
  /** A late parcel's expected day ("YYYY-MM-DD"), or with `since` the day of its problem. */
  expected: string | null;
  /** Late since a missed delivery or a problem, as it has no expected day. */
  since: boolean;
  /** How many working days a stuck parcel has had no news. */
  days: number | null;
  /** When a stuck parcel's last news came. */
  last_news: string | null;
  /** The missed delivery window ("HH:MM"). */
  window_start: string | null;
  window_end: string | null;
  /** When the delay notice came. */
  at: string | null;
}

/**
 * When a parcel without an expected day may arrive, from the earlier
 * deliveries of its shop and carrier: never a real expected day.
 */
export interface Estimate {
  /** The days, "YYYY-MM-DD"; `start` is today at the earliest. */
  start: string;
  end: string;
  /** The working days after `basis` that most of those deliveries took. */
  low: number;
  high: number;
  /** How many deliveries the estimate is from. */
  samples: number;
  /** Counted from when the parcel was shipped, or ordered. */
  basis: "shipped" | "ordered";
  /** Whose deliveries: the shop's with the same carrier, the carrier's or the shop's. */
  scope: "shop_carrier" | "carrier" | "shop";
}

/**
 * How long a delivered parcel can be returned: the shop's own e-mail's last
 * day, else a typical one for the shop; a Vinted item's last day to report
 * a problem instead.
 */
export interface ReturnWindow {
  /** The last day, "YYYY-MM-DD", today at the earliest. */
  last_day: string;
  /** Not from the shop's e-mail: typical for the shop. */
  typical: boolean;
  /** The last day to report a problem with the item, not to return it. */
  report: boolean;
}

/** A shop's page of an order: Amazon's per order, Leroy Merlin's orders page without one. */
export interface OrderLink {
  url: string;
  order: string | null;
}

/** What customs hold a parcel for, per its carrier's notice. */
export interface CustomsHold {
  /** The notice asks to pay. */
  payment: boolean;
  /** The total to pay, "6.75", in `currency` (ISO 4217). */
  amount: string | null;
  currency: string | null;
  /** The last day to pay ("YYYY-MM-DD"); typical when the notice gave none. */
  pay_by: string | null;
  pay_by_typical: boolean;
  /** Its last notice says it was paid, or that nothing is due. */
  settled?: boolean;
  /** Settled by a notice that nothing was due from you: the sender paid, or there's nothing to pay. */
  nothing_due?: boolean;
  /** When the notice that settled it came (ISO time), if it said when. */
  settled_at?: string | null;
}

export interface Parcel {
  id: string;
  merchant: string | null;
  /** Who sold it, when the merchant is a marketplace; null when restricted. */
  seller: string | null;
  /**
   * What the user calls the parcel in the Parcel app, or, for a box with
   * several orders, those orders ("3 orders: Cabo, Capa, +1"); null when
   * restricted.
   */
  name: string | null;
  /** How many orders the box carries when it's more than one, else 0. */
  carried_orders: number;
  /**
   * The packages, by ID, this order may be in on its day: today, or the day
   * it came (#46). Its row folds into theirs; empty for most parcels.
   */
  rides_with: string[];
  /** What a package's row calls it while it rides along; null otherwise. */
  order_label: string | null;
  carrier: string | null;
  carrier_name: string | null;
  tracking_number: string | null;
  tracking_url: string | null;
  /** The carrier's page to change the delivery; null without one or when restricted. */
  manage_url: string | null;
  /** Where the courier shows on a map on the day; null without one or when restricted. */
  live_url: string | null;
  /** The shop's pages of its orders; empty when restricted. */
  order_links: OrderLink[];
  status: ParcelStatus;
  status_time: string | null;
  /**
   * The status came from a source that gave no date that could be read:
   * `status_time` only keeps the parcel on the last day known, and is null
   * when no day is.
   */
  status_undated: boolean;
  /**
   * Of an undated status, the source gave the day but not the time:
   * `status_time` is on that day.
   */
  status_timeless: boolean;
  eta_start: string | null;
  eta_end: string | null;
  window_start: string | null;
  window_end: string | null;
  /** Where the expected date comes from; null without one or when restricted. */
  eta_source: ParcelSource | null;
  delivered_at: string | null;
  /** Like `status_undated`, for `delivered_at`. */
  delivered_undated: boolean;
  /** Like `status_timeless`, for `delivered_at`. */
  delivered_timeless: boolean;
  /**
   * `status_time` is when an e-mail reported the status, not when it
   * happened: the e-mail didn't say.
   */
  status_reported: boolean;
  /** The day of the next attempt ("YYYY-MM-DD"), after a missed one. */
  next_attempt: string | null;
  /**
   * It waits at a pickup point: ready for pickup, or taken to one after a
   * missed delivery, without a next attempt.
   */
  waiting: boolean;
  /**
   * The day it can be collected from ("YYYY-MM-DD") while it waits after a
   * missed delivery whose notice said so, as "from tomorrow"; else null.
   */
  available_from: string | null;
  /**
   * The last day to collect it at its pickup point ("YYYY-MM-DD"), while it
   * waits there or after a missed attempt; null when not known or restricted.
   */
  collect_by: string | null;
  /** `collect_by` is the carrier's usual time, not a day from its e-mail. */
  collect_by_typical: boolean;
  /** It waits at a pickup point, and its carrier documents no time: collect it soon. */
  collect_soon: boolean;
  /** A map search for its pickup point, when the e-mail gave its address. */
  pickup_map_url: string | null;
  /** Its pickup point asks for an ID. */
  bring_id: boolean;
  /** What customs hold it for; null when they don't, or when restricted. */
  customs: CustomsHold | null;
  /** Where to pay its customs: CTT's portal or the carrier's documented page. */
  pay_url: string | null;
  /** Where it was left once delivered; null when not known or restricted. */
  left_at: LeftAt | null;
  /** Delivered only by inference, until the user keeps or undoes it. */
  inferred: boolean;
  /**
   * Why: "shop" when another parcel from the shop was delivered around its
   * dates, "return" when its items are being sent back, "shipment" when
   * another package of its shipment was delivered on or after its day,
   * "quiet" when it had no news for three weeks; null when not inferred.
   */
  inferred_reason: InferredReason | null;
  /**
   * Delivered only because someone marked it delivered, or kept an inferred
   * delivery, in Parcels: Undo takes that back. False once a carrier, the
   * shop, 17TRACK or the Parcel app reports the delivery.
   */
  delivered_by_hand: boolean;
  /**
   * The shop whose news of its order alone says the package came, as
   * Zara's "delivered" can: Undo says it hasn't. Null once its carrier, a
   * mark by hand or an inference says so too, or when it isn't delivered.
   */
  delivered_by_shop: string | null;
  pickup_point: string | null;
  /**
   * The PIN or pickup code. The list has it while the parcel is on its way;
   * the details (`parcels/get`) always do.
   */
  pickup_code: string | null;
  /** The parcel has a PIN or pickup code. */
  has_code: boolean;
  order_numbers: string[];
  /** The carrier's or shop's references for the shipment, such as Paack's order number. */
  references: string[];
  items: string[];
  private: boolean;
  owners: string[];
  source: ParcelSource;
  ai: boolean;
  /** The local AI filled in details a parser missed; false once confirmed. */
  ai_filled: boolean;
  auto_merged: AutoMerged | null;
  hand_merged: HandMerged | null;
  provisional: boolean;
  archived: boolean;
  /** Archived with a notification's Not mine button; Undo brings it back. False when restricted. */
  not_mine: boolean;
  origins: string[];
  /** Packages sent together share this ID (the shipment's first parcel ID); null when alone. */
  shipment_group: string | null;
  restricted: boolean;
  /** Who told about it, in the order they first did; empty when restricted. */
  senders: ParcelSender[];
  /** When it was ordered, per a dated e-mail; null when not known or restricted. */
  ordered_at: string | null;
  /** When it left, per a dated e-mail; null when not known or restricted. */
  shipped_at: string | null;
  /** What Amazon's tracking says of an Amazon shipment; null otherwise or when restricted. */
  amazon_tracking: AmazonTracking | null;
  /** A shop shipped it without a tracking number, which the user may add; false when restricted. */
  awaiting_number: boolean;
  /** The shop's order page from its e-mail, while it awaits a number; only for its owners. */
  order_link: string | null;
  /**
   * Why it needs attention, first the one shown; empty when it doesn't.
   * Someone else's private parcel only says it's late or missed its window.
   */
  attention: Concern[];
  /** When it may arrive, while it has no expected day; null without one or when restricted. */
  estimate: Estimate | null;
  /** Until when it can be returned, while that's open; null otherwise or when restricted. */
  return_window: ReturnWindow | null;
  /** The phones are reminded before the return window closes; false when restricted. */
  return_reminder: boolean;
  /** When Home Assistant last noted something at the door for it; null without notes or when restricted. */
  home_event_at: string | null;
  /** How many of its trackers' texts the details show translated; 0 without. */
  translated: number;
  /** Who it's for, a person entity, from its e-mails or the user; null when not known or restricted. */
  recipient: string | null;
  /** The e-mails gave the person's full name; false when the user said so. */
  recipient_automatic: boolean;
  /** This user may say it isn't for the recipient. */
  recipient_answerable: boolean;
  /** The person to ask about, "For Alex?", to those who may answer; null otherwise. */
  recipient_question: string | null;
}

/** What the parser or the AI read from an e-mail; also the shape of accept overrides. */
export interface Suggestion {
  kind: string;
  merchant: string | null;
  carrier: string | null;
  tracking_numbers: string[];
  order_numbers: string[];
  eta_start: string | null;
  eta_end: string | null;
  window_start: string | null;
  window_end: string | null;
  pickup_point: string | null;
  pickup_code: string | null;
  items: string[];
  amazon_shipment_id: string | null;
  /** The carrier's or shop's reference for the shipment, such as Paack's order number. */
  reference: string | null;
}

export interface SenderChecks {
  /** How many Authentication-Results headers the e-mail had. */
  headers: number;
  /** The server named in each header, in order. */
  servers: string[];
  /** The header that was used, by position, or null when none was. */
  used: number | null;
  dkim: string;
  dmarc: string;
  spf: string;
  /** Headers the provider renamed, because they came with the e-mail. */
  originals: number;
}

export interface ReviewItem {
  id: string;
  created: string;
  received: string | null;
  sender: string;
  sender_domain: string;
  /** The organisation's domain, which trusting or ignoring the sender applies to. */
  sender_org: string;
  subject: string;
  mailbox_owner: string | null;
  reason: string;
  authenticated: boolean;
  /** The sender is trusted, but this e-mail failed the sender checks. */
  trusted_sender: boolean;
  /** Parcels has a parser for the sender or lists it, so it can't be trusted or ignored from here. */
  known_sender: boolean;
  /** A free mail domain, such as gmail.com: anyone can send from it, so it's neither trusted nor ignored. */
  free_mail: boolean;
  checks: SenderChecks | null;
  /** The local AI fills in details the parser missed, for a parcel the e-mail already updated. */
  fill: boolean;
  /** The checks a rejected AI answer failed, as codes without values. */
  errors: string[];
  /** What the checks changed in an AI answer, as codes: not failures. */
  notes: string[];
  source: "parser" | "ai";
  suggestion: Suggestion | null;
}

/** What trusting a sender from "Needs review" did. */
export interface TrustResult {
  domain: string;
  added: number;
  rechecking: number;
  kept: number;
}

/** A sender domain whose e-mails Parcels skips (administrators only). */
export interface IgnoredSender {
  domain: string;
  /** When it was last changed. */
  updated: string | null;
}

/** What "Stop ignoring" did. */
export interface UnignoreResult {
  domain: string;
  /** Its recent e-mails being read again. */
  rechecking: number;
}

/** E-mails Parcels gave up reading after trying for days (administrators only). */
export interface UnreadEmails {
  count: number;
  /** Their senders' domains, newest first; at most five. */
  senders: string[];
  /** How many have no known sender: their headers never downloaded. */
  unnamed: number;
  /** When the newest arrived. */
  newest: string | null;
}

/** What "Try again" on the e-mails Parcels couldn't read did. */
export interface RetryResult {
  read: number;
  failed: number;
  /** No longer in any mailbox. */
  gone: number;
}

export interface FilteredItem {
  id: string;
  created: string;
  received: string | null;
  sender: string;
  sender_domain: string;
  subject: string;
  /** Removed from a parcel in its details, rather than filtered when it was read. */
  removed: boolean;
}

export interface Settings {
  user_is_admin: boolean;
  ai_enabled: boolean;
  ai_mode: AiMode;
  /** E-mails waiting for the local AI; 0 for everyone but administrators. */
  ai_queue: number;
  /** About how long the AI needs for them; null when nobody can tell. */
  ai_queue_seconds: number | null;
  dashboard_url: string;
  seventeentrack: boolean;
  time_zone: string;
  /** Home Assistant's local date, "YYYY-MM-DD". */
  today: string;
}

/**
 * Parcels that are probably one: `candidates` may belong to `parcel`. Each
 * user gets those theirs to decide: administrators, and the owners of a
 * private parcel in them.
 */
export interface MergeSuggestion {
  id: string;
  reason: string;
  merchant: string | null;
  /** The delivery day, "YYYY-MM-DD". */
  day: string | null;
  parcel: Parcel;
  candidates: Parcel[];
}

/** Payload of `parcels/list` and of every `parcels/subscribe` event. */
export interface Snapshot {
  parcels: Parcel[];
  /** Customer returns, archived ones included. */
  returns: CustomerReturn[];
  review: ReviewItem[];
  merge_suggestions: MergeSuggestion[];
  filtered: FilteredItem[];
  ignored_senders: IgnoredSender[];
  unread_emails: UnreadEmails;
  settings: Settings;
}

/**
 * Where a return's pickup day comes from: a date in an e-mail, an e-mail that
 * says "next working day", or the shop's usual practice.
 */
export type PickupRule = "email" | "next_working_day" | "assumed";

export interface ReturnEmail {
  time: string | null;
  label: string;
  source: ParcelSource;
}

/**
 * Something sent back to a shop: collected on its pickup day. The parcel it
 * came in keeps its own delivery.
 */
export interface CustomerReturn {
  id: string;
  merchant: string | null;
  carrier: string | null;
  carrier_name: string | null;
  tracking_number: string | null;
  tracking_url: string | null;
  /** The day in the calendar: the pickup, else the day of the first e-mail. */
  day: string;
  pickup: string | null;
  pickup_rule: PickupRule | null;
  /** The time of the first e-mail. */
  started: string | null;
  /** The shop said it has the return. */
  received: boolean;
  /** When someone marked it picked up; null until then. */
  picked_up: string | null;
  order_numbers: string[];
  items: string[];
  /** The parcels the items came in. */
  parcel_ids: string[];
  /** Oldest first. */
  emails: ReturnEmail[];
  private: boolean;
  owners: string[];
  archived: boolean;
  restricted: boolean;
}

export interface TimelineEntry {
  time: string;
  status: ParcelStatus;
  source: TimelineSource;
  label: string;
  /** The tracker's text in Home Assistant's language, by the local AI; null when not translated. */
  translated: string | null;
  /** The source gave no date that could be read: `time` only orders the entry. */
  undated: boolean;
  /** Of an undated entry, the source gave the day but not the time: `time` is on that day. */
  timeless: boolean;
  /** A note of what Home Assistant saw at the door, never a status: its status is "home". */
  home?: HomeKind;
}

export interface OrderInfo {
  id: string;
  merchant: string | null;
  number: string;
  placed_at: string | null;
  parcel_ids: string[];
}

/** What one e-mail or source of a parcel said and added (`parcels/get`), oldest first. */
export interface OriginInfo {
  id: string;
  /** An e-mail's sender domain, or the source's name; may be empty for the user's edits. */
  label: string;
  source: ParcelSource;
  /** The known sender's name, for an e-mail from one. */
  sender_name: string | null;
  /** The delivery's name in the Parcel app. */
  name: string | null;
  /** When it arrived. */
  time: string | null;
  /** The latest status it gave. */
  status: ParcelStatus | null;
  /** What kind of e-mail it was (a MailKind value). */
  kind: string | null;
  /** When that status happened, per the source. */
  event_time: string | null;
  /** The source gave no date for it that could be read. */
  undated: boolean;
  /** Of an undated status, the source gave the day but not the time: `event_time` is on that day. */
  timeless: boolean;
  /** Not even the day is known. */
  dayless: boolean;
  eta_start: string | null;
  eta_end: string | null;
  window_start: string | null;
  window_end: string | null;
  carrier: string | null;
  carrier_name: string | null;
  tracking_number: string | null;
  reference: string | null;
  merchant: string | null;
  /** A carrier's e-mail: who sent the package, when that isn't the parcel's shop (the shop's agent). */
  sent_by: string | null;
  seller: string | null;
  order_numbers: string[];
  items: string[];
  pickup_point: string | null;
  /** Which of the order's shipments it's about, [n, total]; null with only one. */
  shipment: [number, number] | null;
  /** It's an e-mail, rather than 17TRACK, the Parcel app or the user's edits. */
  email: boolean;
  /** The e-mail in Gmail or Outlook.com on the web; only for its mailbox's owner. */
  email_url: string | null;
  /** The user's edits of the parcel. */
  edits: boolean;
  /** What the local AI read in an e-mail: the ID of that e-mail's row, which it belongs to. */
  part_of: string | null;
  /** Why it can't be moved to a new parcel (a code); null when it can. */
  split_blocked: string | null;
}

/** Result of `parcels/get`. */
export interface ParcelDetails {
  parcel: Parcel;
  timeline: TimelineEntry[];
  orders: OrderInfo[];
  origins: OriginInfo[];
  /** The parcels Amazon's tracking rules out as the same package: delivered at another time. */
  contradicted: string[];
  /**
   * The parcels Amazon's tracking points away from: it repeats the times of
   * other packages, not theirs. None of them is in `contradicted`.
   */
  elsewhere: string[];
  /** The e-mails an automatic merge joined list other items than the rest of the parcel's. */
  merged_items_differ: boolean;
}

export interface HassMessage {
  type: string;
  [key: string]: unknown;
}

export type HassUnsubscribe = () => Promise<void>;

export type ConnectionEvent = "ready" | "disconnected" | "reconnect-error";

/** The part of home-assistant-js-websocket's Connection that the cards use. */
export interface HassConnection {
  subscribeMessage<T>(
    callback: (message: T) => void,
    message: HassMessage,
    options?: { resubscribe?: boolean },
  ): Promise<HassUnsubscribe>;
  addEventListener(event: ConnectionEvent, listener: () => void): void;
  removeEventListener(event: ConnectionEvent, listener: () => void): void;
}

export interface HassLocale {
  language: string;
  /** "language", "system", "12" or "24". */
  time_format?: string;
  /** "local" (browser) or "server". */
  time_zone?: string;
}

/** The part of Home Assistant's frontend `hass` object that the cards use. */
export interface HomeAssistant {
  connection: HassConnection;
  language?: string;
  locale?: HassLocale;
  user?: { is_admin?: boolean };
  /** Entity states, for people's names. */
  states?: Readonly<Record<string, { attributes?: { friendly_name?: unknown } } | undefined>>;
  config?: { time_zone?: string };
  themes?: { darkMode?: boolean };
  callWS<T>(message: HassMessage): Promise<T>;
  callService(
    domain: string,
    service: string,
    serviceData?: Record<string, unknown>,
    target?: Record<string, unknown>,
    notifyOnError?: boolean,
    returnResponse?: boolean,
  ): Promise<unknown>;
}
