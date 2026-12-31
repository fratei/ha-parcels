/** The parcel details dialog shared by the week and list cards. */
import {
  css,
  html,
  nothing,
  type CSSResultGroup,
  type PropertyDeclarations,
  type PropertyValues,
  type TemplateResult,
} from "lit";
import { live } from "lit/directives/live.js";
import { repeat } from "lit/directives/repeat.js";
import { styleMap } from "lit/directives/style-map.js";
import { callParcelsCommand, callParcelsService, callParcelsServiceForParcel } from "./api.ts";
import { concernNotice, estimateReason, estimateText } from "./attention.ts";
import { canCheckAgain, checkAgainText, normalizeCheckAgain } from "./check-again.ts";
import { diffDays, parseInstant } from "./dates.ts";
import {
  amazonTrackingLine,
  candidateLabel,
  candidateLines,
  couldAlsoBe,
  namesPackage,
  orderAndPackage,
  packageLine,
  packageName,
} from "./describe.ts";
import {
  ParcelsDialogBase,
  OPEN_RETURN_EVENT,
  TEST_EMAIL_EVENT,
  type ReturnFocus,
} from "./dialog-base.ts";
import { errorMessage, isPrivateError } from "./errors.ts";
import {
  collectByFact,
  deliveredFact,
  EXPECTED_FORMAT,
  nextAttemptFact,
  statusFact,
} from "./facts.ts";
import {
  dayKey,
  formatDate,
  formatDateRange,
  formatDateTime,
  formatDateTimeRange,
  formatDayWithoutTime,
  formatWindow,
  localeOptions,
  MEDIUM_DATE,
  type LocaleOptions,
} from "./format.ts";
import {
  dateFormToUpdate,
  dateProblem,
  isValidSplit,
  numberProblem,
  parcelToDateForm,
  type DateForm,
  type FormProblem,
} from "./forms.ts";
import { shipmentPackages } from "./groups.ts";
import {
  carrierLabel,
  etaSourceLabel,
  homeLabel,
  inferredNotice,
  mergeReasonLabel,
  parcelAppName,
  parcelStatusLabel,
  parcelTitle,
  personName,
  sourceLabel,
  statusLabel,
} from "./labels.ts";
import { normalizeDetails } from "./normalize.ts";
import { holdersOf, orderLabel, ridersOf } from "./riders.ts";
import {
  originEntries,
  originRows,
  originsTitle,
  partLabel,
  restoreOutcome,
  rowIds,
  splitBlockedReason,
  type OriginEntry,
  type OriginRow,
  type RestoreOutcome,
} from "./origins.ts";
import {
  alsoPossible,
  amazonMark,
  boxDone,
  etaRange,
  holderOf,
  makesPrivate,
  packagesConflict,
  possibleGroups,
  possibleMatches,
  rankMergeCandidates,
  rankPossible,
  searchCandidates,
  type DayContext,
  type MergeCandidates,
  type PossibleMatch,
} from "./parcels.ts";
import { defineElement } from "./register.ts";
import { RETURN_ICON, returnState, returnsOfParcel } from "./returns.ts";
import { isActiveStatus, shownStatus, statusColor } from "./status.ts";
import { STRINGS, fmt } from "./strings.ts";
import { baseStyles, dialogStyles } from "./styles.ts";
import { canShare, customsText, notReceivedText, payThroughText, shareText, spelledOut } from "./share.ts";
import type { TestEmailRequest } from "./test-email-dialog.ts";
import { safeHttpsUrl } from "./url.ts";
import type {
  CustomerReturn,
  HomeKind,
  OrderInfo,
  OrderLink,
  Parcel,
  ParcelDetails,
  ReturnWindow,
  Snapshot,
  TimelineEntry,
} from "./types.ts";

type Mode = "view" | "date" | "number" | "merge" | "split" | "archive" | "code" | "share" | "help";

/** "Merge anyway" takes no press this soon after the question (#45). */
const MERGE_ANYWAY_DELAY_MS = 600;
/** The headings focus goes to once a question is answered (#46 review 3). */
const STATUS_HEADING = "status-title";
// The Undo of the automatic merge's notice, and of the one of merges by hand.
const AUTO_UNDO = "[data-undo-merge]";
const HAND_UNDO = "[data-undo-hand-merge]";
const RIDING_HEADING = "riding-title";
const POSSIBLE_HEADING = "possible-title";

/** A possible match's line, kept by key so that focus stays with it as others go. */
function matchKey(match: PossibleMatch): string {
  return `${match.suggestionId}\n${match.parcel.id}`;
}
type CopyState = "idle" | "copied" | "failed";
type ShareState = "idle" | "shared" | "copied" | "failed";

/** Copies text; without the Clipboard API (plain http), selects the field and asks the browser. */
async function copyText(text: string, field: HTMLTextAreaElement | null): Promise<boolean> {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    // Not available: the selected text, below.
  }
  field?.focus();
  field?.select();
  try {
    return document.execCommand("copy");
  } catch {
    return false;
  }
}

/** How `open` shows the parcel: `mode: "number"` starts on the form for its tracking number. */
export interface DetailsOpenOptions {
  mode?: "number";
}

const RESTORE_NOTICES: Record<RestoreOutcome["notice"], string> = {
  restored: STRINGS.restoredNotice,
  elsewhere: STRINGS.restoredElsewhereNotice,
  review: STRINGS.restoredReviewNotice,
  noParcel: STRINGS.restoredNoParcelNotice,
};

/** What a row action of the "E-mails" section did. */
interface OriginNotice {
  text: string;
  /** Takes the action back; null when it can't be. */
  undo: (() => void) | null;
  /** A parcel the notice can show. */
  show: string | null;
}

const EMPTY_DATE_FORM: DateForm = { eta_start: "", eta_end: "", window_start: "", window_end: "" };
/** The merge picker gets a search field above this many candidates. */
const SEARCH_FROM = 6;

function newestFirst(entries: readonly TimelineEntry[]): TimelineEntry[] {
  return entries
    .map((entry, index) => ({ entry, index, time: parseInstant(entry.time) ?? -Infinity }))
    .sort((a, b) => b.time - a.time || b.index - a.index)
    .map(({ entry }) => entry);
}

/** One day's notes of what Home Assistant saw at the door, of one kind, between two statuses. */
interface NoteRow {
  home: HomeKind;
  count: number;
  /** The oldest note's time, and the newest's. */
  first: string;
  last: string;
}

/**
 * The timeline's rows, newest first: its entries, but between two statuses
 * one day's notes of the door of one kind make one row, where its newest
 * note would be, so that notes don't crowd the statuses out.
 */
function timelineRows(
  timeline: readonly TimelineEntry[],
  locale: LocaleOptions,
): Array<TimelineEntry | NoteRow> {
  const rows: Array<TimelineEntry | NoteRow> = [];
  let notes = new Map<string, NoteRow>();
  for (const entry of newestFirst(timeline)) {
    if (!entry.home) {
      notes = new Map();
      rows.push(entry);
      continue;
    }
    const key = `${entry.home} ${dayKey(entry.time, locale)}`;
    const row = notes.get(key);
    if (row) {
      row.count += 1;
      row.first = entry.time;
    } else {
      const added: NoteRow = { home: entry.home, count: 1, first: entry.time, last: entry.time };
      notes.set(key, added);
      rows.push(added);
    }
  }
  return rows;
}

/** Tells a parcel's automatic merge from a later one, or null when it has none. */
function mergeKey(parcel: Parcel): string | null {
  const merge = parcel.auto_merged;
  return merge ? JSON.stringify([parcel.id, merge.origin, merge.at]) : null;
}

/** Tells what the user merged into a parcel by hand from a later merge, or null. */
function handMergeKey(parcel: Parcel): string | null {
  const merge = parcel.hand_merged;
  return merge ? JSON.stringify(["hand", parcel.id, merge.at, merge.parcels]) : null;
}

export class ParcelsDetailsDialog extends ParcelsDialogBase {
  static override properties: PropertyDeclarations = {
    snapshot: { attribute: false },
    locale: { attribute: false },
    _parcelId: { state: true },
    _details: { state: true },
    _loading: { state: true },
    _loadError: { state: true },
    _loadPrivate: { state: true },
    _mode: { state: true },
    _copyState: { state: true },
    _shareNumber: { state: true },
    _shareCode: { state: true },
    _shareState: { state: true },
    _dateForm: { state: true },
    _formError: { state: true },
    _numberForm: { state: true },
    _numberError: { state: true },
    _mergeTarget: { state: true },
    _mergeQuery: { state: true },
    _mergeOlder: { state: true },
    _mergeHint: { state: true },
    _mergeAsk: { state: true },
    _splitSelection: { state: true },
    _pendingPrivate: { state: true },
    _pendingReminder: { state: true },
    _checking: { state: true },
    _checkStatus: { state: true },
    _originsOpen: { state: true },
    _originals: { state: true },
    _openFolds: { state: true },
    _originNotice: { state: true },
    _settledMerge: { state: true },
    _partsGone: { state: true },
  };

  static override styles: CSSResultGroup = [
    baseStyles,
    dialogStyles,
    css`
      .alert-buttons {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 8px;
      }
      .merge-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        min-width: 0;
        margin: 8px 0 0;
        padding: 0;
        border: 0;
      }
      .merge-option {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
        cursor: pointer;
      }
      .merge-option:has(input:checked) {
        border-color: var(--primary-color, #03a9f4);
        box-shadow: inset 0 0 0 1px var(--primary-color, #03a9f4);
      }
      .merge-option input {
        flex: none;
        width: 18px;
        height: 18px;
        margin: 1px 0 0;
        accent-color: var(--primary-color, #03a9f4);
      }
      .merge-lines {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        font-size: 0.875rem;
      }
      .merge-line {
        overflow-wrap: anywhere;
      }
      .merge-line.items {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .merge-hint {
        color: var(--error-color, #db4437);
      }
      .merge-line.ruled-out {
        display: flex;
        align-items: flex-start;
        gap: 4px;
        color: var(--error-color, #db4437);
        --mdc-icon-size: 16px;
      }
      .possible-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .possible-list + .hint {
        margin-top: 12px;
      }
      .possible-item {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
      }
      .possible-item .merge-lines {
        flex: 1 1 12rem;
      }
      .possible-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
      }
      .facts {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 8px 0 0;
      }
      .facts > div {
        display: grid;
        grid-template-columns: minmax(6rem, 32%) minmax(0, 1fr);
        gap: 12px;
        align-items: baseline;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .link {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        margin-inline-start: 8px;
        --mdc-icon-size: 16px;
      }
      .copy-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .copy-row input {
        flex: 1 1 12rem;
        width: auto;
        min-width: 0;
        font-family: var(--code-font-family, monospace);
      }
      .copy-status:empty {
        display: none;
      }
      .counter {
        text-align: center;
        padding: 8px 0 16px;
      }
      .counter p {
        margin: 4px 0;
      }
      .counter-code {
        font-size: 3rem;
        font-weight: 600;
        letter-spacing: 0.15em;
        font-variant-numeric: tabular-nums;
        font-family: var(--code-font-family, monospace);
        overflow-wrap: anywhere;
        user-select: all;
      }
      .share-text {
        display: block;
        width: 100%;
        box-sizing: border-box;
        margin-top: 12px;
        font: inherit;
        resize: vertical;
      }
      .copy-status {
        flex-basis: 100%;
      }
      .switch-row {
        margin-top: 12px;
      }
      .origins > summary {
        cursor: pointer;
      }
      .recipient-hint {
        display: block;
        margin-top: 2px;
      }
      .origins > .hint {
        margin-bottom: 8px;
      }
      .origin-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .origin-list .origin-list {
        margin-top: 6px;
      }
      .origin {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
        font-size: 0.875rem;
      }
      .origin .row-actions {
        margin-top: 6px;
      }
      .origin-line {
        overflow-wrap: anywhere;
      }
      .origin-items {
        margin: 2px 0 0;
        padding-inline-start: 18px;
        overflow-wrap: anywhere;
      }
      span.origin-items {
        display: flex;
        flex-direction: column;
        padding-inline-start: 0;
      }
      .fold-toggle {
        display: inline-flex;
        align-items: center;
        gap: 2px;
        padding-inline-start: 0;
        text-align: start;
        --mdc-icon-size: 18px;
      }
      .split-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
      }
      .split-row {
        align-items: flex-start;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
      }
      .split-row input {
        flex: none;
        width: 18px;
        height: 18px;
        margin: 1px 0 0;
      }
      .origin-body {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        font-size: 0.875rem;
      }
      .timeline {
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .timeline li {
        position: relative;
        padding: 0 0 12px 22px;
      }
      .timeline li::before {
        content: "";
        position: absolute;
        inset-inline-start: 5px;
        top: 14px;
        bottom: 0;
        border-inline-start: 2px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .timeline li:last-child::before {
        display: none;
      }
      .timeline .dot {
        position: absolute;
        inset-inline-start: 0;
        top: 4px;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        background: var(--dot-color);
      }
      .timeline .entry-title {
        font-weight: 500;
      }
      .timeline .entry-meta {
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
      }
      .timeline li.note {
        padding-bottom: 8px;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .timeline li.note .entry-title {
        font-weight: 400;
      }
      .timeline li.note .entry-meta {
        font-size: 0.75rem;
      }
      .timeline li.note .dot {
        top: 5px;
        inset-inline-start: 2px;
        width: 8px;
        height: 8px;
      }
      fieldset {
        margin: 0;
        padding: 0;
        border: none;
      }
      legend {
        margin-bottom: 8px;
        padding: 0;
      }
    `,
  ];

  /** The latest snapshot, from the card. */
  declare snapshot: Snapshot | null;
  declare locale: LocaleOptions;
  declare private _parcelId: string | null;
  declare private _details: ParcelDetails | null;
  declare private _loading: boolean;
  declare private _loadError: string | null;
  /** The parcel is someone else's private one: nothing to retry. */
  declare private _loadPrivate: boolean;
  declare private _mode: Mode;
  declare private _copyState: CopyState;
  /** What a shared text includes: the tracking number, and the code only when chosen. */
  declare private _shareNumber: boolean;
  declare private _shareCode: boolean;
  /** Whether the text was shared or copied, in the share and "not received" views. */
  declare private _shareState: ShareState;
  declare private _dateForm: DateForm;
  /** The validation problem of the date form. */
  declare private _formError: FormProblem | null;
  /** The tracking number being typed, for a parcel the shop sent without one. */
  declare private _numberForm: string;
  /** Why the tracking number typed wasn't saved, or null. */
  declare private _numberError: string | null;
  declare private _mergeTarget: string;
  declare private _mergeQuery: string;
  /** Whether the merge picker shows archived and long-closed parcels. */
  declare private _mergeOlder: boolean;
  /** Merge was pressed before a parcel was chosen. */
  declare private _mergeHint: boolean;
  /** The chosen parcel looks like another package: Merge asks first (#45). */
  declare private _mergeAsk: boolean;
  /** When Merge asked, so a double press can't answer the question (#45). */
  private _mergeAskedAt = 0;
  declare private _splitSelection: readonly string[];
  /** The private value just chosen, until the next snapshot. */
  declare private _pendingPrivate: boolean | null;
  declare private _pendingReminder: boolean | null;
  /** "Check again" is running. */
  declare private _checking: boolean;
  /** What "Check again" did, until another parcel is shown. */
  declare private _checkStatus: string | null;
  /** The "E-mails" section is open. */
  declare private _originsOpen: boolean;
  /** The translated timeline rows shown in the tracker's own words, by key. */
  declare private _originals: ReadonlySet<string>;
  /** The folds of repeated e-mails that are open, by key. */
  declare private _openFolds: ReadonlySet<string>;
  /** What a row action did, until another parcel is shown. */
  declare private _originNotice: OriginNotice | null;
  /**
   * The automatic merge just undone or kept (see `mergeKey`): its notice's
   * buttons wait until the parcel shown no longer has it.
   */
  declare private _settledMerge: string | null;
  /** The origins that an Undo of one part took out, until the details show it (#51). */
  declare private _partsGone: ReadonlySet<string>;

  /** Counts loads, so that only the latest result is shown. */
  private _request = 0;
  /** Counts "Check again" runs, so that a late one doesn't end a newer one. */
  private _checkRun = 0;
  /** The snapshot parcel the details were loaded for. */
  private _loadedKey = "";
  /** The rows of the "E-mails" section, for the details and locale they were made from. */
  private _rowsCache: { details: ParcelDetails; locale: LocaleOptions; rows: OriginRow[] } | null = null;

  constructor() {
    super();
    this.snapshot = null;
    this.locale = localeOptions(undefined);
    this._parcelId = null;
    this._details = null;
    this._loading = false;
    this._loadError = null;
    this._loadPrivate = false;
    this._mode = "view";
    this._copyState = "idle";
    this._shareNumber = true;
    this._shareCode = false;
    this._shareState = "idle";
    this._dateForm = EMPTY_DATE_FORM;
    this._formError = null;
    this._numberForm = "";
    this._numberError = null;
    this._mergeTarget = "";
    this._mergeQuery = "";
    this._mergeOlder = false;
    this._mergeHint = false;
    this._mergeAsk = false;
    this._splitSelection = [];
    this._pendingPrivate = null;
    this._pendingReminder = null;
    this._checking = false;
    this._checkStatus = null;
    this._originsOpen = false;
    this._openFolds = new Set();
    this._originNotice = null;
    this._settledMerge = null;
    this._partsGone = new Set();
    this._originals = new Set();
  }

  /**
   * Opens the dialog for a parcel, on the form for its tracking number with
   * `mode: "number"` (not for someone else's private parcel); `returnFocus`
   * runs when it closes.
   */
  async open(
    parcelId: string,
    returnFocus: ReturnFocus | null = null,
    options: DetailsOpenOptions = {},
  ): Promise<void> {
    this._parcelId = parcelId;
    this._details = null;
    this._loadError = null;
    this._loadPrivate = false;
    this._mode = options.mode === "number" && this._parcel?.restricted !== true ? "number" : "view";
    this._copyState = "idle";
    this._formError = null;
    this._resetNumber();
    this._pendingPrivate = null;
    this._pendingReminder = null;
    this._checkRun += 1;
    this._checking = false;
    this._checkStatus = null;
    this._resetOrigins();
    void this._load();
    await this.showDialog(returnFocus);
    if (this.isOpen && this._mode === "number") {
      this.focusInDialog("[data-first]");
    }
  }

  /**
   * Shows another package of the same shipment in the open dialog, or the
   * order or package it rides along with (#46); focus goes to `focus`, else
   * to the dialog's close button.
   */
  private _switchTo(parcelId: string, focus = "[data-current-package]"): void {
    if (this._busy || parcelId === this._parcelId) {
      return;
    }
    this._show(parcelId);
    void this.focusAfterRender(focus, "[data-autofocus]");
  }

  /**
   * Follows the parcel shown when it joined another, as after a Merge (#54):
   * the one holding its e-mails shows, with its notice, in the view, and
   * focus that this loses goes to Status, never to ✕. A form's input was for
   * a parcel that's gone, so it goes with it.
   */
  private _follow(parcelId: string): void {
    this._show(parcelId);
    this.planFocus([`#${STATUS_HEADING}`]);
  }

  /** Shows another parcel in the open dialog, in the view. */
  private _show(parcelId: string): void {
    this._parcelId = parcelId;
    this._details = null;
    this._loadError = null;
    this._loadPrivate = false;
    this._error = null;
    this._mode = "view";
    this._copyState = "idle";
    this._formError = null;
    this._resetNumber();
    this._pendingPrivate = null;
    this._pendingReminder = null;
    this._checkStatus = null;
    this._resetOrigins();
    void this._load();
  }

  private _resetNumber(): void {
    this._numberForm = "";
    this._numberError = null;
  }

  /** Another parcel is shown: its "E-mails" section starts closed, without a notice. */
  private _resetOrigins(): void {
    this._originsOpen = false;
    this._openFolds = new Set();
    this._originNotice = null;
    this._settledMerge = null;
    this._partsGone = new Set();
    this._originals = new Set();
  }

  protected override dialogClosed(): void {
    this._request += 1;
    this._parcelId = null;
    this._details = null;
    this._loading = false;
    this._loadError = null;
    this._loadPrivate = false;
    this._mode = "view";
    this._resetNumber();
    this._pendingPrivate = null;
    this._pendingReminder = null;
    this._checkRun += 1;
    this._checking = false;
    this._checkStatus = null;
    this._resetOrigins();
  }

  protected override canLightDismiss(): boolean {
    return this._mode === "view" && !this._busy;
  }

  protected override willUpdate(changed: PropertyValues): void {
    super.willUpdate(changed);
    if (!changed.has("snapshot") || !this.isOpen || !this.snapshot) {
      return;
    }
    this._pendingPrivate = null;
    this._pendingReminder = null;
    const parcel = this.snapshot.parcels.find((item) => item.id === this._parcelId);
    if (!parcel && this._parcelId !== null) {
      // It joined another: follow it (#54). Else it's gone, and shows "not found".
      const before = (changed.get("snapshot") as Snapshot | null | undefined)?.parcels ?? [];
      const holder = holderOf(before, this.snapshot.parcels, this._parcelId);
      if (holder) {
        this._follow(holder.id);
      }
      return;
    }
    // Reload the timeline when the parcel changed.
    if (parcel && JSON.stringify(parcel) !== this._loadedKey) {
      void this._load();
    }
  }

  private get _parcel(): Parcel | null {
    const id = this._parcelId;
    if (id === null) {
      return null;
    }
    if (this.snapshot) {
      return this.snapshot.parcels.find((parcel) => parcel.id === id) ?? null;
    }
    return this._details?.parcel ?? null;
  }

  private async _load(): Promise<void> {
    const hass = this.hass;
    const parcelId = this._parcelId;
    if (!hass || parcelId === null) {
      return;
    }
    const request = ++this._request;
    const current = this.snapshot?.parcels.find((parcel) => parcel.id === parcelId);
    this._loadedKey = current ? JSON.stringify(current) : "";
    if (current?.restricted) {
      // Someone else's private parcel, as the week's "Private parcel" box:
      // its details aren't this user's to load, and there's nothing to retry.
      this._loading = false;
      this._loadError = null;
      this._loadPrivate = true;
      return;
    }
    this._loading = true;
    this._loadError = null;
    this._loadPrivate = false;
    try {
      const raw = await callParcelsCommand<unknown>(hass, "get", { parcel_id: parcelId });
      if (request !== this._request) {
        return;
      }
      const details = normalizeDetails(raw);
      if (!details) {
        throw new Error(STRINGS.unknownError);
      }
      this._details = details;
    } catch (error) {
      if (request === this._request) {
        this._loadError = errorMessage(error);
        this._loadPrivate = isPrivateError(error);
      }
    } finally {
      if (request === this._request) {
        this._loading = false;
      }
    }
  }

  protected override renderContent(): TemplateResult {
    const parcel = this._parcel;
    return html`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${parcel ? parcelTitle(parcel) : STRINGS.details}
          </h2>
          ${parcel ? this._renderBadges(parcel) : nothing}
        </div>
        <button
          type="button"
          class="icon-btn"
          data-autofocus
          aria-label=${STRINGS.close}
          title=${STRINGS.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">${this._renderBody(parcel)}</div>
      ${this._error
        ? html`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`
        : nothing}
      ${this._mode === "view" ? this._renderStatus() : nothing}
      ${parcel && !parcel.restricted ? this._renderActions(parcel) : nothing}
    `;
  }

  /**
   * Always there in the view, so that screen readers announce what "Check
   * again" or a row of the "E-mails" section did, even when the parcel went.
   */
  private _renderStatus(): TemplateResult {
    const notice = this._originNotice;
    const busy = this._busy ? "true" : "false";
    return html`<div class="dialog-status" role="status">
      ${notice
        ? html`<div class="alert" data-origin-notice tabindex="-1">
            <ha-icon icon="mdi:email-check-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${notice.text}</span>
            ${notice.show
              ? html`<button
                  type="button"
                  class="btn"
                  aria-label=${STRINGS.showOtherParcelLabel}
                  aria-disabled=${busy}
                  @click=${() => this._showParcel(notice.show)}
                >
                  ${STRINGS.showOtherParcel}
                </button>`
              : nothing}
            ${notice.undo
              ? html`<button type="button" class="btn" aria-disabled=${busy} @click=${notice.undo}>
                  ${STRINGS.undo}
                </button>`
              : nothing}
            <button
              type="button"
              class="icon-btn"
              aria-label=${STRINGS.dismissMessage}
              title=${STRINGS.dismissMessage}
              @click=${this._dismissOriginNotice}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`
        : nothing}
      ${this._checkStatus
        ? html`<div class="alert">
            <ha-icon icon="mdi:email-sync-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${this._checkStatus}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${STRINGS.dismissMessage}
              title=${STRINGS.dismissMessage}
              @click=${this._dismissCheckStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`
        : nothing}
    </div>`;
  }

  private _renderBadges(parcel: Parcel): TemplateResult {
    const aiLabel = parcel.ai ? STRINGS.aiBadgeLabel : STRINGS.aiFilledLabel;
    return html`<div class="dialog-badges">
      <span class="badge" style=${styleMap({ "--badge-color": statusColor(shownStatus(parcel)) })}>
        ${parcelStatusLabel(parcel)}
      </span>
      ${(parcel.ai || parcel.ai_filled) && !parcel.restricted
        ? html`<span class="badge ai" title=${aiLabel}>
            ${STRINGS.aiBadge}<span class="sr-only">, ${aiLabel}</span>
          </span>`
        : nothing}
      ${parcel.private || parcel.restricted
        ? html`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${STRINGS.private}
          </span>`
        : nothing}
      ${parcel.provisional ? html`<span class="badge info">${STRINGS.provisional}</span>` : nothing}
      ${this._returnsOf(parcel).length
        ? html`<span class="badge return">
            <ha-icon icon=${RETURN_ICON} aria-hidden="true"></ha-icon>${STRINGS.returnBadge}
          </span>`
        : nothing}
      ${parcel.archived ? html`<span class="badge">${STRINGS.archived}</span>` : nothing}
    </div>`;
  }

  /** The customer returns of this parcel's items; none for someone else's private parcel. */
  private _returnsOf(parcel: Parcel): CustomerReturn[] {
    return parcel.restricted ? [] : returnsOfParcel(this.snapshot?.returns ?? [], parcel.id);
  }

  private _renderBody(parcel: Parcel | null): TemplateResult {
    if (!parcel) {
      if (this._loadPrivate) {
        return html`<p class="empty" role="status">${STRINGS.parcelPrivate}</p>`;
      }
      if (this.snapshot || (!this._loading && !this._loadError)) {
        return html`<p class="empty">${STRINGS.notFound}</p>`;
      }
      return this._renderLoadState();
    }
    switch (this._mode) {
      case "date":
        return this._renderDateForm();
      case "number":
        return this._renderNumberForm();
      case "merge":
        return this._renderMerge(parcel);
      case "split":
        return this._renderSplit();
      case "archive":
        return html`<p>${STRINGS.archiveQuestion}</p>`;
      case "code":
        return this._renderCounter(parcel);
      case "share":
        return this._renderShare(parcel);
      case "help":
        return this._renderHelp(parcel);
      default:
        return this._renderView(parcel);
    }
  }

  private _renderLoadState(): TemplateResult {
    if (this._loadPrivate) {
      return html`<p class="empty" role="status">${STRINGS.parcelPrivate}</p>`;
    }
    if (this._loadError) {
      return html`<div class="alert error" role="alert">
        <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
        <span class="grow">${fmt(STRINGS.detailsError, { message: this._loadError })}</span>
        <button type="button" class="btn" @click=${this._load}>${STRINGS.retry}</button>
      </div>`;
    }
    return html`<p class="empty" role="status">${STRINGS.loadingDetails}</p>`;
  }

  private _renderView(parcel: Parcel): TemplateResult {
    const restricted = parcel.restricted;
    return html`
      ${!restricted && (parcel.ai || parcel.ai_filled)
        ? html`<div class="alert">
            <ha-icon icon="mdi:robot-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${parcel.ai ? STRINGS.aiNotice : STRINGS.aiFilledNotice}</span>
            <button
              type="button"
              class="btn"
              aria-label=${parcel.ai ? STRINGS.confirmLabel : STRINGS.confirmFilledLabel}
              aria-disabled=${this._busy ? "true" : "false"}
              @click=${this._confirm}
            >
              ${STRINGS.confirm}
            </button>
          </div>`
        : nothing}
      ${!restricted && parcel.auto_merged ? this._renderMergeNotice(parcel) : nothing}
      ${!restricted && parcel.auto_merged
        ? this._renderMergeParts(parcel, parcel.auto_merged.parts, false)
        : nothing}
      ${!restricted && parcel.hand_merged ? this._renderHandMergeNotice(parcel) : nothing}
      ${!restricted && parcel.hand_merged
        ? this._renderMergeParts(parcel, parcel.hand_merged.parts, true)
        : nothing}
      ${!restricted && parcel.inferred ? this._renderInferredNotice(parcel) : nothing}
      ${!restricted && parcel.delivered_by_hand ? this._renderHandNotice(parcel) : nothing}
      ${!restricted && parcel.delivered_by_shop
        ? this._renderShopNotice(parcel, parcel.delivered_by_shop)
        : nothing}
      ${!restricted && parcel.not_mine ? this._renderNotMineNotice(parcel) : nothing}
      ${!restricted && parcel.awaiting_number ? this._renderAwaitingNotice(parcel) : nothing}
      ${!restricted && parcel.attention.length ? this._renderAttentionNotice(parcel) : nothing}
      ${!restricted && parcel.provisional
        ? html`<p class="hint">${STRINGS.provisionalHint}</p>`
        : nothing}
      ${restricted ? nothing : this._renderPossible(parcel)}
      ${restricted ? nothing : this._renderRecipientQuestion(parcel)}
      ${this._renderFacts(parcel)}
      ${restricted
        ? nothing
        : html`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              .checked=${live(this._pendingPrivate ?? parcel.private)}
              aria-disabled=${this._busy ? "true" : "false"}
              @click=${this._onPrivateClick}
              @change=${this._togglePrivate}
            />
            <span>${STRINGS.fieldPrivate}</span>
          </label>`}
      ${!restricted && parcel.return_window
        ? html`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              data-return-reminder
              .checked=${live(this._pendingReminder ?? parcel.return_reminder)}
              aria-disabled=${this._busy ? "true" : "false"}
              @click=${this._onPrivateClick}
              @change=${this._toggleReminder}
            />
            <span
              >${parcel.return_window.report
                ? STRINGS.fieldReportReminder
                : STRINGS.fieldReturnReminder}</span
            >
          </label>`
        : nothing}
      ${restricted ? nothing : this._renderOrigins()}
      <h3 class="section-title">${STRINGS.timeline}</h3>
      ${this._details ? this._renderTimeline(this._details.timeline) : this._renderLoadState()}
    `;
  }

  /** The rows of the "E-mails" section; none until the details are loaded. */
  private get _rows(): OriginRow[] {
    const details = this._details;
    if (!details) {
      return [];
    }
    const cache = this._rowsCache;
    if (cache?.details === details && cache.locale === this.locale) {
      return cache.rows;
    }
    const rows = originRows(details.origins, this.locale);
    this._rowsCache = { details, locale: this.locale, rows };
    return rows;
  }

  /** The rows that can move to a new parcel: not the user's edits, which stay. */
  private get _splitRows(): OriginRow[] {
    return this._rows.filter((row) => !row.edits);
  }

  /** The chosen rows of a split that are still there. */
  private get _splitChosen(): string[] {
    const leads = new Set(this._splitRows.map((row) => row.lead));
    return this._splitSelection.filter((lead) => leads.has(lead));
  }

  /**
   * What each e-mail and source said and added, oldest first, closed until
   * opened. A row can move to a new parcel; an e-mail can leave Parcels
   * (administrators).
   */
  private _renderOrigins(): TemplateResult | typeof nothing {
    const rows = this._rows;
    if (!rows.length) {
      return nothing;
    }
    const movable = this._splitRows.length >= 2;
    return html`<details class="origins" .open=${this._originsOpen} @toggle=${this._onOriginsToggle}>
      <summary class="section-title" data-origins-summary>${originsTitle(rows)}</summary>
      <p class="hint">${STRINGS.originsHint}</p>
      <ol class="origin-list">
        ${originEntries(rows).map((entry) => this._renderOriginEntry(entry, movable))}
      </ol>
    </details>`;
  }

  private _renderOriginEntry(entry: OriginEntry, movable: boolean): TemplateResult {
    if (entry.type === "row") {
      return html`<li class="origin" data-origin=${entry.row.lead}>
        ${this._renderOriginBody(entry.row, false)}${this._renderRowActions(entry.row, movable)}
      </li>`;
    }
    const open = this._openFolds.has(entry.key);
    const latest = entry.latest.said;
    return html`<li class="origin fold">
      <span class="origin-line">
        <button
          type="button"
          class="link-btn fold-toggle"
          aria-expanded=${open ? "true" : "false"}
          @click=${() => this._toggleFold(entry.key)}
        >
          <ha-icon icon=${open ? "mdi:chevron-up" : "mdi:chevron-down"} aria-hidden="true"></ha-icon>
          ${fmt(STRINGS.originRepeats, { count: String(entry.rows.length), sender: entry.header })}
        </button>
        ${latest
          ? html`<span class="muted">· ${fmt(STRINGS.originRepeatsLatest, { said: latest })}</span>`
          : nothing}
      </span>
      ${open
        ? html`<ol class="origin-list">
            ${entry.rows.map(
              (row) => html`<li class="origin" data-origin=${row.lead}>
                ${this._renderOriginBody(row, false)}${this._renderRowActions(row, movable)}
              </li>`,
            )}
          </ol>`
        : nothing}
    </li>`;
  }

  /**
   * Who or what a row came from and when, what it said and what it added.
   * Inside a label (split) everything is a span.
   */
  private _renderOriginBody(row: OriginRow, inLabel: boolean): TemplateResult {
    let items: TemplateResult | typeof nothing = nothing;
    if (row.items.length && inLabel) {
      items = html`<span class="origin-line origin-items">
        ${row.items.map((item) => html`<span class="origin-item">${item}</span>`)}
      </span>`;
    } else if (row.items.length) {
      items = html`<ul class="origin-items" aria-label=${STRINGS.originItems}>
        ${row.items.map((item) => html`<li>${item}</li>`)}
      </ul>`;
    }
    const ai = row.ai === "all" ? STRINGS.originAiAll : STRINGS.originAiPart;
    const email = inLabel ? null : safeHttpsUrl(row.emailUrl);
    return html`<span class="origin-line">
        <strong>${row.header}</strong>${row.when
          ? html`<span class="muted"> · ${row.when}</span>`
          : nothing}${row.ai ? html`<span class="muted"> · ${ai}</span>` : nothing}
      </span>
      ${row.said ? html`<span class="origin-line">${row.said}</span>` : nothing}
      ${row.facts.length
        ? html`<span class="origin-line muted">${row.facts.join(" · ")}</span>`
        : nothing}
      ${items}${email
        ? html`<span class="origin-line"
            ><a
              class="link"
              href=${email}
              target="_blank"
              rel="noopener noreferrer"
              data-email-link
            >
              ${STRINGS.openEmail}<span class="sr-only"> ${STRINGS.opensInNewTab}</span>
              <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon></a
          ></span>`
        : nothing}`;
  }

  /**
   * Move to a new parcel (or why it can't); for an administrator, Test this
   * e-mail and Remove from Parcels.
   */
  private _renderRowActions(row: OriginRow, movable: boolean): TemplateResult | typeof nothing {
    const remove = row.email && this.snapshot?.settings.user_is_admin === true;
    if (row.edits || (!movable && !remove)) {
      return nothing;
    }
    const blocked = movable ? splitBlockedReason(row.splitBlocked) : null;
    const busy = this._busy ? "true" : "false";
    const name = row.when ? `${row.header} · ${row.when}` : row.header;
    let move: TemplateResult | typeof nothing = nothing;
    if (blocked) {
      move = html`<span class="hint">${blocked}</span>`;
    } else if (movable) {
      move = html`<button
        type="button"
        class="btn"
        data-move
        aria-label=${fmt(STRINGS.moveToNewParcelLabel, { row: name })}
        aria-disabled=${busy}
        @click=${() => this._moveRow(row)}
      >
        ${STRINGS.moveToNewParcel}
      </button>`;
    }
    return html`<span class="row-actions">
      ${move}
      ${remove
        ? html`<button
            type="button"
            class="btn"
            data-test-email
            aria-label=${fmt(STRINGS.testEmailLabel, { row: name })}
            aria-haspopup="dialog"
            @click=${(event: MouseEvent) => this._testRow(row, event)}
          >
            ${STRINGS.testEmail}
          </button>`
        : nothing}
      ${remove
        ? html`<button
            type="button"
            class="btn"
            data-remove
            aria-label=${fmt(STRINGS.removeFromParcelsLabel, { row: name })}
            aria-disabled=${busy}
            @click=${() => this._removeRow(row)}
          >
            ${STRINGS.removeFromParcels}
          </button>`
        : nothing}
    </span>`;
  }

  /**
   * The parcels a merge suggestion the user may decide says this one may be:
   * shown as uncertain, with Merge or "Not this one" for each.
   */
  private _renderPossible(parcel: Parcel): TemplateResult | typeof nothing {
    // The orders or packages it rides along with are asked about with them (#46).
    const riding = new Set(this._riding(parcel).map((item) => item.id));
    const matches = this._matches(parcel).filter((match) => !riding.has(match.parcel.id));
    if (!matches.length) {
      return nothing;
    }
    const locale = this.locale;
    const busy = this._busy ? "true" : "false";
    const title = parcelTitle(parcel);
    const groups = possibleGroups(matches);
    // Once one is answered, focus goes on down the list (#46 review 3).
    const after = (acted: PossibleMatch | null): (() => void) =>
      this._focusAfterAnswer(
        groups.flatMap((group) => group.matches.map((match) => match.parcel.id)),
        acted?.parcel.id ?? null,
        (id) => `[data-possible="${CSS.escape(id)}"] button`,
        `#${POSSIBLE_HEADING}`,
      );
    return html`<section class="possible" aria-labelledby=${POSSIBLE_HEADING}>
      <h3 class="section-title" id=${POSSIBLE_HEADING} tabindex="-1">${STRINGS.possibleMatches}</h3>
      ${repeat(groups, (group) => group.key, (group, index) => {
        // The hint names its list, and says why to each of its buttons when tabbed to.
        const hintId = `possible-hint-${index}`;
        return html`<p class="hint" id=${hintId}>${group.hint}</p>
          <ul class="possible-list" aria-labelledby=${hintId}>
            ${repeat(group.matches, matchKey, (match) => {
              const candidate = candidateLabel(match.parcel, locale);
              // A package that goes by its shop's name, as its orders do, by
              // its carrier and number instead (#54).
              const named = namesPackage(match.reason) ? orderAndPackage(parcel, match.parcel) : null;
              return html`<li class="possible-item" data-possible=${match.parcel.id}>
                ${this._renderCandidateLines(match.parcel, parcel.id)}
                ${makesPrivate(parcel, match.parcel)
                  ? html`<p class="hint" data-makes-private>${STRINGS.mergeMakesPrivate}</p>`
                  : nothing}
                <span class="possible-actions">
                  <button
                    type="button"
                    class="btn"
                    data-accept
                    aria-label=${named
                      ? fmt(STRINGS.mergeIntoBoxLabel, named)
                      : fmt(STRINGS.mergeSuggestedLabel, { candidate, title })}
                    aria-describedby=${hintId}
                    aria-disabled=${busy}
                    @click=${() => this._acceptPossible(match, after(match))}
                  >
                    ${STRINGS.mergeSuggested}
                  </button>
                  <button
                    type="button"
                    class="btn"
                    data-dismiss
                    aria-label=${named
                      ? fmt(STRINGS.notInBoxLabel, named)
                      : fmt(STRINGS.notThisOneLabel, { candidate, title })}
                    aria-describedby=${hintId}
                    aria-disabled=${busy}
                    @click=${() => this._dismissPossible(match, after(match))}
                  >
                    ${STRINGS.notThisOne}
                  </button>
                </span>
              </li>`;
            })}
          </ul>
          ${boxDone(group.matches)
            ? html`<div class="row-actions">
                <button
                  type="button"
                  class="btn"
                  data-box-done
                  aria-label=${fmt(STRINGS.boxDoneLabel, { title: packageName(parcel) })}
                  aria-disabled=${busy}
                  @click=${() => this._boxDone(group.matches[0]?.suggestionId, after(null))}
                >
                  ${STRINGS.done}
                </button>
              </div>`
            : nothing}`;
      })}
    </section>`;
  }

  /** Done with a box's question: no other order came in it, so they're kept apart (#45). */
  private _boxDone(suggestionId: string | undefined, focus: () => void): void {
    const hass = this.hass;
    if (!hass || suggestionId === undefined) {
      return;
    }
    void this.runAction(
      () => callParcelsCommand(hass, "suggestion/dismiss", { suggestion_id: suggestionId }),
      focus,
    );
  }

  /**
   * Where focus goes once a question is answered, run when the answer is in:
   * the first button of the line after the one answered (`acted`, of `lines`
   * by parcel ID, as shown when asked) that's still shown, else of one before
   * it, else the section's heading, else the Status line; never back up to ✕
   * (#46 review 3). After Done, `acted` is null and the question goes: the
   * Undo of a merge still shown, else the Status line (#49 review 5).
   */
  private _focusAfterAnswer(
    lines: readonly string[],
    acted: string | null,
    line: (id: string) => string,
    heading: string,
  ): () => void {
    if (acted === null) {
      return () => this._focusAfterUndo([AUTO_UNDO, HAND_UNDO], false);
    }
    const at = lines.indexOf(acted);
    const near = at < 0 ? [] : [...lines.slice(at + 1), ...lines.slice(0, at).reverse()];
    const selectors = [
      ...near.filter((id) => id !== acted).map(line),
      heading,
      `#${STATUS_HEADING}`,
    ];
    return () => void this.focusFirstAfterRender(selectors);
  }

  private _renderMergeNotice(parcel: Parcel): TemplateResult {
    const reason = mergeReasonLabel(parcel.auto_merged?.reason);
    const busy = this._mergeWaits(parcel) ? "true" : "false";
    // Named by its number: a day may bring several of one shop's boxes.
    const box = packageName(parcel);
    const all = this._shownParts(parcel, parcel.auto_merged?.parts ?? []).length > 0;
    const differ = this._details?.parcel.id === parcel.id && this._details.merged_items_differ;
    const notice = reason
      ? fmt(differ ? STRINGS.mergedNoticeItems : STRINGS.mergedNotice, { reason })
      : differ
        ? STRINGS.mergedNoticeNoReasonItems
        : STRINGS.mergedNoticeNoReason;
    return html`<div class="alert warning">
      <ha-icon icon="mdi:call-merge" aria-hidden="true"></ha-icon>
      <span class="grow">${notice}</span>
      <button
        type="button"
        class="btn"
        data-undo-merge
        aria-label=${all
          ? fmt(STRINGS.undoAllMergeLabel, { box })
          : fmt(STRINGS.undoMergeLabel, { title: box })}
        aria-disabled=${busy}
        @click=${this._undoMerge}
      >
        ${all ? STRINGS.undoAll : STRINGS.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${fmt(STRINGS.keepMergeLabel, { title: box })}
        aria-disabled=${busy}
        @click=${this._keepMerge}
      >
        ${STRINGS.keep}
      </button>
    </div>`;
  }

  /**
   * The parts of a merge that leave one by one, once the details are loaded:
   * none when they all leave together, or with fewer than two left.
   */
  private _shownParts(parcel: Parcel, parts: readonly string[][]): string[][] {
    const left = this._partsLeft(parcel, parts);
    return left.length > 1 ? left : [];
  }

  /** The parts of a merge still in the parcel, once the details are loaded. */
  private _partsLeft(parcel: Parcel, parts: readonly string[][]): string[][] {
    if (this._details?.parcel.id !== parcel.id) {
      return [];
    }
    const gone = this._partsGone;
    return parts.filter((part) => !part.some((origin) => gone.has(origin)));
  }

  /** An Undo for each order or parcel a merge put in, next to Undo for all (#51). */
  private _renderMergeParts(
    parcel: Parcel,
    parts: readonly string[][],
    byHand: boolean,
  ): TemplateResult | typeof nothing {
    const shown = this._shownParts(parcel, parts);
    if (!shown.length) {
      return nothing;
    }
    const origins = this._details?.origins ?? [];
    const box = packageName(parcel);
    const busy = this._busy ? "true" : "false";
    return html`<ul
      class="possible-list"
      data-merge-parts=${byHand ? "hand" : "auto"}
      aria-label=${STRINGS.mergePartsLabel}
    >
      ${shown.map((part, index) => {
        const label = partLabel(origins, part);
        return html`<li class="possible-item">
          <span class="grow">${label}</span>
          <button
            type="button"
            class="btn"
            data-undo-part=${String(index)}
            aria-label=${fmt(STRINGS.undoPartLabel, { part: label, box })}
            aria-disabled=${busy}
            @click=${() => this._undoPart(part, byHand, label, index)}
          >
            ${STRINGS.undo}
          </button>
        </li>`;
      })}
    </ul>`;
  }

  /** What the user merged in by hand: Undo takes it apart (#49). */
  private _renderHandMergeNotice(parcel: Parcel): TemplateResult {
    const count = parcel.hand_merged?.parcels ?? 0;
    const busy = this._mergeWaits(parcel, handMergeKey) ? "true" : "false";
    const box = packageName(parcel);
    const left = this._partsLeft(parcel, parcel.hand_merged?.parts ?? []);
    const parts = left.length > 1 ? left.length : 0;
    const [only] = left;
    let label = fmt(STRINGS.undoHandMergeLabel, { box });
    if (parts) {
      label = fmt(STRINGS.undoAllHandMergeLabel, { count: parts, box });
    } else if (only !== undefined && left.length === 1) {
      // The last one is named, as each is in the list of two or more.
      const part = partLabel(this._details?.origins ?? [], only);
      label = fmt(STRINGS.undoPartLabel, { part, box });
    } else if (count > 1) {
      label = fmt(STRINGS.undoHandMergeManyLabel, { count, box });
    }
    return html`<div class="alert" data-hand-merged>
      <ha-icon icon="mdi:call-merge" aria-hidden="true"></ha-icon>
      <span class="grow"
        >${count > 1 ? fmt(STRINGS.handMergedMany, { count }) : STRINGS.handMergedOne}</span
      >
      <button
        type="button"
        class="btn"
        data-undo-hand-merge
        aria-label=${label}
        aria-disabled=${busy}
        @click=${this._undoHandMerge}
      >
        ${parts ? STRINGS.undoAll : STRINGS.undo}
      </button>
    </div>`;
  }

  private _renderInferredNotice(parcel: Parcel): TemplateResult {
    const busy = this._busy ? "true" : "false";
    const title = parcelTitle(parcel);
    return html`<div class="alert warning">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${inferredNotice(parcel)}</span>
      <button
        type="button"
        class="btn"
        aria-label=${fmt(STRINGS.undoInferredLabel, { title })}
        aria-disabled=${busy}
        @click=${this._undoDelivery}
      >
        ${STRINGS.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${fmt(STRINGS.keepInferredLabel, { title })}
        aria-disabled=${busy}
        @click=${this._keepInferred}
      >
        ${STRINGS.keep}
      </button>
    </div>`;
  }

  private _renderHandNotice(parcel: Parcel): TemplateResult {
    return html`<div class="alert">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${STRINGS.handDeliveredNotice}</span>
      <button
        type="button"
        class="btn"
        data-undo-delivered
        aria-label=${fmt(STRINGS.undoHandDeliveredLabel, { title: parcelTitle(parcel) })}
        aria-disabled=${this._busy ? "true" : "false"}
        @click=${this._undoDelivery}
      >
        ${STRINGS.undo}
      </button>
    </div>`;
  }

  /** Only the shop's news of its order says it came: Undo says it hasn't. */
  private _renderShopNotice(parcel: Parcel, shop: string): TemplateResult {
    const title = parcelTitle(parcel);
    return html`<div class="alert" data-shop-delivered>
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${fmt(STRINGS.shopDeliveredNotice, { shop })}</span>
      <button
        type="button"
        class="btn"
        data-undo-shop-delivered
        aria-label=${fmt(STRINGS.undoShopDeliveredLabel, { shop, title })}
        aria-disabled=${this._busy ? "true" : "false"}
        @click=${this._undoDelivery}
      >
        ${STRINGS.undo}
      </button>
    </div>`;
  }

  /** Archived with a notification's Not mine button: Undo brings it back. */
  private _renderNotMineNotice(parcel: Parcel): TemplateResult {
    return html`<div class="alert" data-not-mine>
      <ha-icon icon="mdi:package-variant-remove" aria-hidden="true"></ha-icon>
      <span class="grow">${STRINGS.notMineNotice}</span>
      <button
        type="button"
        class="btn"
        data-unarchive
        aria-label=${fmt(STRINGS.undoNotMineLabel, { title: parcelTitle(parcel) })}
        aria-disabled=${this._busy ? "true" : "false"}
        @click=${this._unarchive}
      >
        ${STRINGS.undo}
      </button>
    </div>`;
  }

  /**
   * A shop's shipped e-mail came without a tracking number: the shop's order
   * page (only its owners get the link), and the form to add the number.
   */
  private _renderAwaitingNotice(parcel: Parcel): TemplateResult {
    const title = parcelTitle(parcel);
    const link = safeHttpsUrl(parcel.order_link);
    return html`<div class="alert" data-awaiting-number>
      <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
      <div class="grow">
        <span>${link ? STRINGS.awaitingNumberNotice : STRINGS.awaitingNumberNoLinkNotice}</span>
        <div class="alert-buttons">
          ${link
            ? html`<a
                class="btn"
                href=${link}
                target="_blank"
                rel="noopener noreferrer"
                aria-label=${`${fmt(STRINGS.openOrderPageLabel, { title })} ${STRINGS.opensInNewTab}`}
              >
                ${STRINGS.openOrderPage}<ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
              </a>`
            : nothing}
          <button
            type="button"
            class="btn"
            data-mode="number"
            aria-label=${fmt(STRINGS.addTrackingNumberLabel, { title })}
            @click=${this._addNumber}
          >
            ${STRINGS.addTrackingNumber}
          </button>
        </div>
      </div>
    </div>`;
  }

  /**
   * Why it needs attention, the first reason first: "It was expected Tue 14
   * Jul and isn't delivered yet."
   */
  private _renderAttentionNotice(parcel: Parcel): TemplateResult {
    const locale = this.locale;
    return html`<div class="alert warning" data-attention>
      <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
      <span class="grow">${parcel.attention.map((concern) => concernNotice(concern, locale)).join(" ")}</span>
    </div>`;
  }

  private _renderFacts(parcel: Parcel): TemplateResult {
    const locale = this.locale;
    const eta = etaRange(parcel);
    const estimate = eta || parcel.restricted ? null : parcel.estimate;
    const window = formatWindow(parcel.window_start, parcel.window_end, locale);
    const carrier = carrierLabel(parcel);
    const url = parcel.restricted ? null : safeHttpsUrl(parcel.tracking_url);
    // The carrier's other pages, when they aren't its tracking page.
    const manage = parcel.restricted ? null : safeHttpsUrl(parcel.manage_url);
    const live = parcel.restricted ? null : safeHttpsUrl(parcel.live_url);
    const number = parcel.tracking_number?.trim() ?? "";
    const orders = this._details?.orders ?? [];
    const packages = shipmentPackages(this.snapshot?.parcels ?? [], parcel);
    // The snapshot never holds the PIN; only the details of this parcel do.
    const loaded = this._details?.parcel.id === parcel.id ? this._details.parcel : null;
    const code = parcel.has_code ? (loaded?.pickup_code ?? null) : null;
    const returns = this._returnsOf(parcel);
    const row = (label: string, value: unknown, heading?: string): TemplateResult =>
      heading
        ? html`<div><dt id=${heading} tabindex="-1">${label}</dt><dd>${value}</dd></div>`
        : html`<div><dt>${label}</dt><dd>${value}</dd></div>`;
    const delivered = deliveredFact(parcel, locale);
    const returnWindow = parcel.restricted ? null : parcel.return_window;
    const today = this.snapshot?.settings.today ?? "";
    const nextAttempt = nextAttemptFact(parcel, today, locale);
    const collectBy = collectByFact(parcel, locale);
    const etaSource = etaSourceLabel(parcel);
    const name = parcelAppName(parcel);
    const map = parcel.restricted ? null : safeHttpsUrl(parcel.pickup_map_url);
    const pay = parcel.restricted ? null : safeHttpsUrl(parcel.pay_url);
    const idHint = parcel.bring_id
      ? html`<p class="hint" data-bring-id>${STRINGS.bringId}</p>`
      : nothing;
    const recipient = this._recipientFact(parcel);
    return html`<dl class="facts">
      ${row(STRINGS.status, statusFact(parcel, locale, today), STATUS_HEADING)}
      ${this._renderRiding(parcel, row)}
      ${recipient ? row(STRINGS.recipientLabel, recipient) : nothing}
      ${parcel.customs
        ? row(
            STRINGS.customs,
            html`<span data-customs>${customsText(parcel.customs, locale)}</span>${pay
              ? html`<a class="link" href=${pay} target="_blank" rel="noopener noreferrer" data-pay>
                  ${STRINGS.payCustoms}<span class="sr-only"> ${STRINGS.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`
              : parcel.customs.payment
                ? html`<p class="hint" data-pay-through>${payThroughText(parcel)}</p>`
                : nothing}`,
          )
        : nothing}
      ${delivered ? row(STRINGS.delivered, delivered) : nothing}
      ${returnWindow
        ? row(
            returnWindow.report ? STRINGS.reportBy : STRINGS.returnBy,
            this._returnWindowFact(returnWindow),
          )
        : nothing}
      ${nextAttempt ? row(STRINGS.nextAttempt, nextAttempt) : nothing}
      ${eta
        ? row(
            STRINGS.expected,
            `${formatDateRange(eta.start, eta.end, locale, EXPECTED_FORMAT)}${etaSource ? ` · ${etaSource}` : ""}`,
          )
        : estimate
          ? row(
              STRINGS.expected,
              html`${estimateText(estimate, locale, EXPECTED_FORMAT)}
                <p class="hint" data-estimate-reason>${estimateReason(estimate, parcel)}</p>`,
            )
          : nothing}
      ${window ? row(STRINGS.timeWindow, window) : nothing}
      ${returns.length
        ? row(
            STRINGS.returnBadge,
            html`<ul>
              ${returns.map((ret) => this._renderReturnLink(ret))}
            </ul>`,
          )
        : nothing}
      ${carrier || url || !parcel.restricted
        ? row(
            STRINGS.carrier,
            html`${carrier ?? (parcel.restricted ? "" : STRINGS.notKnownYet)}${url
              ? html`<a class="link" href=${url} target="_blank" rel="noopener noreferrer">
                  ${STRINGS.trackOnline}<span class="sr-only"> ${STRINGS.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`
              : nothing}${manage && manage !== url
              ? html`<a
                  class="link"
                  href=${manage}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-manage
                >
                  ${STRINGS.manageDelivery}<span class="sr-only"> ${STRINGS.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`
              : nothing}${live && live !== url && live !== manage
              ? html`<a
                  class="link"
                  href=${live}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-live
                >
                  ${STRINGS.trackLive}<span class="sr-only"> ${STRINGS.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`
              : nothing}`,
          )
        : nothing}
      ${number
        ? html`<div>
            <dt><label for="tracking-number">${STRINGS.trackingNumber}</label></dt>
            <dd class="copy-row">
              <input id="tracking-number" readonly .value=${number} spellcheck="false" />
              <button
                type="button"
                class="btn"
                aria-label=${STRINGS.copyTrackingNumber}
                @click=${this._copy}
              >
                <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${STRINGS.copy}
              </button>
              <span class="copy-status hint" role="status">
                ${this._copyState === "copied"
                  ? STRINGS.copied
                  : this._copyState === "failed"
                    ? STRINGS.copyFailed
                    : ""}
              </span>
            </dd>
          </div>`
        : nothing}
      ${packages.length
        ? row(
            STRINGS.packagesInShipment,
            html`<ul class="packages">
              ${packages.map((item) => this._renderPackage(item, parcel.id))}
            </ul>`,
          )
        : nothing}

      ${parcel.merchant ? row(STRINGS.merchant, parcel.merchant) : nothing}
      ${parcel.seller ? row(STRINGS.seller, parcel.seller) : nothing}
      ${name ? row(STRINGS.parcelAppName, name) : nothing}
      ${this._renderOrders(parcel, orders, row)}
      ${parcel.references.length ? row(STRINGS.references, parcel.references.join(", ")) : nothing}
      ${parcel.items.length
        ? row(
            STRINGS.items,
            html`<ul>
              ${parcel.items.map((item) => html`<li>${item}</li>`)}
            </ul>`,
          )
        : nothing}
      ${parcel.pickup_point
        ? row(
            STRINGS.pickupPoint,
            html`${parcel.pickup_point}${map
              ? html`<a class="link" href=${map} target="_blank" rel="noopener noreferrer" data-map>
                  ${STRINGS.pickupMap}<span class="sr-only"> ${STRINGS.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`
              : nothing}${idHint}`,
          )
        : nothing}
      ${collectBy
        ? row(
            STRINGS.collectBy,
            parcel.collect_by_typical
              ? html`${collectBy} · ${STRINGS.typical}
                  <p class="hint" data-typical>${STRINGS.collectTypicalHint}</p>
                  ${parcel.pickup_point ? nothing : idHint}`
              : html`${collectBy}${parcel.pickup_point ? nothing : idHint}`,
          )
        : parcel.collect_soon
          ? row(
              STRINGS.collectBy,
              html`<span data-collect-soon>${STRINGS.collectSoon}</span>${parcel.pickup_point
                ? nothing
                : idHint}`,
            )
          : nothing}
      ${code
        ? row(
            STRINGS.pickupCode,
            html`${code}<button
                type="button"
                class="link-btn"
                data-show-code
                data-mode="code"
                @click=${this._showCode}
              >
                ${STRINGS.showCode}
              </button>`,
          )
        : nothing}
      ${parcel.restricted ? nothing : row(STRINGS.parcelId, parcel.id)}
    </dl>`;
  }

  /** The PIN or pickup code of this parcel, from its details; null before they load. */
  private _code(parcel: Parcel): string | null {
    const loaded = this._details?.parcel.id === parcel.id ? this._details.parcel : null;
    return parcel.has_code ? (loaded?.pickup_code ?? null) : null;
  }

  /** The counter view: the code large, to show at the counter or type at the locker. */
  private _renderCounter(parcel: Parcel): TemplateResult {
    const code = this._code(parcel);
    const place = parcel.pickup_point?.split(",")[0]?.trim() || null;
    const collectBy = collectByFact(parcel, this.locale);
    return html`<div class="counter">
      <p class="hint">${STRINGS.pickupCode}</p>
      <p class="counter-code" data-counter-code>
        <span aria-hidden="true">${code ?? ""}</span><span class="sr-only">${spelledOut(code ?? "")}</span>
      </p>
      ${place ? html`<p>${place}</p>` : nothing}
      ${collectBy
        ? html`<p class="hint" data-counter-collect>
            ${STRINGS.collectBy}
            ${collectBy}${parcel.collect_by_typical ? ` (${STRINGS.typical})` : ""}
          </p>`
        : nothing}
      <p class="hint">${STRINGS.counterHint}${parcel.bring_id ? ` ${STRINGS.bringId}` : ""}</p>
    </div>`;
  }

  /** What the share and "not received" views say of their text. */
  private _shareStatus(): string {
    switch (this._shareState) {
      case "shared":
        return STRINGS.shared;
      case "copied":
        return STRINGS.copied;
      case "failed":
        return STRINGS.shareFailed;
      default:
        return "";
    }
  }

  /** The text to share, with the tracking number and the code only when chosen. */
  private _renderShare(parcel: Parcel): TemplateResult {
    const code = this._code(parcel);
    const number = parcel.tracking_number?.trim();
    const text = shareText(
      parcel,
      { number: this._shareNumber, code: this._shareCode ? code : null },
      this.locale,
      this.snapshot?.settings.today ?? "",
    );
    return html`<h3 class="section-title">${STRINGS.shareTitle}</h3>
      ${number
        ? html`<label class="check-row">
            <input
              type="checkbox"
              data-share-number
              .checked=${live(this._shareNumber)}
              @change=${(event: Event) => {
                this._shareNumber = (event.target as HTMLInputElement).checked;
                this._shareState = "idle";
              }}
            />
            <span>${STRINGS.shareNumber}</span>
          </label>`
        : nothing}
      ${code
        ? html`<label class="check-row">
            <input
              type="checkbox"
              data-share-code
              .checked=${live(this._shareCode)}
              @change=${(event: Event) => {
                this._shareCode = (event.target as HTMLInputElement).checked;
                this._shareState = "idle";
              }}
            />
            <span>${STRINGS.shareCode}</span>
          </label>`
        : nothing}
      <textarea
        id="share-text"
        class="share-text"
        readonly
        rows="6"
        aria-label=${STRINGS.shareTitle}
        .value=${text}
      ></textarea>
      <p class="hint">${STRINGS.shareHint}</p>
      <p class="copy-status hint" role="status">${this._shareStatus()}</p>`;
  }

  /** A message for the shop or the carrier about a parcel shown delivered, to copy. */
  private _renderHelp(parcel: Parcel): TemplateResult {
    const orders = parcel.order_links.filter((link) => link.order !== null);
    return html`<h3 class="section-title">${STRINGS.notReceivedTitle}</h3>
      <textarea
        id="help-text"
        class="share-text"
        readonly
        rows="9"
        aria-label=${STRINGS.notReceivedTitle}
        .value=${notReceivedText(parcel, this.locale)}
      ></textarea>
      <p class="hint">${STRINGS.notReceivedHint}</p>
      ${orders.length
        ? html`<p>${orders.map((link) => this._renderOrderLink(link, STRINGS.openOrder))}</p>`
        : nothing}
      <p class="copy-status hint" role="status">${this._shareStatus()}</p>`;
  }

  private _showCode(): void {
    this._setMode("code");
  }

  private _startShare(): void {
    this._shareNumber = true;
    this._shareCode = false;
    this._shareState = "idle";
    this._setMode("share");
  }

  private _startHelp(): void {
    this._shareState = "idle";
    this._setMode("help");
  }

  /** Shares the text through the device's share sheet, else copies it. */
  private async _shareNow(): Promise<void> {
    const field = this.renderRoot.querySelector<HTMLTextAreaElement>("#share-text");
    const text = field?.value ?? "";
    this._shareState = "idle";
    if (typeof navigator.share === "function") {
      try {
        await navigator.share({ text });
        this._shareState = "shared";
        return;
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
      }
    }
    this._shareState = (await copyText(text, field)) ? "copied" : "failed";
  }

  private async _copyHelp(): Promise<void> {
    const field = this.renderRoot.querySelector<HTMLTextAreaElement>("#help-text");
    this._shareState = (await copyText(field?.value ?? "", field)) ? "copied" : "failed";
  }

  /**
   * The parcel's orders, each with its shop's page when it has one; a shop
   * whose page isn't per order, as Leroy Merlin's, links its orders page.
   */
  private _renderOrders(
    parcel: Parcel,
    orders: OrderInfo[],
    row: (label: string, value: unknown) => TemplateResult,
  ): TemplateResult | typeof nothing {
    const locale = this.locale;
    const links = parcel.restricted ? [] : parcel.order_links;
    if (!orders.length && !links.length) {
      return parcel.order_numbers.length
        ? row(STRINGS.orders, parcel.order_numbers.join(", "))
        : nothing;
    }
    const shown = orders.length
      ? orders.map((order) => ({ number: order.number, placed: order.placed_at }))
      : parcel.order_numbers.map((number) => ({ number, placed: null }));
    const pages = links.filter((link) => link.order === null);
    return row(
      STRINGS.orders,
      html`<ul>
        ${shown.map((order) => {
          const page = links.find((link) => link.order === order.number);
          return html`<li>
            ${order.number}${order.placed ? ` · ${formatDateTime(order.placed, locale)}` : ""}
            ${page ? this._renderOrderLink(page, STRINGS.openOrder) : nothing}
          </li>`;
        })}
        ${pages.map((page) => html`<li>${this._renderOrderLink(page, STRINGS.openOrders)}</li>`)}
      </ul>`,
    );
  }

  /** A shop's page of an order, in a new tab. */
  private _renderOrderLink(page: OrderLink, label: string): TemplateResult | typeof nothing {
    const link = safeHttpsUrl(page.url);
    return link
      ? html`<a class="link" href=${link} target="_blank" rel="noopener noreferrer" data-order-link>
          ${label}<span class="sr-only">${page.order ? ` ${page.order}` : ""} ${STRINGS.opensInNewTab}</span>
          <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
        </a>`
      : nothing;
  }

  /** A return of this parcel's items: how far it is and its day; a tap shows the return. */
  private _renderReturnLink(ret: CustomerReturn): TemplateResult {
    const today = this.snapshot?.settings.today ?? "";
    const text = `${returnState(ret, today)} · ${formatDate(ret.day, this.locale)}`;
    if (ret.restricted) {
      return html`<li>${text}</li>`;
    }
    return html`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-disabled=${this._busy ? "true" : "false"}
        @click=${() => this._openReturn(ret.id)}
      >
        ${text}
      </button>
    </li>`;
  }

  /** Closes this dialog, then asks the card to show the return. */
  private _openReturn(returnId: string): void {
    if (this._busy) {
      return;
    }
    this.closeDialog();
    this.dispatchEvent(new CustomEvent<string>(OPEN_RETURN_EVENT, { detail: returnId }));
  }

  /** A package's status and its date, "Delivered · 17 Nov, 12:10", as its row in a list says. */
  private _statusText(item: Parcel): string {
    const locale = this.locale;
    const eta = etaRange(item);
    const when = item.delivered_undated
      ? (item.delivered_timeless && formatDayWithoutTime(item.delivered_at, locale, MEDIUM_DATE)) ||
        STRINGS.dateNotKnownInline
      : item.delivered_at
        ? formatDateTime(item.delivered_at, locale)
        : eta
        ? formatDateRange(eta.start, eta.end, locale)
        : "";
    return [parcelStatusLabel(item), when].filter(Boolean).join(" · ");
  }

  /** The parcel's possible matches, from the merge questions, likeliest first. */
  private _matches(parcel: Parcel): PossibleMatch[] {
    return rankPossible(
      parcel,
      possibleMatches(this.snapshot?.merge_suggestions, parcel.id),
      this._dayContext(),
    );
  }

  /** The orders riding along with a package, or the packages an order rides along with. */
  private _riding(parcel: Parcel): Parcel[] {
    const parcels = this.snapshot?.parcels ?? [];
    const riders = ridersOf(parcels, parcel);
    return riders.length ? riders : holdersOf(parcels, parcel);
  }

  /**
   * Right after the status, so it's near by keyboard: what a package may
   * hold, each order with its own status, or the packages an order may be
   * in (#46). Each opens the other, with focus on the way back, and has
   * Merge and Not this one where a question asks about it; those aren't
   * asked again under "Possibly the same package as".
   */
  private _renderRiding(
    parcel: Parcel,
    row: (label: string, value: unknown, heading?: string) => TemplateResult,
  ): TemplateResult | typeof nothing {
    const riding = this._riding(parcel);
    if (!riding.length) {
      return nothing;
    }
    const matches = new Map(this._matches(parcel).map((match) => [match.parcel.id, match]));
    const asked = riding.flatMap((item) => matches.get(item.id) ?? []);
    const others = [...matches.values()].filter((match) => !asked.includes(match));
    // The box's question moves here when all it still asks about is here.
    const done = boxDone(asked) && !others.some((match) => match.reason === "box_more");
    const holds = ridersOf(this.snapshot?.parcels ?? [], parcel).length > 0;
    // Once one is answered, focus goes on down the list (#46 review 3).
    const after = (acted: string | null): (() => void) =>
      this._focusAfterAnswer(
        riding.map((item) => item.id),
        acted,
        (id) => `[${holds ? "data-may-hold" : "data-may-be-in"}] [data-parcel="${CSS.escape(id)}"]`,
        `#${RIDING_HEADING}`,
      );
    const list = html`<ul class="packages" data-may-hold=${holds ? "" : nothing}
      data-may-be-in=${holds ? nothing : ""}
      aria-describedby=${holds ? "may-hold-hint" : nothing}
    >
      ${repeat(
        riding,
        (item) => item.id,
        (item) =>
          this._renderRidingItem(parcel, item, holds, matches.get(item.id), () => after(item.id)),
      )}
    </ul>`;
    if (!holds) {
      return row(
        riding.length === 1 ? STRINGS.mayBeInPackage : STRINGS.mayBeInPackages,
        list,
        RIDING_HEADING,
      );
    }
    return row(
      parcel.status === "delivered" ? STRINGS.mayHaveHeld : STRINGS.mayHold,
      html`<p class="hint" id="may-hold-hint" data-may-hold-hint>${STRINGS.mayHoldHint}</p>
        ${list}
        ${done
          ? html`<div class="row-actions">
              <button
                type="button"
                class="btn"
                data-box-done
                aria-label=${fmt(STRINGS.boxDoneLabel, { title: packageName(parcel) })}
                aria-disabled=${this._busy ? "true" : "false"}
                @click=${() => this._boxDone(asked[0]?.suggestionId, after(null))}
              >
                ${STRINGS.done}
              </button>
            </div>`
          : nothing}`,
      RIDING_HEADING,
    );
  }

  /**
   * An order riding along with this package, by its name, with its own
   * status and date; or a package this order may be in, "Correos Express
   * …0011", with its status. Merge and Not this one where a question asks.
   */
  private _renderRidingItem(
    parcel: Parcel,
    item: Parcel,
    holds: boolean,
    match: PossibleMatch | undefined,
    focus: () => () => void,
  ): TemplateResult {
    const name = holds ? (orderLabel(item) ?? parcelTitle(item)) : packageName(item);
    // The buttons' names start with what they say, the order and the package
    // as the line names them (#46 review 3).
    const order = holds ? name : (orderLabel(parcel) ?? parcelTitle(parcel));
    const box = holds ? packageName(parcel) : name;
    const text = this._statusText(item);
    // Focus lands on the way back: this parcel in the other's list.
    const back = (): string =>
      `[${holds ? "data-may-be-in" : "data-may-hold"}] [data-parcel="${CSS.escape(parcel.id)}"]`;
    const busy = this._busy ? "true" : "false";
    return html`<li>
      <button
        type="button"
        class="link-btn"
        data-parcel=${item.id}
        aria-label=${fmt(holds ? STRINGS.showOrder : STRINGS.showPackage, { name })}
        aria-disabled=${busy}
        @click=${() => this._switchTo(item.id, back())}
      >
        ${name}</button
      >${text ? ` · ${text}` : ""}
      ${match
        ? html`${makesPrivate(parcel, match.parcel)
              ? html`<p class="hint" data-makes-private>${STRINGS.mergeMakesPrivate}</p>`
              : nothing}<span class="possible-actions">
              <button
                type="button"
                class="btn"
                data-accept
                aria-label=${fmt(STRINGS.mergeIntoBoxLabel, { order, box })}
                aria-disabled=${busy}
                @click=${() => this._acceptPossible(match, focus())}
              >
                ${STRINGS.mergeSuggested}
              </button>
              <button
                type="button"
                class="btn"
                data-dismiss
                aria-label=${fmt(STRINGS.notInBoxLabel, { order, box })}
                aria-disabled=${busy}
                @click=${() => this._dismissPossible(match, focus())}
              >
                ${STRINGS.notThisOne}
              </button>
            </span>`
        : nothing}
    </li>`;
  }

  /** A package of the shipment: its number, status and date; the others open on a tap. */
  private _renderPackage(item: Parcel, currentId: string): TemplateResult {
    const name = item.tracking_number?.trim() || parcelTitle(item);
    const text = this._statusText(item);
    if (item.id === currentId) {
      return html`<li aria-current="true" tabindex="-1" data-current-package>
        <strong>${name}</strong>${text ? ` · ${text}` : ""}
      </li>`;
    }
    return html`<li>
      <button
        type="button"
        class="link-btn"
        aria-label=${fmt(STRINGS.showPackage, { name })}
        aria-disabled=${this._busy ? "true" : "false"}
        @click=${() => this._switchTo(item.id)}
      >
        ${name}</button
      >${text ? ` · ${text}` : ""}
    </li>`;
  }

  private _renderTimeline(timeline: readonly TimelineEntry[]): TemplateResult {
    if (!timeline.length) {
      return html`<p class="muted">${STRINGS.noTimeline}</p>`;
    }
    const locale = this.locale;
    return html`<ol class="timeline">
      ${timelineRows(timeline, locale).map((entry) => {
        if ("count" in entry) {
          return this._renderNotes(entry, locale);
        }
        const status = statusLabel(entry.status);
        const key = `${entry.time}\u0000${entry.label}`;
        const translated = entry.translated?.trim() || null;
        const original = translated !== null && this._originals.has(key);
        const label = (translated !== null && !original ? translated : entry.label).trim();
        const time = entry.undated
          ? (entry.timeless && formatDayWithoutTime(entry.time, locale, MEDIUM_DATE)) || STRINGS.dateNotKnown
          : formatDateTime(entry.time, locale);
        const meta = [time, sourceLabel(entry.source)]
          .filter(Boolean)
          .join(" · ");
        return html`<li style=${styleMap({ "--dot-color": statusColor(entry.status) })}>
          <span class="dot" aria-hidden="true"></span>
          <div class="entry-title">${status}</div>
          ${label && label !== status ? html`<div>${label}</div>` : nothing}
          ${translated !== null
            ? html`<div class="entry-meta" data-translated>
                ${original ? STRINGS.timelineOriginal : STRINGS.timelineTranslated} ·
                <button type="button" class="link-btn" @click=${() => this._toggleOriginal(key)}>
                  ${original ? STRINGS.timelineShowTranslation : STRINGS.timelineShowOriginal}
                </button>
              </div>`
            : nothing}
          ${meta ? html`<div class="entry-meta">${meta}</div>` : nothing}
        </li>`;
      })}
    </ol>`;
  }

  /** Shows a translated row in the tracker's own words, or back in translation. */
  private _toggleOriginal(key: string): void {
    const originals = new Set(this._originals);
    if (!originals.delete(key)) {
      originals.add(key);
    }
    this._originals = originals;
  }

  /** Notes of the door: never a status, so lighter, with a small grey dot. */
  private _renderNotes(row: NoteRow, locale: LocaleOptions): TemplateResult {
    const note = homeLabel(row.home);
    const title =
      row.count === 1 ? note : fmt(row.count === 2 ? STRINGS.homeTwice : STRINGS.homeTimes, { note, count: row.count });
    const time =
      row.count === 1 ? formatDateTime(row.last, locale) : formatDateTimeRange(row.first, row.last, locale);
    const meta = [time, sourceLabel("home")].filter(Boolean).join(" · ");
    return html`<li class="note" style=${styleMap({ "--dot-color": statusColor("home") })}>
      <span class="dot" aria-hidden="true"></span>
      <div class="entry-title">${title}</div>
      <div class="entry-meta">${meta}</div>
    </li>`;
  }

  private _renderDateForm(): TemplateResult {
    const form = this._dateForm;
    const error = this._formError;
    const field = (name: keyof DateForm, label: string, type: "date" | "time", first = false) => {
      const invalid = error?.field === name;
      return html`<label class="field">
        <span class="field-label">${label}</span>
        <input
          type=${type}
          name=${name}
          .value=${live(form[name])}
          ?data-first=${first}
          aria-invalid=${invalid ? "true" : "false"}
          aria-describedby=${invalid ? "date-error" : nothing}
          @input=${this._onDateInput}
        />
      </label>`;
    };
    return html`<form id="date-form" novalidate @submit=${this._saveDate}>
      <div class="form-grid">
        ${field("eta_start", STRINGS.fieldEtaStart, "date", true)}
        ${field("eta_end", STRINGS.fieldEtaEnd, "date")}
        ${field("window_start", STRINGS.fieldWindowStart, "time")}
        ${field("window_end", STRINGS.fieldWindowEnd, "time")}
      </div>
      ${error
        ? html`<div class="alert error" id="date-error" role="alert">
            <span class="grow">${error.message}</span>
          </div>`
        : nothing}
    </form>`;
  }

  /** The tracking number for a parcel the shop sent without one; the carrier comes from it. */
  private _renderNumberForm(): TemplateResult {
    const error = this._numberError;
    return html`<form id="number-form" novalidate @submit=${this._saveNumber}>
      <label class="field">
        <span class="field-label">${STRINGS.fieldTrackingNumber}</span>
        <input
          name="tracking_number"
          required
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
          data-first
          .value=${live(this._numberForm)}
          aria-invalid=${error ? "true" : "false"}
          aria-describedby=${error ? "number-error number-hint" : "number-hint"}
          @input=${this._onNumberInput}
        />
      </label>
      <p class="hint" id="number-hint">${STRINGS.addTrackingNumberHint}</p>
      ${error
        ? html`<div class="alert error" id="number-error" role="alert">
            <span class="grow">${error}</span>
          </div>`
        : nothing}
    </form>`;
  }

  private _renderMerge(parcel: Parcel): TemplateResult {
    const { pool, shown, target } = this._mergeChoice(parcel);
    const total = pool.likely.length + pool.older.length;
    if (!total) {
      return html`<p class="empty">${STRINGS.noMergeCandidates}</p>`;
    }
    const searching = this._mergeQuery.trim() !== "";
    const withSearch = total > SEARCH_FROM;
    const olderFirst = this._mergeOlder && !searching ? pool.likely.length : -1;
    const moreOlder = !searching && !this._mergeOlder && pool.older.length > 0;
    const evidence = amazonTrackingLine(parcel, this.locale);
    return html`<p id="merge-intro">${STRINGS.mergeIntro}</p>
      ${evidence ? html`<p class="hint" id="merge-evidence" data-amazon-tracking>${evidence}</p>` : nothing}
      ${withSearch
        ? html`<label class="field">
            <span class="field-label">${STRINGS.mergeSearch}</span>
            <input
              type="search"
              data-first
              autocomplete="off"
              placeholder=${STRINGS.mergeSearchPlaceholder}
              .value=${live(this._mergeQuery)}
              @input=${this._onMergeQuery}
            />
          </label>`
        : nothing}
      <fieldset class="merge-list" aria-describedby=${evidence ? "merge-intro merge-evidence" : "merge-intro"}>
        <legend class="sr-only">${STRINGS.mergeChoose}</legend>
        ${shown.map((candidate, index) =>
          this._renderCandidate(candidate, parcel.id, {
            checked: candidate.id === target,
            first: !withSearch && index === 0,
            olderFirst: index === olderFirst,
          }),
        )}
        ${searching && !shown.length ? html`<p class="empty">${STRINGS.mergeNoMatch}</p>` : nothing}
      </fieldset>
      ${moreOlder
        ? html`<button
            type="button"
            class="link-btn"
            ?data-first=${!withSearch && !shown.length}
            @click=${this._showOlderMerge}
          >
            ${fmt(STRINGS.mergeShowOlder, { count: String(pool.older.length) })}
          </button>`
        : nothing}
      ${this._mergeHint && !target
        ? html`<p class="hint merge-hint" role="alert">${STRINGS.mergeChooseFirst}</p>`
        : nothing}
      ${this._mergeAsk && target ? this._renderMergeQuestion(parcel, target) : nothing}`;
  }

  /** "These look like two packages: …. Merge anyway?" before a merge that may be a mistake (#45). */
  private _renderMergeQuestion(parcel: Parcel, target: string): TemplateResult | typeof nothing {
    const other = this.snapshot?.parcels.find((candidate) => candidate.id === target);
    if (!other) {
      return nothing;
    }
    const { today } = this._dayContext();
    const question = fmt(STRINGS.mergeConflictQuestion, {
      first: packageLine(parcel, this.locale, today),
      second: packageLine(other, this.locale, today),
    });
    return html`<p class="hint merge-conflict" role="alert" data-merge-question>
      ${question} ${STRINGS.mergeConflictSplit}
    </p>`;
  }

  private _renderCandidate(
    candidate: Parcel,
    parcelId: string,
    marks: { checked: boolean; first: boolean; olderFirst: boolean },
  ): TemplateResult {
    return html`<label class="merge-option">
      <input
        type="radio"
        name="merge-target"
        value=${candidate.id}
        .checked=${live(marks.checked)}
        ?data-first=${marks.first}
        ?data-older-first=${marks.olderFirst}
        @change=${this._onMergeTarget}
      />
      ${this._renderCandidateLines(candidate, parcelId)}
    </label>`;
  }

  /**
   * A parcel the viewed one may be: shop, status and day, whether Amazon's
   * tracking rules it out or points to another package, carrier and numbers,
   * when Amazon's tracking has it delivered, who wrote about it, and its
   * items. Without items, why they aren't known and which other orders it
   * could also be.
   */
  private _renderCandidateLines(candidate: Parcel, parcelId: string): TemplateResult {
    const lines = candidateLines(candidate, this.locale);
    const also = lines.items
      ? null
      : couldAlsoBe(alsoPossible(this.snapshot?.merge_suggestions, candidate.id, parcelId));
    const evidence = amazonTrackingLine(candidate, this.locale);
    const mark = amazonMark(candidate.id, this._ruledOut(parcelId), this._pointsElsewhere(parcelId));
    const another = this._anotherPackage(candidate, parcelId);
    return html`<span class="merge-lines">
      <span class="merge-line"><strong>${lines.title}</strong> · ${lines.when}</span>
      ${another
        ? html`<span class="merge-line ruled-out" data-another-package>
            <ha-icon icon="mdi:package-variant-closed-remove" aria-hidden="true"></ha-icon>
            <span>${another}</span>
          </span>`
        : nothing}
      ${mark === "ruled_out"
        ? html`<span class="merge-line ruled-out" data-ruled-out>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${STRINGS.amazonRulesOut}</span>
          </span>`
        : nothing}
      ${mark === "elsewhere"
        ? html`<span class="merge-line ruled-out" data-points-elsewhere>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${STRINGS.amazonPointsElsewhere}</span>
          </span>`
        : nothing}
      <span class="merge-line muted">${lines.carrier}</span>
      ${evidence ? html`<span class="merge-line muted" data-amazon-tracking>${evidence}</span>` : nothing}
      ${lines.emails ? html`<span class="merge-line muted">${lines.emails}</span>` : nothing}
      <span class="merge-line items ${lines.items ? "" : "muted"}">
        ${lines.items ?? lines.noItems}
      </span>
      ${also ? html`<span class="merge-line items" data-also>${also}</span>` : nothing}
    </span>`;
  }

  /**
   * "Another package: DPD …00212, due Tue 29 Dec" when a candidate looks like
   * another package than the parcel on show (#45); null otherwise.
   */
  private _anotherPackage(candidate: Parcel, parcelId: string): string | null {
    const parcel = this._parcel;
    const { today, timeZone } = this._dayContext();
    if (parcel?.id !== parcelId || !packagesConflict(parcel, candidate, timeZone)) {
      return null;
    }
    return fmt(STRINGS.mergeAnotherPackage, { package: packageLine(candidate, this.locale, today) });
  }

  /** Today and the server's time zone, from the snapshot. */
  private _dayContext(): DayContext {
    const settings = this.snapshot?.settings;
    return {
      today: settings?.today ?? "",
      timeZone: settings?.time_zone ?? Intl.DateTimeFormat().resolvedOptions().timeZone,
    };
  }

  private _renderSplit(): TemplateResult {
    return html`<fieldset aria-describedby="split-hint">
        <legend>${STRINGS.splitIntro}</legend>
        <div class="split-list">
          ${this._splitRows.map(
            (row, index) => html`<label class="check-row split-row">
              <input
                type="checkbox"
                .value=${row.lead}
                .checked=${live(this._splitSelection.includes(row.lead))}
                ?data-first=${index === 0}
                @change=${this._onSplitChange}
              />
              <span class="origin-body">${this._renderOriginBody(row, true)}</span>
            </label>`,
          )}
        </div>
      </fieldset>
      <p class="hint" id="split-hint">${STRINGS.splitHint}</p>`;
  }

  private _renderActions(parcel: Parcel): TemplateResult {
    const busy = this._busy ? "true" : "false";
    const cancel = html`<button type="button" class="btn" data-cancel @click=${this._backToView}>
      ${STRINGS.cancel}
    </button>`;
    switch (this._mode) {
      case "date":
      case "number":
        return html`<div class="dialog-actions">
          ${cancel}
          <button
            type="submit"
            form=${`${this._mode}-form`}
            class="btn primary"
            aria-disabled=${busy}
          >
            ${STRINGS.save}
          </button>
        </div>`;
      case "merge": {
        const { pool, target } = this._mergeChoice(parcel);
        return html`<div class="dialog-actions">
          ${cancel}
          ${pool.likely.length + pool.older.length
            ? html`<button
                type="button"
                class="btn primary"
                aria-disabled=${this._busy || !target ? "true" : "false"}
                @click=${this._merge}
              >
                ${this._mergeAsk && target ? STRINGS.mergeAnyway : STRINGS.mergeConfirm}
              </button>`
            : nothing}
        </div>`;
      }
      case "split": {
        const valid = isValidSplit(this._splitChosen, this._splitRows.length);
        return html`<div class="dialog-actions">
          ${cancel}
          <button
            type="button"
            class="btn primary"
            aria-disabled=${this._busy || !valid ? "true" : "false"}
            @click=${this._split}
          >
            ${STRINGS.splitConfirm}
          </button>
        </div>`;
      }
      case "archive":
        return html`<div class="dialog-actions">
          ${cancel}
          <button
            type="button"
            class="btn primary danger"
            aria-disabled=${busy}
            @click=${this._archive}
          >
            ${STRINGS.archive}
          </button>
        </div>`;
      case "code":
        return html`<div class="dialog-actions">
          <button type="button" class="btn primary" data-cancel @click=${this._backToView}>
            ${STRINGS.done}
          </button>
        </div>`;
      case "share":
      case "help": {
        const share = this._mode === "share";
        const native = share && typeof navigator.share === "function";
        return html`<div class="dialog-actions">
          <button type="button" class="btn" data-cancel @click=${this._backToView}>
            ${STRINGS.done}
          </button>
          <button
            type="button"
            class="btn primary"
            data-first
            @click=${share ? this._shareNow : this._copyHelp}
          >
            <ha-icon
              icon=${native ? "mdi:share-variant" : "mdi:content-copy"}
              aria-hidden="true"
            ></ha-icon
            >${native ? STRINGS.share : STRINGS.copy}
          </button>
        </div>`;
      }
      default: {
        const canSplit = this._splitRows.length >= 2;
        return html`<div class="dialog-actions" role="group" aria-label=${STRINGS.actions}>
          <button type="button" class="btn" data-mode="date" @click=${this._editDate}>
            ${STRINGS.editDate}
          </button>
          ${canCheckAgain(parcel, this.snapshot?.settings.user_is_admin === true)
            ? html`<button
                type="button"
                class="btn"
                data-check-again
                title=${STRINGS.checkAgainHint}
                aria-disabled=${busy}
                @click=${this._checkAgain}
              >
                ${this._checking ? STRINGS.checkingAgain : STRINGS.checkAgain}
              </button>`
            : nothing}
          <button type="button" class="btn" data-mode="merge" @click=${this._startMerge}>
            ${STRINGS.mergeWith}
          </button>
          ${canSplit
            ? html`<button type="button" class="btn" data-mode="split" @click=${this._startSplit}>
                ${STRINGS.split}
              </button>`
            : nothing}
          ${canShare(parcel)
            ? html`<button type="button" class="btn" data-mode="share" @click=${this._startShare}>
                ${STRINGS.share}
              </button>`
            : nothing}
          ${parcel.status === "delivered" && !parcel.restricted
            ? html`<button type="button" class="btn" data-mode="help" @click=${this._startHelp}>
                ${STRINGS.notReceived}
              </button>`
            : nothing}
          ${parcel.archived
            ? nothing
            : html`<button
                type="button"
                class="btn danger"
                data-mode="archive"
                @click=${this._startArchive}
              >
                ${STRINGS.archive}
              </button>`}
          ${isActiveStatus(parcel.status)
            ? html`<span class="spacer"></span>
                <button
                  type="button"
                  class="btn"
                  aria-disabled=${busy}
                  @click=${this._markDelivered}
                >
                  <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${STRINGS.markDelivered}
                </button>`
            : nothing}
        </div>`;
      }
    }
  }

  private _setMode(mode: Exclude<Mode, "view">): void {
    this._mode = mode;
    this._error = null;
    this._formError = null;
    // The view's first field or its main action, as Share; else Cancel or Done.
    void this.focusAfterRender(mode === "archive" ? "[data-cancel]" : "[data-first]", "[data-cancel]");
  }

  private _backToView(): void {
    const previous = this._mode;
    this._mode = "view";
    this._error = null;
    this._formError = null;
    this._resetNumber();
    void this.focusAfterRender(`[data-mode="${previous}"]`);
  }

  private _editDate(): void {
    const parcel = this._parcel;
    this._dateForm = parcel ? parcelToDateForm(parcel) : EMPTY_DATE_FORM;
    this._setMode("date");
  }

  private _addNumber(): void {
    this._resetNumber();
    this._setMode("number");
  }

  private _startMerge(): void {
    this._mergeTarget = "";
    this._mergeQuery = "";
    this._mergeOlder = false;
    this._mergeHint = false;
    this._mergeAsk = false;
    this._setMode("merge");
  }

  private _startSplit(): void {
    this._splitSelection = [];
    this._setMode("split");
  }

  private _startArchive(): void {
    this._setMode("archive");
  }

  /** The service call for the open parcel; `then` runs after success, `onError` shows its error. */
  private _parcelService(
    service: string,
    data: Record<string, unknown>,
    then?: () => void,
    onError?: (message: string) => void,
  ): void {
    const hass = this.hass;
    const parcel = this._parcel;
    if (!hass || !parcel) {
      return;
    }
    void this.runAction(
      () => callParcelsService(hass, service, { parcel_id: parcel.id, ...data }),
      then,
      onError,
    );
  }

  private _confirm(): void {
    this._parcelService("update", { confirm: true });
  }

  /**
   * Whether an automatic merge's Undo and Keep wait: for the action in
   * progress, or, once one worked, until the parcel shown loses the merge.
   */
  private _mergeWaits(parcel: Parcel, key: (parcel: Parcel) => string | null = mergeKey): boolean {
    return this._busy || (this._settledMerge !== null && this._settledMerge === key(parcel));
  }

  /** Undoes an automatic merge, saying so: the Undo button goes with the merge. */
  private _undoMerge(): void {
    const parcel = this._parcel;
    if (!parcel || this._mergeWaits(parcel)) {
      return;
    }
    const key = mergeKey(parcel);
    this._originNotice = null;
    this._parcelService("undo_merge", { by_hand: false }, () => {
      this._settledMerge = key;
      this._originNotice = { text: STRINGS.mergeUndoneNotice, undo: null, show: null };
      this._focusAfterUndo([HAND_UNDO]);
    });
  }

  /**
   * Takes one order or parcel out of a merge, saying which (#51): the one
   * shown `index`th, whose place the next one takes.
   */
  private _undoPart(part: readonly string[], byHand: boolean, label: string, index = 0): void {
    if (this._busy) {
      return;
    }
    this._originNotice = null;
    this._parcelService("undo_merge", { by_hand: byHand, origins: [...part] }, () => {
      this._partsGone = new Set([...this._partsGone, ...part]);
      this._originNotice = {
        text: fmt(STRINGS.mergePartUndoneNotice, { part: label }),
        undo: null,
        show: null,
      };
      void this._load();
      const list = `[data-merge-parts="${byHand ? "hand" : "auto"}"]`;
      this._focusAfterUndo([
        `${list} [data-undo-part="${index}"]`,
        ...(index > 0 ? [`${list} [data-undo-part="${index - 1}"]`] : []),
        byHand ? HAND_UNDO : AUTO_UNDO,
      ]);
    });
  }

  /**
   * Where focus goes once an Undo, or Done, is in, as what it acted on
   * goes: the first of `undos` still shown, else the message saying what
   * was done, else the Status line; never back up to ✕ (#49 review 5).
   */
  private _focusAfterUndo(undos: readonly string[], message = true): void {
    void this.focusFirstAfterRender([
      ...undos,
      ...(message ? ["[data-origin-notice]"] : []),
      `#${STATUS_HEADING}`,
    ]);
  }

  /** Takes apart what the user merged in by hand, saying so (#49). */
  private _undoHandMerge(): void {
    const parcel = this._parcel;
    if (!parcel || this._mergeWaits(parcel, handMergeKey)) {
      return;
    }
    const key = handMergeKey(parcel);
    this._originNotice = null;
    this._parcelService("undo_merge", { by_hand: true }, () => {
      this._settledMerge = key;
      this._originNotice = { text: STRINGS.mergeUndoneNotice, undo: null, show: null };
      this._focusAfterUndo([AUTO_UNDO]);
    });
  }

  private _keepMerge(): void {
    const parcel = this._parcel;
    if (!parcel || this._mergeWaits(parcel)) {
      return;
    }
    const key = mergeKey(parcel);
    this._parcelService("update", { confirm_merge: true }, () => {
      this._settledMerge = key;
    });
  }

  /** Takes back a delivery marked by hand, kept or inferred. */
  private _unarchive(): void {
    this._parcelService("unarchive", {});
  }

  private _undoDelivery(): void {
    this._parcelService("undo_delivery", {});
  }

  private _keepInferred(): void {
    this._parcelService("update", { confirm_delivery: true });
  }

  private _markDelivered(): void {
    this._parcelService("mark_delivered", {});
  }

  /** Reads the parcel's e-mails again; the parcel stays, and the answer says what happened. */
  private async _checkAgain(): Promise<void> {
    const hass = this.hass;
    const parcel = this._parcel;
    if (!hass || !parcel || this._busy) {
      return;
    }
    const run = ++this._checkRun;
    let result = normalizeCheckAgain(null);
    this._checkStatus = null;
    this._checking = true;
    await this.runAction(
      async () => {
        const raw = await callParcelsCommand<unknown>(hass, "parcel/check_again", {
          parcel_id: parcel.id,
        });
        result = normalizeCheckAgain(raw);
      },
      () => {
        const settings = this.snapshot?.settings;
        this._checkStatus = checkAgainText(result, {
          enabled: settings?.ai_enabled === true,
          mode: settings?.ai_mode ?? "off",
        });
      },
    );
    if (run === this._checkRun) {
      this._checking = false;
    }
  }

  private _dismissCheckStatus(): void {
    this._checkStatus = null;
  }

  private _archive(): void {
    this._parcelService("archive", {}, () => this.closeDialog());
  }

  private _onPrivateClick(event: MouseEvent): void {
    // A disabled-looking switch must not change while a call runs.
    if (this._busy) {
      event.preventDefault();
    }
  }

  /** "Fri, 8 Jan 2027 · 28 days left", and when it's typical, a hint that the shop's terms decide. */
  private _returnWindowFact(window: ReturnWindow): TemplateResult {
    const today = this.snapshot?.settings.today ?? "";
    const left = today ? diffDays(today, window.last_day) : null;
    const days =
      left === null
        ? ""
        : left <= 0
          ? STRINGS.returnLastDay
          : left === 1
            ? STRINGS.returnOneDayLeft
            : fmt(STRINGS.returnDaysLeft, { count: String(left) });
    const hint = window.report ? STRINGS.reportTypicalHint : STRINGS.returnTypicalHint;
    return html`${formatDate(window.last_day, this.locale, EXPECTED_FORMAT)}${days ? ` · ${days}` : ""}${window.typical
      ? html`<p class="hint" data-return-hint>${hint}</p>`
      : nothing}`;
  }

  private _toggleReminder(event: Event): void {
    const value = (event.currentTarget as HTMLInputElement).checked;
    const hass = this.hass;
    const parcel = this._parcel;
    if (!hass || !parcel || this._busy) {
      return;
    }
    this._pendingReminder = value;
    void this.runAction(async () => {
      try {
        await callParcelsService(hass, "update", { parcel_id: parcel.id, return_reminder: value });
      } catch (error) {
        this._pendingReminder = null;
        throw error;
      }
    });
  }

  private _togglePrivate(event: Event): void {
    const value = (event.currentTarget as HTMLInputElement).checked;
    const hass = this.hass;
    const parcel = this._parcel;
    if (!hass || !parcel || this._busy) {
      return;
    }
    this._pendingPrivate = value;
    void this.runAction(async () => {
      try {
        await callParcelsService(hass, "update", { parcel_id: parcel.id, private: value });
      } catch (error) {
        this._pendingPrivate = null;
        throw error;
      }
    });
  }

  private _onDateInput(event: Event): void {
    const input = event.currentTarget as HTMLInputElement;
    const name = input.name as keyof DateForm;
    this._dateForm = { ...this._dateForm, [name]: input.value };
    this._formError = null;
  }

  private _saveDate(event: Event): void {
    event.preventDefault();
    const parcel = this._parcel;
    if (!parcel || this._busy) {
      return;
    }
    const form = this._dateForm;
    const problem = dateProblem(form);
    if (problem) {
      this._formError = problem;
      void this.focusAfterRender(`[name="${problem.field}"]`);
      return;
    }
    const data = dateFormToUpdate(parcel.id, form);
    this._parcelService("update", data, () => this._backToView());
  }

  private _onNumberInput(event: Event): void {
    const input = event.currentTarget as HTMLInputElement;
    if (input.value !== this._numberForm) {
      this._numberError = null;
    }
    this._numberForm = input.value;
  }

  /**
   * Sets the tracking number as the parcels.update service does for any
   * parcel: the carrier comes from it, when its format names one, and a
   * parcel with the same number joins this one. Words aren't sent.
   */
  private _saveNumber(event: Event): void {
    event.preventDefault();
    if (!this._parcel || this._busy) {
      return;
    }
    const number = this._numberForm.trim();
    const problem = numberProblem(number);
    this._numberError = problem;
    if (problem) {
      void this.focusAfterRender('[name="tracking_number"]');
      return;
    }
    this._parcelService(
      "update",
      { tracking_number: number },
      () => this._numberSaved(),
      (message) => {
        this._numberError = message;
        void this.focusAfterRender('[name="tracking_number"]');
      },
    );
  }

  /** Back to the parcel, which shows its number once the next snapshot has it. */
  private _numberSaved(): void {
    this._mode = "view";
    this._resetNumber();
    void this.focusAfterRender('[data-mode="date"]');
  }

  /**
   * Every other parcel the viewer may see, likely matches first and the ones
   * Amazon's tracking rules out or points away from last.
   */
  private _mergePool(parcel: Parcel): MergeCandidates {
    const snapshot = this.snapshot;
    if (!snapshot) {
      return { likely: [], older: [] };
    }
    const last = new Set([...this._ruledOut(parcel.id), ...this._pointsElsewhere(parcel.id)]);
    return rankMergeCandidates(snapshot.parcels, parcel, this._dayContext(), last);
  }

  /** The parcels Amazon's tracking rules out as the given parcel's package, once its details are in. */
  private _ruledOut(parcelId: string): ReadonlySet<string> {
    const details = this._details;
    return new Set(details?.parcel.id === parcelId ? details.contradicted : []);
  }

  /** The parcels Amazon's tracking points away from for the given parcel, once its details are in. */
  private _pointsElsewhere(parcelId: string): ReadonlySet<string> {
    const details = this._details;
    return new Set(details?.parcel.id === parcelId ? details.elsewhere : []);
  }

  /** The candidates on show, and the chosen one while it is on show. */
  private _mergeChoice(parcel: Parcel): { pool: MergeCandidates; shown: Parcel[]; target: string } {
    const pool = this._mergePool(parcel);
    const query = this._mergeQuery.trim();
    let shown = pool.likely;
    if (query) {
      shown = searchCandidates([...pool.likely, ...pool.older], query);
    } else if (this._mergeOlder) {
      shown = [...pool.likely, ...pool.older];
    }
    const target = shown.some((candidate) => candidate.id === this._mergeTarget) ? this._mergeTarget : "";
    return { pool, shown, target };
  }

  private _onMergeTarget(event: Event): void {
    this._mergeTarget = (event.currentTarget as HTMLInputElement).value;
    this._mergeHint = false;
    this._mergeAsk = false;
  }

  private _onMergeQuery(event: Event): void {
    this._mergeQuery = (event.currentTarget as HTMLInputElement).value;
  }

  private _showOlderMerge(): void {
    this._mergeOlder = true;
    void this.focusAfterRender("[data-older-first]");
  }

  /** Merges a possible match; the dialog follows the parcel that remains. */
  private _acceptPossible(match: PossibleMatch, focus: () => void): void {
    const hass = this.hass;
    if (!hass) {
      return;
    }
    let merged: string | null = null;
    void this.runAction(
      async () => {
        const result = await callParcelsCommand<{ parcel_id?: unknown }>(
          hass,
          "suggestion/accept",
          { suggestion_id: match.suggestionId, parcel_id: match.candidateId },
        );
        merged = typeof result?.parcel_id === "string" ? result.parcel_id : null;
      },
      () => {
        if (merged !== null && merged !== this._parcelId) {
          this._parcelId = merged;
          this._details = null;
          this._loadError = null;
    this._loadPrivate = false;
          void this._load();
        }
        focus();
      },
    );
  }

  /** Rules a possible match out: the two parcels are kept apart. */
  private _dismissPossible(match: PossibleMatch, focus: () => void): void {
    const hass = this.hass;
    if (!hass) {
      return;
    }
    void this.runAction(
      () =>
        callParcelsCommand(hass, "suggestion/dismiss", {
          suggestion_id: match.suggestionId,
          parcel_id: match.candidateId,
        }),
      focus,
    );
  }

  private _merge(): void {
    const hass = this.hass;
    const parcel = this._parcel;
    if (!hass || !parcel) {
      return;
    }
    const { target } = this._mergeChoice(parcel);
    if (!target) {
      this._mergeHint = true;
      void this.focusAfterRender('input[name="merge-target"]');
      return;
    }
    const other = this.snapshot?.parcels.find((candidate) => candidate.id === target);
    const { timeZone } = this._dayContext();
    if (!this._mergeAsk && other && packagesConflict(parcel, other, timeZone)) {
      // Two packages, most likely: ask before merging them, with focus on
      // Cancel, so a double press doesn't answer (#45).
      this._mergeAsk = true;
      this._mergeAskedAt = Date.now();
      void this.focusAfterRender("[data-cancel]");
      return;
    }
    if (this._mergeAsk && Date.now() - this._mergeAskedAt < MERGE_ANYWAY_DELAY_MS) {
      return;
    }
    // The open parcel is the target: the chosen one is merged into it.
    void this.runAction(
      () => callParcelsService(hass, "merge", { parcel_ids: [parcel.id, target] }),
      () => this._backToView(),
    );
  }

  private _onSplitChange(event: Event): void {
    const input = event.currentTarget as HTMLInputElement;
    const others = this._splitSelection.filter((id) => id !== input.value);
    this._splitSelection = input.checked ? [...others, input.value] : others;
  }

  private _split(): void {
    const rows = this._splitRows;
    const chosen = this._splitChosen;
    if (!isValidSplit(chosen, rows.length)) {
      return;
    }
    // A row moves with what the local AI read in its e-mail.
    this._parcelService("split", { origins: rowIds(rows, chosen) }, () => this._backToView());
  }

  private _onOriginsToggle(event: Event): void {
    this._originsOpen = (event.currentTarget as HTMLDetailsElement).open;
  }

  private _toggleFold(key: string): void {
    const folds = new Set(this._openFolds);
    if (!folds.delete(key)) {
      folds.add(key);
    }
    this._openFolds = folds;
  }

  private _dismissOriginNotice(): void {
    this._originNotice = null;
  }

  private _showParcel(parcelId: string | null): void {
    if (parcelId !== null) {
      this._switchTo(parcelId);
    }
  }

  /** After a row action, focus stays with the "E-mails" section, or goes to the close button. */
  private async _focusOrigins(): Promise<void> {
    await this.updateComplete;
    if (!this.isOpen) {
      return;
    }
    const summary = this.renderRoot.querySelector<HTMLElement>("dialog [data-origins-summary]");
    if (summary) {
      summary.focus();
    } else {
      this.focusInDialog("[data-autofocus]");
    }
  }

  /** Moves a row, with what the local AI read in its e-mail, to a new parcel; Undo merges it back. */
  private _moveRow(row: OriginRow): void {
    const hass = this.hass;
    const parcel = this._parcel;
    if (!hass || !parcel || this._busy) {
      return;
    }
    const parcelId = parcel.id;
    let created: string | null = null;
    this._originNotice = null;
    void this.runAction(
      async () => {
        created = await callParcelsServiceForParcel(hass, "split", {
          parcel_id: parcelId,
          origins: row.ids,
        });
      },
      () => {
        const moved = created;
        this._originNotice = {
          text: STRINGS.movedNotice,
          undo: moved === null ? null : () => this._moveBack(parcelId, moved),
          show: moved,
        };
        void this._load();
        void this._focusOrigins();
      },
    );
  }

  private _moveBack(parcelId: string, moved: string): void {
    const hass = this.hass;
    if (!hass || this._busy) {
      return;
    }
    void this.runAction(
      () => callParcelsService(hass, "merge", { parcel_ids: [parcelId, moved] }),
      () => {
        this._originNotice = { text: STRINGS.movedBackNotice, undo: null, show: null };
        void this._load();
        void this._focusOrigins();
      },
    );
  }

  /**
   * Removes an e-mail from Parcels, with what it added (administrators). It
   * waits under Filtered; Undo restores it, and it's read again.
   */
  /**
   * "For Alex?": an e-mail names who the parcel is for, and it may be one of
   * the people. Nothing changes until Yes; No is remembered.
   */
  private _renderRecipientQuestion(parcel: Parcel): TemplateResult | typeof nothing {
    const person = parcel.recipient_question;
    const name = person ? personName(this.hass, person) : null;
    if (!person || !name) {
      return nothing;
    }
    const busy = this._busy ? "true" : "false";
    return html`<div
      class="alert"
      role="group"
      aria-labelledby="recipient-question"
      data-recipient-question
    >
      <ha-icon icon="mdi:account-question-outline" aria-hidden="true"></ha-icon>
      <span class="grow">
        <strong id="recipient-question">${fmt(STRINGS.recipientQuestion, { name })}</strong>
        <span class="hint recipient-hint">${fmt(STRINGS.recipientQuestionHint, { name })}</span>
      </span>
      <button
        type="button"
        class="btn"
        data-recipient-yes
        aria-label=${fmt(STRINGS.recipientYesLabel, { name })}
        aria-disabled=${busy}
        @click=${() => this._answerRecipient(person, "yes")}
      >
        ${STRINGS.recipientYes}
      </button>
      <button
        type="button"
        class="btn"
        data-recipient-no
        aria-label=${fmt(STRINGS.recipientNoLabel, { name })}
        aria-disabled=${busy}
        @click=${() => this._answerRecipient(person, "no")}
      >
        ${STRINGS.recipientNo}
      </button>
    </div>`;
  }

  /** "Alex · named in its e-mail", with "Not for Alex" for who may say so. */
  private _recipientFact(parcel: Parcel): TemplateResult | null {
    const person = parcel.recipient;
    const name = person && !parcel.restricted ? personName(this.hass, person) : null;
    if (!person || !name) {
      return null;
    }
    const how = parcel.recipient_automatic ? STRINGS.recipientAutomatic : STRINGS.recipientConfirmed;
    return html`<span data-recipient>${fmt(how, { name })}</span>${parcel.recipient_answerable
        ? html` <button
            type="button"
            class="link-btn"
            data-recipient-not
            aria-disabled=${this._busy ? "true" : "false"}
            @click=${() => this._answerRecipient(person, "no")}
          >
            ${fmt(STRINGS.recipientNotFor, { name })}
          </button>`
        : nothing}`;
  }

  private _answerRecipient(person: string, answer: "yes" | "no"): void {
    const hass = this.hass;
    const parcel = this._parcel;
    if (!hass || !parcel || this._busy) {
      return;
    }
    const parcelId = parcel.id;
    void this.runAction(() =>
      callParcelsCommand(hass, "recipient", { parcel_id: parcelId, person_id: person, answer }),
    );
  }

  /** Asks the card to open Test this e-mail over the details, for the row's e-mail. */
  private _testRow(row: OriginRow, event: MouseEvent): void {
    const parcel = this._parcel;
    if (!parcel) {
      return;
    }
    const request: TestEmailRequest = {
      pick: { parcel_id: parcel.id, origin_id: row.lead },
      opener: event.currentTarget as HTMLElement | null,
    };
    this.dispatchEvent(new CustomEvent<TestEmailRequest>(TEST_EMAIL_EVENT, { detail: request }));
  }

  private _removeRow(row: OriginRow): void {
    const hass = this.hass;
    const parcel = this._parcel;
    if (!hass || !parcel || this._busy) {
      return;
    }
    const parcelId = parcel.id;
    let filtered: string | null = null;
    let kept = true;
    this._originNotice = null;
    void this.runAction(
      async () => {
        const result = await callParcelsCommand<{ filtered_id?: unknown; parcel_id?: unknown }>(
          hass,
          "origin/remove",
          { parcel_id: parcelId, origin_id: row.lead },
        );
        filtered = typeof result?.filtered_id === "string" ? result.filtered_id : null;
        kept = typeof result?.parcel_id === "string";
      },
      () => {
        const entry = filtered;
        this._originNotice = {
          text: kept ? STRINGS.removedNotice : STRINGS.removedGoneNotice,
          undo: entry === null ? null : () => this._restoreRow(entry, parcelId),
          show: null,
        };
        if (kept) {
          void this._load();
        }
        void this._focusOrigins();
      },
    );
  }

  /** Restores a removed e-mail; the dialog follows it when its parcel went with it. */
  private _restoreRow(filteredId: string, parcelId: string): void {
    const hass = this.hass;
    if (!hass || this._busy) {
      return;
    }
    let review: string | null = null;
    let parcels: string[] = [];
    void this.runAction(
      async () => {
        const result = await callParcelsCommand<{ review_id?: unknown; parcel_ids?: unknown }>(
          hass,
          "review/restore",
          { filtered_id: filteredId },
        );
        review = typeof result?.review_id === "string" ? result.review_id : null;
        const ids = result?.parcel_ids;
        parcels = Array.isArray(ids) ? ids.filter((id): id is string => typeof id === "string") : [];
      },
      () => {
        const gone =
          this._parcelId === parcelId &&
          !this.snapshot?.parcels.some((item) => item.id === parcelId);
        const outcome = restoreOutcome({ review, parcels }, parcelId, gone);
        if (outcome.follow !== null) {
          this._parcelId = outcome.follow;
          this._details = null;
          this._loadError = null;
    this._loadPrivate = false;
        }
        this._originNotice = {
          text: RESTORE_NOTICES[outcome.notice],
          undo: null,
          show: outcome.show,
        };
        void this._load();
        void this._focusOrigins();
      },
    );
  }

  private async _copy(event: MouseEvent): Promise<void> {
    const button = event.currentTarget as HTMLElement;
    const number = this._parcel?.tracking_number?.trim();
    if (!number) {
      return;
    }
    this._copyState = "idle";
    try {
      if (!navigator.clipboard?.writeText) {
        throw new Error("Clipboard API unavailable");
      }
      await navigator.clipboard.writeText(number);
      this._copyState = "copied";
      return;
    } catch {
      // Not available (e.g. Home Assistant over plain http): copy the selected text instead.
    }
    const input = this.renderRoot.querySelector<HTMLInputElement>("#tracking-number");
    input?.focus();
    input?.select();
    let copied = false;
    try {
      copied = document.execCommand("copy");
    } catch {
      copied = false;
    }
    this._copyState = copied ? "copied" : "failed";
    if (copied) {
      button.focus();
    }
  }
}

defineElement("parcels-details-dialog", ParcelsDetailsDialog);

declare global {
  interface HTMLElementTagNameMap {
    "parcels-details-dialog": ParcelsDetailsDialog;
  }
}
