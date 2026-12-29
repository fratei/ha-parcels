/**
 * parcels-today-card: today's deliveries and pickups, as the week card shows
 * them today, and the next delivery after today. A small card for the main
 * dashboard or a wall tablet: it can show one person's parcels, and hides
 * while there's nothing today and nothing next.
 */
import {
  css,
  html,
  nothing,
  type CSSResultGroup,
  type PropertyDeclarations,
  type PropertyValues,
  type TemplateResult,
} from "lit";
import { repeat } from "lit/directives/repeat.js";
import { ParcelsChipCard } from "./base-card.ts";
import { renderChip, renderReturnChip } from "./chip.ts";
import { cardTitle, todayCardConfig, type TodayCardConfig } from "./config.ts";
import { formatDate, formatDateRange, formatWindow } from "./format.ts";
import { parcelTitle } from "./labels.ts";
import { defineElement, registerCard } from "./register.ts";
import { STRINGS, fmt } from "./strings.ts";
import { baseStyles, chipStyles, plainStyles } from "./styles.ts";
import { isEmptyView, isTomorrow, todayView, type NextDelivery, type TodayView } from "./today.ts";
import { twinTags } from "./twins.ts";
import type { Snapshot } from "./types.ts";

/** Asks Home Assistant's card wrapper to look at `hidden` again. */
export const VISIBILITY_EVENT = "card-visibility-changed";

export class ParcelsTodayCard extends ParcelsChipCard {
  static override properties: PropertyDeclarations = {
    _config: { state: true },
    preview: { type: Boolean },
    editMode: { type: Boolean },
  };

  static override styles: CSSResultGroup = [
    baseStyles,
    chipStyles,
    plainStyles,
    css`
      .list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .content:focus {
        outline: none;
      }
      .next {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 4px;
        margin: 10px 0 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .list + .next,
      .empty + .next {
        padding-top: 8px;
        border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .next-label {
        font-weight: 500;
        color: var(--primary-text-color, #212121);
      }
      .next-title {
        font-size: inherit;
      }
      .note {
        margin: 8px 0 0;
        font-size: 0.8125rem;
        font-style: italic;
        color: var(--secondary-text-color, #727272);
      }
      :host([appearance="plain"]) .list + .next,
      :host([appearance="plain"]) .empty + .next {
        padding-top: 0;
        border-top: none;
      }
      :host([appearance="plain"]) .next .link-btn {
        padding: 0;
        color: var(--primary-text-color, #212121);
        text-align: start;
        text-decoration: none;
      }
      :host([appearance="plain"]) .next .link-btn:hover,
      :host([appearance="plain"]) .next .link-btn:focus-visible {
        text-decoration: underline;
      }
    `,
  ];

  /**
   * Home Assistant takes a hidden card out of the page unless it asks to stay;
   * this one stays, so that it hears of new parcels and shows again.
   */
  readonly connectedWhileHidden = true;

  /** Set by Home Assistant while the card is shown in the card editor. */
  declare preview: boolean;
  /** Set by Home Assistant while the dashboard is being edited. */
  declare editMode: boolean;
  declare private _config: TodayCardConfig;

  private _viewCache: {
    snapshot: Snapshot;
    person: string | null;
    view: TodayView;
  } | null = null;

  constructor() {
    super();
    this._config = todayCardConfig({});
    this.preview = false;
    this.editMode = false;
  }

  static getStubConfig(): Record<string, unknown> {
    return {};
  }

  setConfig(config: unknown): void {
    this._config = todayCardConfig(config);
    this.setAppearance(this._config.appearance);
  }

  getCardSize(): number {
    if (this._shouldHide()) {
      return 0;
    }
    const view = this._view();
    return view
      ? 1 + Math.max(1, view.boxes.length + view.returns.length) + (view.next ? 1 : 0)
      : 2;
  }

  /** The section's whole width: half of it is too narrow on a phone. */
  getGridOptions(): Record<string, unknown> {
    return { columns: 12, rows: "auto", min_columns: 3 };
  }

  /** What the card shows, of the configured person. */
  protected _view(): TodayView | null {
    const snapshot = this.snapshot;
    if (!snapshot) {
      return null;
    }
    const person = this._config.person;
    const cache = this._viewCache;
    if (cache?.snapshot === snapshot && cache.person === person) {
      return cache.view;
    }
    const view = todayView(snapshot, person);
    this._viewCache = { snapshot, person, view };
    return view;
  }

  /**
   * Whether the card is shown to set it up rather than on a dashboard: in
   * the card editor, while the dashboard is edited, or anywhere outside a
   * dashboard's own slot (Home Assistant's hui-card), such as the card
   * picker, which says neither.
   */
  protected _settingUp(): boolean {
    if (this.preview || this.editMode) {
      return true;
    }
    const parent = this.parentNode as (ParentNode & { host?: Element }) | null;
    const slot = parent?.host ?? parent;
    return (slot as Element | null)?.localName !== "hui-card";
  }

  /**
   * Whether the card hides: with the option on, while there's nothing today
   * and nothing next, and before the parcels are known unless they couldn't
   * be. Only in a dashboard's slot, never while it's set up.
   */
  protected _shouldHide(): boolean {
    if (!this._config.hide_when_empty || this._settingUp()) {
      return false;
    }
    const view = this._view();
    if (view) {
      return isEmptyView(view);
    }
    return this._snapshots.error === null;
  }

  override connectedCallback(): void {
    super.connectedCallback();
    // Moved into a dashboard's slot, or out of it: hide or show again.
    this.requestUpdate();
  }

  protected override updated(changed: PropertyValues): void {
    super.updated(changed);
    this._syncHidden();
  }

  /** Hides or shows the card, and tells Home Assistant's wrapper when that changed. */
  protected _syncHidden(): void {
    const hide = this._shouldHide();
    if (this.hidden === hide) {
      return;
    }
    this.hidden = hide;
    this.dispatchEvent(
      new CustomEvent(VISIBILITY_EVENT, {
        bubbles: true,
        composed: true,
        detail: { value: !hide },
      }),
    );
  }

  protected override render(): TemplateResult | typeof nothing {
    if (this._shouldHide()) {
      return nothing;
    }
    const view = this._view();
    const title = cardTitle(this._config.title, STRINGS.defaultTodayTitle);
    return html`<ha-card>
        ${
          title
            ? html`<div class="header">
                <h2 class="title" tabindex="-1">${title}</h2>
              </div>`
            : nothing
        }
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${view ? this._renderView(view) : this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`;
  }

  protected _renderView(view: TodayView): TemplateResult {
    const snapshot = this.snapshot as Snapshot;
    const today = snapshot.settings.today;
    const locale = this.locale;
    const nothingToday = view.boxes.length === 0 && view.returns.length === 0;
    const editing = this._settingUp();
    const tags = twinTags(view.boxes);
    return html`${
      nothingToday
        ? html`<p class="empty">${STRINGS.todayNothing}</p>`
        : html`<ul class="list">
            ${repeat(
              view.boxes,
              (box) => box.parcel.id,
              ({ parcel, members, placement, riders }) =>
                html`<li>
                  ${renderChip(parcel, {
                    locale,
                    placement,
                    showStatus: true,
                    statusIcon: this._config.appearance === "plain",
                    members,
                    riders,
                    possibly: this.possiblyFor(members),
                    tag: tags.get(parcel.id) ?? null,
                    busy: members.some((member) => this._busyParcels.has(member.id)),
                    onOpen: this.openDetails,
                    onUndoMerge: this.undoMerge,
                    onKeepMerge: this.keepMerge,
                    onUndoInferred: this.undoInferred,
                    onKeepInferred: this.keepInferred,
                    onAddNumber: this.addNumber,
                  })}
                </li>`,
            )}
            ${repeat(
              view.returns,
              (ret) => ret.id,
              (ret) =>
                html`<li>${renderReturnChip(ret, { locale, today, onOpen: this.openReturn })}</li>`,
            )}
          </ul>`
    }
    ${view.next ? this._renderNext(view.next, today) : nothing}
    ${
      editing && this._config.hide_when_empty && isEmptyView(view)
        ? html`<p class="note">${STRINGS.todayHiddenNote}</p>`
        : nothing
    }`;
  }

  /** "Next Zalando · Tomorrow 09:00–12:00 +1 that day": the title opens its details. */
  protected _renderNext(next: NextDelivery, today: string): TemplateResult {
    const locale = this.locale;
    let when = next.from
      ? formatDateRange(next.from, next.day, locale)
      : isTomorrow(next.day, today)
        ? STRINGS.tomorrow
        : formatDate(next.day, locale);
    const window = formatWindow(next.windowStart, next.windowEnd, locale);
    if (window) {
      when = `${when} ${window}`;
    }
    if (next.attempt) {
      when = `${when} · ${STRINGS.nextAttempt}`;
    }
    const title = parcelTitle(next.parcel);
    const parcel = next.parcel;
    return html`<p class="next">
      <span class="next-label">${STRINGS.todayNext}</span>
      ${
        parcel.restricted
          ? html`<span class="next-title">${title}</span>`
          : html`<button
              type="button"
              class="link-btn next-title"
              aria-haspopup="dialog"
              data-next=${parcel.id}
              @click=${(event: MouseEvent) => this.openDetails(parcel, event.currentTarget as HTMLElement)}
            >
              ${title}
            </button>`
      }
      <span class="next-when">· ${when}</span>
      ${next.more ? html`<span class="next-more">${fmt(STRINGS.todayNextMore, { count: next.more })}</span>` : nothing}
    </p>`;
  }
}

defineElement("parcels-today-card", ParcelsTodayCard);
registerCard("parcels-today-card", STRINGS.todayCardName, STRINGS.todayCardDescription);

declare global {
  interface HTMLElementTagNameMap {
    "parcels-today-card": ParcelsTodayCard;
  }
}
