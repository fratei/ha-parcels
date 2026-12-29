/** The parcel chip shared by the week and list cards. */
import { html, nothing, type TemplateResult } from "lit";
import { classMap } from "lit/directives/class-map.js";
import { styleMap } from "lit/directives/style-map.js";
import {
  attentionText,
  chipMeta,
  chipPin,
  describeParcel,
  itemsSummary,
  sellerLine,
  sellerName,
  splitOrdersName,
} from "./describe.ts";
import type { LocaleOptions } from "./format.ts";
import { boxParcel } from "./groups.ts";
import { parcelTitle } from "./labels.ts";
import type { Placement } from "./placement.ts";
import { liftsBox, mayHoldLine, ridersState } from "./riders.ts";
import { RETURN_COLOR, RETURN_ICON, describeReturn, isReturnDone, returnStateLine, returnTitle } from "./returns.ts";
import { shownStatus, statusColor, statusIcon } from "./status.ts";
import { STRINGS, fmt } from "./strings.ts";
import type { CustomerReturn, Parcel } from "./types.ts";
import { safeHttpsUrl } from "./url.ts";

export interface ChipOptions {
  locale: LocaleOptions;
  placement?: Placement | null;
  continuesBefore?: boolean;
  continuesAfter?: boolean;
  /** Show the status in the meta line (the list card). */
  showStatus?: boolean;
  /** Show the dates of a span over several days (the stacked week). */
  showRange?: boolean;
  /** Show the estimated delivery of a parcel without an expected day (the list card). */
  showEstimate?: boolean;
  /** The packages of a shipment shown as one box, the parcel among them; absent when alone. */
  members?: readonly Parcel[];
  /** "Possibly: …", shown instead of "Items not known yet" when a suggestion names candidates. */
  possibly?: string | null;
  /** The orders riding along that the box may hold (#46). */
  riders?: readonly Parcel[];
  /** What tells it from another row that reads the same, "Order …54321" (#49; see twins.ts). */
  tag?: string | null;
  /** An Undo or Keep for this parcel (or a package in its box) is running. */
  busy?: boolean;
  /** Extra inline styles, e.g. the position in the week grid. */
  position?: Readonly<Record<string, string>>;
  /** The status as an icon in its colour, instead of the tick (the plain appearance). */
  statusIcon?: boolean;
  onOpen: (parcel: Parcel, opener: HTMLElement) => void;
  onUndoMerge: (parcel: Parcel) => void;
  onKeepMerge: (parcel: Parcel) => void;
  onUndoInferred: (parcel: Parcel) => void;
  onKeepInferred: (parcel: Parcel) => void;
  /** Opens the form for the tracking number of a package the shop shipped without one. */
  onAddNumber?: (parcel: Parcel, opener: HTMLElement) => void;
}

/**
 * Selector of the main button of the chip showing a parcel, alone or in a
 * shipment's box (the first one when it shows on several days), or riding
 * along in a box's row (#46).
 */
export function chipSelector(parcelId: string): string {
  const id = CSS.escape(parcelId);
  return `.chip[data-parcels~="${id}"] button.chip-main, .chip[data-riders~="${id}"] button.chip-main`;
}

interface NoteText {
  icon: string;
  label: string;
  /** Which package of a box the note is about (its tracking number). */
  detail: string | null;
  undoLabel: string;
  keepLabel: string;
}

/** A note under the chip about something done automatically, with Undo and Keep. */
function renderNote(
  text: NoteText,
  busy: boolean | undefined,
  onUndo: () => void,
  onKeep: () => void,
): TemplateResult {
  const disabled = busy ? "true" : "false";
  return html`<div class="merge-note">
    <ha-icon icon=${text.icon} aria-hidden="true"></ha-icon>
    <span class="merge-label"
      >${text.label}${text.detail
        ? html` <span class="merge-detail">${text.detail}</span>`
        : nothing}</span
    >
    <button
      type="button"
      class="link-btn"
      aria-label=${text.undoLabel}
      aria-disabled=${disabled}
      @click=${onUndo}
    >
      ${STRINGS.undo}
    </button>
    <button
      type="button"
      class="link-btn"
      aria-label=${text.keepLabel}
      aria-disabled=${disabled}
      @click=${onKeep}
    >
      ${STRINGS.keep}
    </button>
  </div>`;
}

/** The name a note's buttons use: the parcel's, plus the package's number in a box. */
interface NoteSubject {
  title: string;
  detail: string | null;
}

function noteSubject(parcel: Parcel, title: string, inBox: boolean): NoteSubject {
  const detail = inBox ? (parcel.tracking_number?.trim() ?? null) || null : null;
  return { title: detail ? `${title} ${detail}` : title, detail };
}

function renderMergeNote(parcel: Parcel, subject: NoteSubject, options: ChipOptions): TemplateResult {
  const { title, detail } = subject;
  return renderNote(
    {
      icon: "mdi:call-merge",
      label: STRINGS.autoMerged,
      detail,
      undoLabel: fmt(STRINGS.undoMergeLabel, { title }),
      keepLabel: fmt(STRINGS.keepMergeLabel, { title }),
    },
    options.busy,
    () => options.onUndoMerge(parcel),
    () => options.onKeepMerge(parcel),
  );
}

function renderInferredNote(
  parcel: Parcel,
  subject: NoteSubject,
  options: ChipOptions,
): TemplateResult {
  const { title, detail } = subject;
  return renderNote(
    {
      icon: "mdi:package-variant-closed-check",
      label: STRINGS.inferred,
      detail,
      undoLabel: fmt(STRINGS.undoInferredLabel, { title }),
      keepLabel: fmt(STRINGS.keepInferredLabel, { title }),
    },
    options.busy,
    () => options.onUndoInferred(parcel),
    () => options.onKeepInferred(parcel),
  );
}

/**
 * The shop shipped the package without a tracking number: a link to the
 * shop's order page (only its owners get it) and a button to add the number.
 */
function renderAwaitingNote(parcel: Parcel, subject: NoteSubject, options: ChipOptions): TemplateResult {
  const { title } = subject;
  const link = safeHttpsUrl(parcel.order_link);
  const onAddNumber = options.onAddNumber;
  return html`<div class="merge-note" data-awaiting-number>
    <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
    <span class="merge-label">${STRINGS.awaitingNumber}</span>
    ${link
      ? html`<a
          class="link-btn"
          href=${link}
          target="_blank"
          rel="noopener noreferrer"
          aria-label=${`${fmt(STRINGS.openOrderPageLabel, { title })} ${STRINGS.opensInNewTab}`}
          >${STRINGS.openOrderPage}</a
        >`
      : nothing}
    ${onAddNumber
      ? html`<button
          type="button"
          class="link-btn"
          aria-label=${fmt(STRINGS.addTrackingNumberLabel, { title })}
          @click=${(event: MouseEvent) => onAddNumber(parcel, event.currentTarget as HTMLElement)}
        >
          ${STRINGS.addTrackingNumber}
        </button>`
      : nothing}
  </div>`;
}

/** Keeps an empty line's height, so every chip has three lines. */
const BLANK = "\u00a0";

/** A box's orders, whose "+N" of the others stays when the line is cut (#48). */
function renderOrders(text: string): TemplateResult | null {
  const split = splitOrdersName(text);
  if (!split) {
    return null;
  }
  return html`<span class="chip-items orders"
    ><span class="chip-orders">${split[0]}</span><span class="chip-more">${split[1]}</span></span
  >`;
}

/**
 * The items line; with a tag, as of another row that reads the same, the
 * items take the ellipsis and the tag stays (#49).
 */
function renderItems(
  text: string,
  classes: { unknown: boolean; possibly: boolean },
  tag: string | null,
): TemplateResult {
  if (!tag) {
    return html`<span class=${classMap({ "chip-items": true, ...classes })}>${text}</span>`;
  }
  return html`<span class=${classMap({ "chip-items": true, orders: true, ...classes })}
    ><span class="chip-orders">${text}</span><span class="chip-more" data-tag>· ${tag}</span></span
  >`;
}

/** A hold line's head this long takes a wider column to show names too. */
const LONG_HOLD = 24;

/**
 * What a box may hold (#46): the names take the ellipsis and the "+N"
 * stays; in a narrow column only how many, "May hold 7 orders". Once the
 * box came, orders not confirmed read muted, never as delivered.
 */
function renderHold(full: string, short: string, unconfirmed: boolean): TemplateResult {
  const split = splitOrdersName(full);
  return html`<span
    class=${classMap({ "chip-hold": true, unconfirmed, long: short.length > LONG_HOLD })}
    data-may-hold
    ><span class="may-full"
      >${split
        ? html`<span class="chip-orders">${split[0]}</span><span class="chip-more">${split[1]}</span>`
        : html`<span class="chip-orders">${full}</span>`}</span
    ><span class="may-short">${short}</span></span
  >`;
}

/**
 * A parcel coloured by its status, on three lines: the seller; the carrier,
 * window and PIN; the items. Above them, why it needs attention, when it
 * does ("Late · expected Tue 14"). Then the "AI" badge, a lock when private, a hint
 * when only the details hold a PIN and the auto-merge and inferred-delivery
 * notes, and the note of a package the shop shipped without a tracking
 * number. Packages of one shipment show as one
 * box with their count and a note per package. A box that may hold orders
 * riding along says so, "May hold 3 orders: Cabo; Capa; +1", instead of
 * items it doesn't know, else under them (#46), with ", out for delivery"
 * while one of them is and the box isn't yet. Tapping it opens the details
 * (of the box's first package); restricted parcels (another user's private
 * ones) aren't interactive.
 */
export function renderChip(first: Parcel, options: ChipOptions): TemplateResult {
  const { locale } = options;
  const placement = options.placement ?? null;
  const members = options.members && options.members.length > 1 ? options.members : [first];
  const inBox = members.length > 1;
  const box = boxParcel(first, members);
  const riders = box.restricted ? [] : (options.riders ?? []);
  const { state } = ridersState(box, riders);
  // One status for a box on every card (#46 review 3).
  const parcel: Parcel = liftsBox(box, riders) ? { ...box, status: "out_for_delivery" } : box;
  const title = parcelTitle(parcel);
  const pin = chipPin(parcel);
  const items = itemsSummary(parcel);
  const tag = parcel.restricted ? null : (options.tag ?? null);
  // Under what the box carries, the others it may hold are "more".
  const hold = { box, more: items !== null };
  const holds = mayHoldLine(riders, hold);
  const possibly =
    items === null && holds === null && !parcel.restricted ? (options.possibly ?? null) : null;
  // A box's "+N" other orders stays when its line is cut (#48).
  const orders = items !== null && parcel.carried_orders > 1 ? renderOrders(items) : null;
  const description = describeParcel(parcel, {
    locale,
    placement,
    count: members.length,
    continuesBefore: options.continuesBefore,
    continuesAfter: options.continuesAfter,
    possibly,
    mayHold: mayHoldLine(riders, { ...hold, spoken: true }),
    tag,
  });
  const mayHold = holds
    ? renderHold(
        holds,
        mayHoldLine(riders, { ...hold, short: true }) ?? holds,
        state === "unconfirmed",
      )
    : null;
  const meta = chipMeta(parcel, {
    locale,
    placement,
    count: members.length,
    showStatus: options.showStatus,
    showRange: options.showRange,
    showEstimate: options.showEstimate,
  });
  const flag = attentionText(parcel, placement, locale);
  const classes = {
    chip: true,
    late: placement?.kind === "late",
    attention: flag !== null,
    "cont-before": options.continuesBefore === true,
    "cont-after": options.continuesAfter === true,
    returned: parcel.status === "returned",
  };
  const style = { ...options.position, "--chip-color": statusColor(shownStatus(parcel)) };
  // The visible parts; the accessible name is the full description instead.
  const row = html`<span class="chip-row" aria-hidden=${parcel.restricted ? "true" : nothing}>
    ${options.continuesBefore ? html`<span class="cont">‹</span>` : nothing}
    ${options.statusIcon
      ? html`<ha-icon class="status-icon" icon=${statusIcon(shownStatus(parcel))} aria-hidden="true"></ha-icon>`
      : parcel.status === "delivered"
        ? html`<span class="check">✓</span>`
        : nothing}
    <span class="chip-text">
      ${flag ? html`<span class="chip-flag">${flag}</span>` : nothing}
      <span class=${classMap({ "chip-title": true, unknown: !parcel.restricted && sellerName(parcel) === null })}
        >${sellerLine(parcel)}</span
      >
      <span class="chip-line">
        <span class="chip-meta">${meta || BLANK}</span>
        ${pin ? html`<span class="chip-pin">${pin}</span>` : nothing}
      </span>
      ${orders ??
      (items === null && mayHold
        ? mayHold
        : renderItems(
            items ?? possibly ?? (parcel.restricted ? BLANK : STRINGS.itemsNotKnown),
            {
              unknown: items === null && possibly === null && !parcel.restricted,
              possibly: possibly !== null,
            },
            tag,
          ))}
      ${items !== null && mayHold ? mayHold : nothing}
    </span>
    ${(parcel.ai || parcel.ai_filled) && !parcel.restricted
      ? html`<span class="badge ai">${STRINGS.aiBadge}</span>`
      : nothing}
    ${parcel.has_code && !pin && !parcel.restricted
      ? html`<ha-icon class="lock" icon="mdi:dialpad" title=${STRINGS.hasCode}></ha-icon>`
      : nothing}
    ${parcel.private || parcel.restricted
      ? html`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`
      : nothing}
    ${options.continuesAfter ? html`<span class="cont">›</span>` : nothing}
  </span>`;

  if (parcel.restricted) {
    return html`<div class=${classMap(classes)} style=${styleMap(style)}>
      <div class="chip-main" title=${description}>
        <span class="sr-only">${description}</span>
        ${row}
      </div>
    </div>`;
  }
  return html`<div
    class=${classMap(classes)}
    style=${styleMap(style)}
    data-parcel-id=${parcel.id}
    data-parcels=${members.map((member) => member.id).join(" ")}
    data-riders=${riders.length ? riders.map((rider) => rider.id).join(" ") : nothing}
  >
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${description}
      title=${description}
      @click=${(event: MouseEvent) => options.onOpen(first, event.currentTarget as HTMLElement)}
    >
      ${row}
    </button>
    ${members.map((member) => {
      const subject = noteSubject(member, title, inBox);
      return html`${member.auto_merged ? renderMergeNote(member, subject, options) : nothing}${member.inferred
        ? renderInferredNote(member, subject, options)
        : nothing}${member.awaiting_number && !member.restricted
          ? renderAwaitingNote(member, subject, options)
          : nothing}`;
    })}
  </div>`;
}

export interface ReturnChipOptions {
  locale: LocaleOptions;
  /** Today in the home's time zone, "YYYY-MM-DD": a pickup day before it is over. */
  today: string;
  /** Extra inline styles, e.g. the position in the week grid. */
  position?: Readonly<Record<string, string>>;
  onOpen: (ret: CustomerReturn, opener: HTMLElement) => void;
}

/** Selector of the main button of a return's chip. */
export function returnChipSelector(returnId: string): string {
  return `.chip[data-return-id="${CSS.escape(returnId)}"] button.chip-main`;
}

/**
 * A customer return on its pickup day, in the returns colour with a
 * parcel-going-out icon: the shop; how far it is ("Return pickup", "Return
 * picked up"…) and the carrier; the items. A lock when private. Tapping it
 * opens the return's details; someone else's private return isn't
 * interactive.
 */
export function renderReturnChip(ret: CustomerReturn, options: ReturnChipOptions): TemplateResult {
  const description = describeReturn(ret, options.locale, options.today);
  const items = itemsSummary(ret);
  const classes = { chip: true, return: true, done: isReturnDone(ret, options.today) };
  const style = { ...options.position, "--chip-color": RETURN_COLOR };
  const row = html`<span class="chip-row" aria-hidden=${ret.restricted ? "true" : nothing}>
    <ha-icon class="ret-icon" icon=${RETURN_ICON}></ha-icon>
    <span class="chip-text">
      <span class="chip-title">${returnTitle(ret)}</span>
      <span class="chip-line">
        <span class="chip-meta">${returnStateLine(ret, options.today)}</span>
      </span>
      <span class="chip-items">${items ?? BLANK}</span>
    </span>
    ${ret.private || ret.restricted ? html`<ha-icon class="lock" icon="mdi:lock"></ha-icon>` : nothing}
  </span>`;

  if (ret.restricted) {
    return html`<div class=${classMap(classes)} style=${styleMap(style)}>
      <div class="chip-main" title=${description}>
        <span class="sr-only">${description}</span>
        ${row}
      </div>
    </div>`;
  }
  return html`<div class=${classMap(classes)} style=${styleMap(style)} data-return-id=${ret.id}>
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${description}
      title=${description}
      @click=${(event: MouseEvent) => options.onOpen(ret, event.currentTarget as HTMLElement)}
    >
      ${row}
    </button>
  </div>`;
}
