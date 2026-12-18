/**
 * Owner tools (#28), for administrators. Test this e-mail: how Parcels reads
 * one e-mail now, why, and what it would do with it (parcels/test_email),
 * downloaded again from its mailbox or read from an .eml file, and the local
 * AI's reading when asked. And a sample of it with the personal data
 * replaced (parcels/test_email/sample), reviewed side by side before it's
 * downloaded: a made-up test e-mail that needs review, not an anonymous one
 * (research-070-recipient-anon.md). Nothing changes and nothing is kept:
 * Home Assistant answers from memory.
 */
import {
  css,
  html,
  nothing,
  type CSSResultGroup,
  type PropertyDeclarations,
  type TemplateResult,
} from "lit";
import { callParcelsCommand } from "./api.ts";
import { ParcelsDialogBase, type ReturnFocus } from "./dialog-base.ts";
import { downloadFile, shareableFile, type SavedFile } from "./download.ts";
import { errorMessage } from "./errors.ts";
import {
  formatDate,
  formatDateRange,
  formatDateTime,
  formatWindow,
  localeOptions,
  type LocaleOptions,
} from "./format.ts";
import {
  carrierLabel,
  checkMeaning,
  humanize,
  kindLabel,
  noteMeaning,
  reasonLabel,
} from "./labels.ts";
import { defineElement } from "./register.ts";
import {
  RECIPIENT_OUTCOMES,
  REPLACED_LABELS,
  SAMPLE_REFUSALS,
  SAMPLE_REFUSALS_FILE,
  STRINGS,
  fmt,
} from "./strings.ts";
import { baseStyles, dialogStyles } from "./styles.ts";

/** The largest .eml file Parcels reads (owner_tools.MAX_EML_BYTES). */
export const MAX_EML_BYTES = 1024 * 1024;

/** The e-mail to test: a parcel's, one under review, a filtered one, or a file's bytes in base64. */
export type EmailPick =
  | { parcel_id: string; origin_id: string }
  | { review_id: string }
  | { filtered_id: string }
  | { eml: string };

/** What a card is asked to open, and the button that gets focus back. */
export interface TestEmailRequest {
  pick: EmailPick;
  opener: HTMLElement | null;
}

export interface TestShipment {
  carrier: string | null;
  trackingNumber: string | null;
  kind: string | null;
  etaStart: string | null;
  etaEnd: string | null;
  windowStart: string | null;
  windowEnd: string | null;
  pickupPoint: string | null;
  /** A pickup or delivery code was found; the code itself isn't sent. */
  hasCode: boolean;
  collectBy: string | null;
  nextAttempt: string | null;
}

export interface TestReading {
  reader: string;
  kind: string;
  confidence: number | null;
  merchant: string | null;
  orderNumbers: string[];
  items: string[];
  /** What its recipient fields say: how, never who; null without any. */
  recipient: string | null;
  shipments: TestShipment[];
}

export interface TestSender {
  domain: string;
  authenticated: boolean;
  known: boolean;
  verified: boolean;
  shopify: boolean;
  method: string;
  reason: string | null;
}

export interface TestJoin {
  trackingNumber: string | null;
  /** The parcels it would join; a title is null for a parcel this user can't see. */
  parcels: { id: string; title: string | null }[];
}

export interface TestWould {
  action: string;
  reason: string | null;
  shipments: TestJoin[];
}

export interface TestAi {
  error: string | null;
  seconds: number | null;
  reading: TestReading | null;
  notes: string[];
}

export interface TestEmail {
  source: "mailbox" | "file";
  /** A file's checks, read as Gmail's or Outlook.com's server wrote them; null otherwise. */
  checkedAs: "google" | "microsoft" | null;
  subject: string;
  sender: string;
  received: string | null;
  /** The text Parcels read, codes and links' secrets hidden; null from an older version. */
  text: string | null;
  reading: TestReading;
  why: { sender: TestSender; notes: string[] };
  would: TestWould;
  ai: TestAi | null;
}

export interface ReplacedKind {
  kind: string;
  count: number;
  /** Numbers' formats only, never their values. */
  formats: { before: string; after: string }[];
}

/** One part of an e-mail as it was sent: never what it holds, nor a file's name. */
export interface SentPart {
  type: string;
  bytes: number | null;
  encoding: string | null;
  charset: string | null;
  file: boolean;
}

export interface EmailSample {
  ok: boolean;
  reason: string | null;
  file: SavedFile | null;
  originalText: string;
  sampleText: string;
  replaced: ReplacedKind[];
  /** How the e-mail was sent, when Parcels can't read it so. */
  parts: SentPart[];
}

type Json = Record<string, unknown>;
type Outcome = "idle" | "downloaded" | "shared" | "share-failed";

const SAMPLE_FILENAME = /^parcels-sample-\d{4}-\d{2}-\d{2}\.eml$/;
const METHODS: Readonly<Record<string, string>> = { dmarc: "DMARC", dkim: "DKIM" };
const AI_ERRORS: Readonly<Record<string, string>> = {
  not_configured: STRINGS.testAiNotConfigured,
  AITimeout: STRINGS.testAiTimeout,
  AIUnavailable: STRINGS.testAiUnavailable,
  AIRefused: STRINGS.testAiRefused,
  AIBadOutput: STRINGS.testAiBadOutput,
};

function record(value: unknown): Json | null {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Json)
    : null;
}

function text(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value : null;
}

function texts(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((item): item is string => typeof item === "string" && item.trim() !== "")
    : [];
}

function number(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function records(value: unknown): Json[] {
  return Array.isArray(value)
    ? value.map(record).filter((item): item is Json => item !== null)
    : [];
}

function label(labels: Readonly<Record<string, string>>, code: string): string {
  return Object.hasOwn(labels, code) ? (labels[code] ?? code) : humanize(code);
}

function normalizeShipment(data: Json): TestShipment {
  return {
    carrier: text(data.carrier),
    trackingNumber: text(data.tracking_number),
    kind: text(data.kind),
    etaStart: text(data.eta_start),
    etaEnd: text(data.eta_end),
    windowStart: text(data.window_start),
    windowEnd: text(data.window_end),
    pickupPoint: text(data.pickup_point),
    hasCode: data.has_code === true,
    collectBy: text(data.collect_by),
    nextAttempt: text(data.next_attempt),
  };
}

/** A reading as Home Assistant sends it; null when it isn't one. */
export function normalizeReading(value: unknown): TestReading | null {
  const data = record(value);
  if (!data || typeof data.kind !== "string") {
    return null;
  }
  return {
    reader: typeof data.reader === "string" ? data.reader : "",
    kind: data.kind,
    confidence: number(data.confidence),
    merchant: text(data.merchant),
    orderNumbers: texts(data.order_numbers),
    items: texts(data.items),
    recipient: text(data.recipient),
    shipments: records(data.shipments).map(normalizeShipment),
  };
}

function normalizeWould(value: unknown): TestWould {
  const data = record(value) ?? {};
  return {
    action: typeof data.action === "string" ? data.action : "",
    reason: text(data.reason),
    shipments: records(data.shipments).map((shipment) => ({
      trackingNumber: text(shipment.tracking_number),
      parcels: records(shipment.parcels).flatMap((parcel) =>
        typeof parcel.id === "string" ? [{ id: parcel.id, title: text(parcel.title) }] : [],
      ),
    })),
  };
}

function normalizeAi(value: unknown): TestAi | null {
  const data = record(value);
  if (!data) {
    return null;
  }
  return {
    error: text(data.error),
    seconds: number(data.seconds),
    reading: normalizeReading(data.reading),
    notes: texts(data.notes),
  };
}

/**
 * The numbers the local AI read in the e-mail, when the test asked it: the
 * sample replaces them too, as no reader of its own may read them.
 */
export function aiNumbers(ai: TestAi | null): string[] {
  const reading = ai?.reading;
  if (!reading) {
    return [];
  }
  const found = [
    ...reading.orderNumbers,
    ...reading.shipments.flatMap((shipment) =>
      shipment.trackingNumber ? [shipment.trackingNumber] : [],
    ),
  ];
  return [...new Set(found.filter((value) => value.length <= 64))].slice(0, 50);
}

/** Home Assistant's answer to parcels/test_email; null when it isn't one. */
export function normalizeTestEmail(value: unknown): TestEmail | null {
  const data = record(value);
  const reading = normalizeReading(data?.reading);
  if (!data || !reading) {
    return null;
  }
  const why = record(data.why) ?? {};
  const sender = record(why.sender) ?? {};
  return {
    source: data.source === "file" ? "file" : "mailbox",
    checkedAs:
      data.checked_as === "google" || data.checked_as === "microsoft" ? data.checked_as : null,
    subject: typeof data.subject === "string" ? data.subject : "",
    sender: typeof data.sender === "string" ? data.sender : "",
    received: text(data.received),
    text: typeof data.text === "string" ? data.text : null,
    reading,
    why: {
      sender: {
        domain: typeof sender.domain === "string" ? sender.domain : "",
        authenticated: sender.authenticated === true,
        known: sender.known === true,
        verified: sender.verified === true,
        shopify: sender.shopify === true,
        method: typeof sender.method === "string" ? sender.method : "none",
        reason: text(sender.reason),
      },
      notes: texts(why.notes),
    },
    would: normalizeWould(data.would),
    ai: normalizeAi(data.ai),
  };
}

/** Home Assistant's answer to parcels/test_email/sample; null when it isn't one. */
export function normalizeSample(value: unknown): EmailSample | null {
  const data = record(value);
  if (!data || typeof data.ok !== "boolean") {
    return null;
  }
  const eml = text(data.eml);
  const ok = data.ok && eml !== null;
  const filename =
    typeof data.filename === "string" && SAMPLE_FILENAME.test(data.filename)
      ? data.filename
      : "parcels-sample.eml";
  return {
    ok,
    reason: ok ? null : text(data.reason),
    file: ok && eml !== null ? { filename, mime: "message/rfc822", content: eml } : null,
    originalText: typeof data.original_text === "string" ? data.original_text : "",
    sampleText: typeof data.sample_text === "string" ? data.sample_text : "",
    replaced: records(data.replaced).flatMap((entry) =>
      typeof entry.kind === "string" && typeof entry.count === "number"
        ? [
            {
              kind: entry.kind,
              count: entry.count,
              formats: records(entry.formats).flatMap((format) =>
                typeof format.before === "string" && typeof format.after === "string"
                  ? [{ before: format.before, after: format.after }]
                  : [],
              ),
            },
          ]
        : [],
    ),
    parts: records(data.parts)
      .slice(0, 40)
      .flatMap((part) =>
        typeof part.type === "string"
          ? [
              {
                type: part.type,
                bytes: typeof part.bytes === "number" ? part.bytes : null,
                encoding: text(part.encoding),
                charset: text(part.charset),
                file: part.file === true,
              },
            ]
          : [],
      ),
  };
}

/** One part of an e-mail as sent: "text/html, 0 bytes, quoted-printable, utf-8". */
export function partText(part: SentPart): string {
  const pieces = [
    part.bytes === null
      ? part.type
      : part.bytes === 1
        ? fmt(STRINGS.testSamplePartByte, { type: part.type })
        : fmt(STRINGS.testSamplePartBytes, { type: part.type, bytes: part.bytes }),
    part.encoding,
    part.charset,
    part.file ? STRINGS.testSamplePartFile : null,
  ];
  return pieces.filter((piece): piece is string => Boolean(piece)).join(", ");
}

/** Who read the e-mail: a carrier's or a shop's reader, the local AI, or none. */
export function readerLabel(reader: string): string {
  if (!reader || reader === "none") {
    return STRINGS.testReaderNone;
  }
  if (reader === "ai") {
    return STRINGS.testReaderAi;
  }
  return carrierLabel({ carrier: reader, carrier_name: null }) ?? humanize(reader);
}

/** Why, about the sender: verified or not, and how; sent through Shopify. */
export function senderLines(sender: TestSender): string[] {
  const domain = sender.domain || STRINGS.testNone;
  const method = label(METHODS, sender.method);
  let line: string;
  if (sender.verified) {
    line = fmt(STRINGS.testSenderVerified, { domain, method });
  } else if (sender.authenticated) {
    line = fmt(STRINGS.testSenderUnknown, { domain, method });
  } else {
    line = fmt(STRINGS.testSenderUnverified, {
      domain,
      reason: reasonLabel(sender.reason ?? "not_aligned"),
    });
  }
  return sender.shopify ? [line, STRINGS.testSenderShopify] : [line];
}

/** A note's meaning, else the code made readable. */
export function noteText(code: string): string {
  return noteMeaning(code) ?? checkMeaning(code) ?? humanize(code);
}

/** What Parcels would do with the e-mail now, in sentences. */
export function wouldLines(would: TestWould): string[] {
  const reason = (fallback: string): string => reasonLabel(would.reason ?? fallback);
  switch (would.action) {
    case "apply": {
      if (!would.shipments.length) {
        return [STRINGS.testWouldNothing];
      }
      const several = would.shipments.length > 1;
      return would.shipments.map((shipment) => {
        const titles = shipment.parcels.map((parcel) => parcel.title ?? STRINGS.testWouldHidden);
        let line: string = STRINGS.testWouldOwn;
        if (titles.length === 1) {
          line = fmt(STRINGS.testWouldJoin, { parcels: titles[0] ?? "" });
        } else if (titles.length > 1) {
          line = fmt(STRINGS.testWouldJoinMany, { parcels: titles.join(", ") });
        }
        return several && shipment.trackingNumber ? `${shipment.trackingNumber}: ${line}` : line;
      });
    }
    case "review":
      return [fmt(STRINGS.testWouldReview, { reason: reason("low_confidence") })];
    case "ai":
      return [fmt(STRINGS.testWouldAi, { reason: reason("low_confidence") })];
    case "filtered":
      return [STRINGS.testWouldFiltered];
    case "ignore":
      return [
        would.reason === "ignored_sender" ? STRINGS.testWouldIgnored : STRINGS.testWouldUnverified,
      ];
    case "not_parcel":
      return [STRINGS.testWouldNotParcel];
    case "refund":
      return [STRINGS.testWouldRefund];
    case "return":
      return [STRINGS.testWouldReturn];
    default:
      return [fmt(STRINGS.testWouldUnknown, { action: would.action || "?" })];
  }
}

/** Why the local AI gave no reading. */
export function aiErrorText(error: string): string {
  return Object.hasOwn(AI_ERRORS, error) ? (AI_ERRORS[error] ?? error) : STRINGS.testAiFailed;
}

/** "Answered in 34 s.": tenths below 10 s. */
export function secondsText(seconds: number, locale: LocaleOptions): string {
  if (Math.round(seconds * 10) === 10) {
    return STRINGS.testAiTimeOne;
  }
  let value: string;
  try {
    value = new Intl.NumberFormat(locale.language, {
      maximumFractionDigits: seconds < 10 ? 1 : 0,
    }).format(seconds);
  } catch {
    value = String(Math.round(seconds));
  }
  return fmt(STRINGS.testAiTime, { seconds: value });
}

/** What a sample replaced of one kind: "Tracking numbers: 2 (S10 → S10)". */
export function replacedText(entry: ReplacedKind): string {
  const line = fmt(STRINGS.testSampleCount, {
    kind: label(REPLACED_LABELS, entry.kind),
    count: entry.count,
  });
  const formats = [
    ...new Set(entry.formats.map((format) => fmt(STRINGS.testSampleFormats, format))),
  ];
  return formats.length ? `${line} (${formats.join(", ")})` : line;
}

/** Why there's no sample, of an e-mail from a mailbox or of an .eml file. */
export function refusalText(reason: string | null, source: "mailbox" | "file" = "mailbox"): string {
  const reasons =
    source === "file" && reason && Object.hasOwn(SAMPLE_REFUSALS_FILE, reason)
      ? SAMPLE_REFUSALS_FILE
      : SAMPLE_REFUSALS;
  const why = reason && Object.hasOwn(reasons, reason) ? reasons[reason] : null;
  return why ? `${STRINGS.testSampleRefused} ${why}` : STRINGS.testSampleRefused;
}

/** A file's bytes in base64, as the page sends an .eml file. */
export async function fileToBase64(file: Blob): Promise<string> {
  const bytes = new Uint8Array(await file.arrayBuffer());
  let binary = "";
  for (let start = 0; start < bytes.length; start += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(start, start + 0x8000));
  }
  return btoa(binary);
}

function fact(name: string, value: string | null): TemplateResult | typeof nothing {
  return value ? html`<dt>${name}</dt><dd>${value}</dd>` : nothing;
}

export class ParcelsTestEmailDialog extends ParcelsDialogBase {
  static override properties: PropertyDeclarations = {
    locale: { attribute: false },
    _test: { state: true },
    _fileName: { state: true },
    _ai: { state: true },
    _aiBusy: { state: true },
    _aiError: { state: true },
    _sample: { state: true },
    _sampleBusy: { state: true },
    _sampleError: { state: true },
    _shareable: { state: true },
    _outcome: { state: true },
  };

  static override styles: CSSResultGroup = [
    baseStyles,
    dialogStyles,
    css`
      @media (min-width: 601px) and (min-height: 501px) {
        dialog {
          width: min(
            960px,
            calc(100vw - 32px - var(--parcels-inset-left) - var(--parcels-inset-right))
          );
        }
      }
      .dialog-content > p {
        margin: 0 0 12px;
      }
      section {
        margin-top: 16px;
      }
      .facts {
        display: grid;
        grid-template-columns: minmax(7rem, max-content) minmax(0, 1fr);
        gap: 4px 12px;
        margin: 0 0 8px;
        font-size: 0.875rem;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul,
      .lines {
        margin: 0;
        padding-inline-start: 18px;
      }
      .lines {
        font-size: 0.875rem;
        overflow-wrap: anywhere;
      }
      .sub-title {
        margin: 12px 0 4px;
        font-size: 0.8125rem;
        font-weight: 600;
        color: var(--secondary-text-color, #727272);
      }
      .status {
        margin: 8px 0 0;
      }
      .status:empty {
        margin: 0;
      }
      .alert {
        margin: 12px 0 0;
      }
      .compare {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }
      .compare section {
        margin-top: 4px;
      }
      @media (max-width: 700px) {
        .compare {
          grid-template-columns: minmax(0, 1fr);
        }
      }
      .mail-text {
        max-height: 40vh;
        overflow: auto;
        padding: 8px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 8px;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        font-family: var(--code-font-family, ui-monospace, monospace);
        font-size: 0.8125rem;
        line-height: 1.4;
      }
      .row-actions {
        margin-top: 8px;
      }
      .read-text {
        margin-top: 8px;
      }
      .read-text summary {
        cursor: pointer;
      }
    `,
  ];

  declare locale: LocaleOptions;
  declare private _test: TestEmail | null;
  /** The name of the .eml file being read; null for an e-mail from a mailbox. */
  declare private _fileName: string | null;
  declare private _ai: TestAi | null;
  declare private _aiBusy: boolean;
  declare private _aiError: string | null;
  declare private _sample: EmailSample | null;
  declare private _sampleBusy: boolean;
  declare private _sampleError: string | null;
  /** The sample as the share sheet takes it; null where files can't be shared. */
  declare private _shareable: File | null;
  declare private _outcome: Outcome;
  private _pick: EmailPick | null = null;
  /** Counts openings and closings, so that a late answer for another e-mail is dropped. */
  private _request = 0;

  constructor() {
    super();
    this.locale = localeOptions(undefined);
    this._test = null;
    this._fileName = null;
    this._ai = null;
    this._aiBusy = false;
    this._aiError = null;
    this._sample = null;
    this._sampleBusy = false;
    this._sampleError = null;
    this._shareable = null;
    this._outcome = "idle";
  }

  /** Opens the dialog on an e-mail and reads it; `returnFocus` runs when it closes. */
  async open(pick: EmailPick, returnFocus: ReturnFocus | null = null): Promise<void> {
    this._reset();
    this._pick = pick;
    await this.showDialog(returnFocus);
    await this._load();
  }

  /** Opens the dialog on an .eml file the user chose, of at most 1 MB, sent as base64. */
  async openFile(file: File, returnFocus: ReturnFocus | null = null): Promise<void> {
    this._reset();
    this._fileName = file.name || null;
    await this.showDialog(returnFocus);
    if (file.size > MAX_EML_BYTES) {
      this._error = STRINGS.testFileTooLarge;
      return;
    }
    const request = this._request;
    let eml: string;
    try {
      eml = await fileToBase64(file);
    } catch {
      if (request === this._request && this.isOpen) {
        this._error = STRINGS.testFileUnreadable;
      }
      return;
    }
    if (request !== this._request || !this.isOpen) {
      return;
    }
    this._pick = { eml };
    await this._load();
  }

  protected override dialogClosed(): void {
    this._reset();
  }

  private _reset(): void {
    this._request += 1;
    this._pick = null;
    this._test = null;
    this._fileName = null;
    this._ai = null;
    this._aiBusy = false;
    this._aiError = null;
    this._sample = null;
    this._sampleBusy = false;
    this._sampleError = null;
    this._shareable = null;
    this._outcome = "idle";
  }

  /** Asks Home Assistant how Parcels reads the e-mail; only the answer for this opening counts. */
  private async _load(): Promise<void> {
    const hass = this.hass;
    const pick = this._pick;
    if (!hass || !pick || !this.isOpen) {
      return;
    }
    const request = this._request;
    try {
      const answer = await callParcelsCommand<unknown>(hass, "test_email", { ...pick });
      if (request !== this._request || !this.isOpen) {
        return;
      }
      this._test = normalizeTestEmail(answer);
      if (this._test === null) {
        this._error = STRINGS.testEmailFailed;
      }
    } catch (error) {
      if (request === this._request && this.isOpen) {
        this._error = fmt(STRINGS.actionFailed, { message: errorMessage(error) });
      }
    }
  }

  private async _readWithAi(): Promise<void> {
    const hass = this.hass;
    const pick = this._pick;
    if (!hass || !pick || this._aiBusy) {
      return;
    }
    const request = this._request;
    this._aiBusy = true;
    this._aiError = null;
    this._ai = null;
    try {
      const answer = await callParcelsCommand<unknown>(hass, "test_email", {
        ...pick,
        use_ai: true,
      });
      if (request !== this._request || !this.isOpen) {
        return;
      }
      this._ai = normalizeTestEmail(answer)?.ai ?? null;
      if (this._ai === null) {
        this._aiError = STRINGS.testAiFailed;
      }
    } catch (error) {
      if (request === this._request && this.isOpen) {
        this._aiError = fmt(STRINGS.actionFailed, { message: errorMessage(error) });
      }
    } finally {
      if (request === this._request) {
        this._aiBusy = false;
      }
    }
  }

  private async _makeSample(): Promise<void> {
    const hass = this.hass;
    const pick = this._pick;
    if (!hass || !pick || this._sampleBusy) {
      return;
    }
    const request = this._request;
    this._sampleBusy = true;
    this._sampleError = null;
    this._sample = null;
    this._shareable = null;
    this._outcome = "idle";
    try {
      const answer = await callParcelsCommand<unknown>(hass, "test_email/sample", {
        ...pick,
        numbers: aiNumbers(this._ai),
      });
      if (request !== this._request || !this.isOpen) {
        return;
      }
      const sample = normalizeSample(answer);
      this._sample = sample;
      this._shareable = sample?.file ? shareableFile(sample.file) : null;
      if (sample === null) {
        this._sampleError = STRINGS.testSampleRefused;
      }
    } catch (error) {
      if (request === this._request && this.isOpen) {
        this._sampleError = fmt(STRINGS.actionFailed, { message: errorMessage(error) });
      }
    } finally {
      if (request === this._request) {
        this._sampleBusy = false;
      }
    }
  }

  private _download(): void {
    const file = this._sample?.file;
    if (!file) {
      return;
    }
    downloadFile(file);
    this._outcome = "downloaded";
  }

  private async _share(): Promise<void> {
    const file = this._sample?.file;
    const shared = this._shareable;
    if (!file || !shared) {
      return;
    }
    this._outcome = "idle";
    try {
      await navigator.share({ files: [shared], title: file.filename });
      this._outcome = "shared";
    } catch (err) {
      if (!(err instanceof DOMException && err.name === "AbortError")) {
        this._outcome = "share-failed";
      }
    }
  }

  protected override renderContent(): TemplateResult {
    const test = this._test;
    let body: TemplateResult | typeof nothing = nothing;
    if (test) {
      body = this._renderTest(test);
    } else if (!this._error) {
      body = html`<p class="hint" role="status">${STRINGS.testEmailLoading}</p>`;
    }
    return html`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${STRINGS.testEmailTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${STRINGS.close}
          title=${STRINGS.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <p class="hint">${STRINGS.testEmailIntro}</p>
        ${body}
      </div>
      ${this._error
        ? html`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`
        : nothing}
      <div class="dialog-actions">
        <span class="spacer"></span>
        <button type="button" class="btn" data-autofocus @click=${this.closeDialog}>
          ${STRINGS.close}
        </button>
      </div>
    `;
  }

  private _renderTest(test: TestEmail): TemplateResult {
    const notes = test.why.notes;
    return html`<dl class="facts" data-email>
        <dt>${STRINGS.testSubject}</dt>
        <dd>${test.subject || STRINGS.testNone}</dd>
        <dt>${STRINGS.testFrom}</dt>
        <dd>${test.sender || STRINGS.testNone}</dd>
        ${fact(STRINGS.testReceived, test.received ? formatDateTime(test.received, this.locale) : null)}
      </dl>
      <p class="hint" data-source>${this._sourceText(test)}</p>
      <section aria-labelledby="test-reading-title">
        <h3 class="section-title" id="test-reading-title">${STRINGS.testReadingTitle}</h3>
        ${this._renderReading(test.reading, "parcels")}
        ${test.text === null
          ? nothing
          : html`<details class="read-text" data-read-text>
              <summary>${STRINGS.testReadText}</summary>
              <p class="hint">${STRINGS.testReadTextHint}</p>
              ${test.text
                ? html`<div
                    class="mail-text"
                    role="region"
                    tabindex="0"
                    aria-label=${STRINGS.testReadText}
                    data-text
                  >${test.text}</div>`
                : html`<p class="hint" data-text-empty>${STRINGS.testReadTextEmpty}</p>`}
            </details>`}
      </section>
      <section aria-labelledby="test-why-title">
        <h3 class="section-title" id="test-why-title">${STRINGS.testWhyTitle}</h3>
        <ul class="lines" data-why>
          ${senderLines(test.why.sender).map((line) => html`<li>${line}</li>`)}
        </ul>
        ${notes.length
          ? html`<p class="sub-title" id="test-notes-title">${STRINGS.testNotes}</p>
              <ul class="lines" aria-labelledby="test-notes-title" data-notes>
                ${notes.map((code) => html`<li>${noteText(code)}</li>`)}
              </ul>`
          : nothing}
      </section>
      <section aria-labelledby="test-would-title">
        <h3 class="section-title" id="test-would-title">${STRINGS.testWouldTitle}</h3>
        <ul class="lines" data-would>
          ${wouldLines(test.would).map((line) => html`<li>${line}</li>`)}
        </ul>
      </section>
      ${this._renderAi()} ${this._renderSample()}`;
  }

  /** Where the e-mail came from; for a file, whose checks its sender's verdict rests on. */
  private _sourceText(test: TestEmail): string {
    if (test.source === "mailbox") {
      return STRINGS.testFromMailbox;
    }
    const from = this._fileName
      ? fmt(STRINGS.testFromFile, { name: this._fileName })
      : STRINGS.testFromAFile;
    const checks = test.checkedAs
      ? fmt(STRINGS.testCheckedAs, {
          provider: test.checkedAs === "google" ? STRINGS.testGmail : STRINGS.testOutlook,
        })
      : STRINGS.testNotChecked;
    return `${from} ${checks}`;
  }

  private _renderReading(reading: TestReading, reader: string): TemplateResult {
    const confidence =
      reading.confidence === null
        ? null
        : fmt(STRINGS.statsPercent, { percent: Math.round(reading.confidence * 100) });
    return html`<dl class="facts" data-reading=${reader}>
        ${fact(STRINGS.testReader, readerLabel(reading.reader))}
        ${fact(STRINGS.testKind, kindLabel(reading.kind))}
        ${fact(STRINGS.testConfidence, confidence)} ${fact(STRINGS.testShop, reading.merchant)}
        ${fact(STRINGS.testOrders, reading.orderNumbers.join(", ") || null)}
        ${fact(
          STRINGS.testRecipient,
          reading.recipient ? label(RECIPIENT_OUTCOMES, reading.recipient) : null,
        )}
        ${reading.items.length
          ? html`<dt>${STRINGS.testItems}</dt>
              <dd>
                <ul>
                  ${reading.items.map((item) => html`<li>${item}</li>`)}
                </ul>
              </dd>`
          : nothing}
      </dl>
      ${reading.shipments.length
        ? reading.shipments.map(
            (shipment, index) =>
              html`<p class="sub-title">${fmt(STRINGS.testShipment, { number: index + 1 })}</p>
                ${this._renderShipment(shipment)}`,
          )
        : html`<p class="hint">${STRINGS.testNoShipment}</p>`}`;
  }

  private _renderShipment(shipment: TestShipment): TemplateResult {
    const locale = this.locale;
    const carrier = shipment.carrier
      ? (carrierLabel({ carrier: shipment.carrier, carrier_name: null }) ??
        humanize(shipment.carrier))
      : STRINGS.testNone;
    const expected = shipment.etaStart
      ? formatDateRange(shipment.etaStart, shipment.etaEnd ?? shipment.etaStart, locale)
      : null;
    return html`<dl class="facts">
      ${fact(STRINGS.testCarrier, carrier)}
      ${fact(STRINGS.testNumber, shipment.trackingNumber ?? STRINGS.testNone)}
      ${fact(STRINGS.testStatus, shipment.kind ? kindLabel(shipment.kind) : null)}
      ${fact(STRINGS.testExpected, expected)}
      ${fact(STRINGS.testWindow, formatWindow(shipment.windowStart, shipment.windowEnd, locale))}
      ${fact(STRINGS.testPickupPoint, shipment.pickupPoint)}
      ${fact(STRINGS.testCode, shipment.hasCode ? STRINGS.testCodeFound : null)}
      ${fact(STRINGS.testCollectBy, shipment.collectBy ? formatDate(shipment.collectBy, locale) : null)}
      ${fact(
        STRINGS.testNextAttempt,
        shipment.nextAttempt ? formatDate(shipment.nextAttempt, locale) : null,
      )}
    </dl>`;
  }

  private _renderAi(): TemplateResult {
    const ai = this._ai;
    return html`<section aria-labelledby="test-ai-title" data-ai-section>
      <h3 class="section-title" id="test-ai-title">${STRINGS.testAiTitle}</h3>
      <p class="hint" id="test-ai-hint">${STRINGS.testAiHint}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          data-ai
          aria-describedby="test-ai-hint"
          aria-disabled=${this._aiBusy ? "true" : "false"}
          @click=${this._readWithAi}
        >
          <ha-icon icon="mdi:robot-outline" aria-hidden="true"></ha-icon>${STRINGS.testAiRead}
        </button>
      </div>
      <p class="hint status" role="status" data-ai-status>${this._aiStatus()}</p>
      ${ai?.reading ? this._renderReading(ai.reading, "ai") : nothing}
      ${ai?.notes.length
        ? html`<ul class="lines" data-ai-notes>
            ${ai.notes.map((code) => html`<li>${noteText(code)}</li>`)}
          </ul>`
        : nothing}
    </section>`;
  }

  private _aiStatus(): string {
    if (this._aiBusy) {
      return STRINGS.testAiReading;
    }
    if (this._aiError) {
      return this._aiError;
    }
    const ai = this._ai;
    if (!ai) {
      return "";
    }
    const time = ai.seconds === null ? "" : secondsText(ai.seconds, this.locale);
    let said = "";
    if (ai.error) {
      said = aiErrorText(ai.error);
    } else if (!ai.reading) {
      said = STRINGS.testAiRejected;
    }
    return [said, time].filter(Boolean).join(" ");
  }

  private _renderSample(): TemplateResult {
    const sample = this._sample;
    return html`<section aria-labelledby="test-sample-title" data-sample-section>
      <h3 class="section-title" id="test-sample-title">${STRINGS.testSampleTitle}</h3>
      <p class="hint" id="test-sample-hint">${STRINGS.testSampleHint}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          data-sample
          aria-describedby="test-sample-hint"
          aria-disabled=${this._sampleBusy ? "true" : "false"}
          @click=${this._makeSample}
        >
          <ha-icon icon="mdi:incognito" aria-hidden="true"></ha-icon>${STRINGS.testSampleMake}
        </button>
      </div>
      <p class="hint status" role="status" data-sample-status>${this._sampleStatus()}</p>
      ${sample && !sample.ok && sample.parts.length
        ? html`<p class="sub-title" id="test-parts-title">${STRINGS.testSampleParts}</p>
            <ul class="lines" aria-labelledby="test-parts-title" data-parts>
              ${sample.parts.map((part) => html`<li>${partText(part)}</li>`)}
            </ul>`
        : nothing}
      ${sample?.ok && sample.file ? this._renderReview(sample, sample.file) : nothing}
    </section>`;
  }

  private _sampleStatus(): string {
    if (this._sampleBusy) {
      return STRINGS.testSampleMaking;
    }
    if (this._sampleError) {
      return this._sampleError;
    }
    const sample = this._sample;
    if (!sample) {
      return "";
    }
    return sample.ok
      ? STRINGS.testSampleSame
      : refusalText(sample.reason, this._test?.source ?? "mailbox");
  }

  /** The original and the sample side by side, with what was replaced, before the download. */
  private _renderReview(sample: EmailSample, file: SavedFile): TemplateResult {
    return html`<div class="alert warning" data-sample-warning>
        <ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon>
        <span class="grow">${STRINGS.testSampleWarning}</span>
      </div>
      <!-- Each text is the region, named by its title: the sections only group,
           so no two landmarks share a name. -->
      <div class="compare">
        <section>
          <p class="sub-title" id="test-original-title">${STRINGS.testSampleOriginal}</p>
          <div
            class="mail-text"
            role="region"
            tabindex="0"
            aria-labelledby="test-original-title"
            data-original
          >${sample.originalText}</div>
        </section>
        <section>
          <p class="sub-title" id="test-copy-title">${STRINGS.testSampleCopy}</p>
          <div
            class="mail-text"
            role="region"
            tabindex="0"
            aria-labelledby="test-copy-title"
            data-sample-text
          >${sample.sampleText}</div>
        </section>
      </div>
      ${sample.replaced.length
        ? html`<p class="sub-title" id="test-replaced-title">${STRINGS.testSampleReplaced}</p>
            <ul class="lines" aria-labelledby="test-replaced-title" data-replaced>
              ${sample.replaced.map((entry) => html`<li>${replacedText(entry)}</li>`)}
            </ul>`
        : nothing}
      <div class="row-actions">
        ${this._shareable
          ? html`<button type="button" class="btn" data-share @click=${this._share}>
              <ha-icon icon="mdi:share-variant" aria-hidden="true"></ha-icon>${STRINGS.testSampleShare}
            </button>`
          : nothing}
        <button type="button" class="btn primary" data-download @click=${this._download}>
          <ha-icon icon="mdi:download" aria-hidden="true"></ha-icon>${STRINGS.testSampleDownload}
        </button>
      </div>
      <p class="hint status" role="status" data-outcome>${this._outcomeText(file)}</p>`;
  }

  private _outcomeText(file: SavedFile): string {
    switch (this._outcome) {
      case "downloaded":
        return fmt(STRINGS.testSampleDownloaded, { filename: file.filename });
      case "shared":
        return STRINGS.testSampleShared;
      case "share-failed":
        return STRINGS.testSampleShareFailed;
      default:
        return "";
    }
  }
}

defineElement("parcels-test-email-dialog", ParcelsTestEmailDialog);

declare global {
  interface HTMLElementTagNameMap {
    "parcels-test-email-dialog": ParcelsTestEmailDialog;
  }
}
