/** parcels-week-card: a Monday to Sunday calendar of parcel deliveries. */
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
import { styleMap } from "lit/directives/style-map.js";
import "./add-dialog.ts";
import type { ParcelsAddDialog } from "./add-dialog.ts";
import "./export-dialog.ts";
import type { ParcelsExportDialog } from "./export-dialog.ts";
import "./feed-dialog.ts";
import type { ParcelsFeedDialog } from "./feed-dialog.ts";
import "./search-dialog.ts";
import type { ParcelsSearchDialog } from "./search-dialog.ts";
import "./stats-dialog.ts";
import type { ParcelsStatsDialog } from "./stats-dialog.ts";
import { attentionAfter, attentionCount } from "./attention.ts";
import { ParcelsChipCard } from "./base-card.ts";
import { renderChip, renderReturnChip } from "./chip.ts";
import { cardTitle, weekCardConfig, type WeekCardConfig } from "./config.ts";
import { addDays, diffDays, startOfWeek } from "./dates.ts";
import { FILTER_HINTS, FILTER_LABELS, PARCEL_FILTERS, type ParcelFilter } from "./filter.ts";
import { RANGE_FORMAT, formatDate, formatDateRange } from "./format.ts";
import { parcelTitle } from "./labels.ts";
import {
  isLateItem,
  itemKey,
  layoutWeek,
  notMineInWeek,
  type LayoutItem,
  type WeekItem,
  type WeekLayout,
} from "./placement.ts";
import { defineElement, registerCard } from "./register.ts";
import { reviewCount, showReview } from "./review-state.ts";
import { ridingDay } from "./riders.ts";
import { STRINGS, fmt } from "./strings.ts";
import { baseStyles, chipStyles } from "./styles.ts";
import { twinTags } from "./twins.ts";
import type { Snapshot } from "./types.ts";

/** Below this card width the days are stacked; back side by side from WIDE_FROM. */
const NARROW_BELOW = 600;
const WIDE_FROM = 616;

const DAY_SHORT: Intl.DateTimeFormatOptions = { weekday: "short" };
const DAY_NUMBER: Intl.DateTimeFormatOptions = { day: "numeric" };
const DAY_LONG: Intl.DateTimeFormatOptions = { weekday: "long", day: "numeric", month: "long" };
const DAY_STACKED: Intl.DateTimeFormatOptions = { weekday: "long", day: "numeric", month: "short" };

export class ParcelsWeekCard extends ParcelsChipCard {
  static override properties: PropertyDeclarations = {
    _config: { state: true },
    _weekOffset: { state: true },
    _narrow: { state: true },
    _refreshing: { state: true },
  };

  static override styles: CSSResultGroup = [
    baseStyles,
    chipStyles,
    css`
      .heading {
        flex: 1 1 12rem;
        min-width: 0;
      }
      .range {
        margin: 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .title + .range {
        margin-top: 2px;
      }
      .attention {
        margin: 2px 0 0;
        font-size: 0.875rem;
        color: var(--primary-text-color, #212121);
      }
      .attention .link-btn {
        color: inherit;
      }
      .attention .link-btn:first-child {
        margin-inline-start: -4px;
      }
      .attention .attention-link,
      .day.late-group .day-label {
        /* As the chips' "Late" line: at least 4.5:1, light and dark. */
        color: color-mix(in srgb, var(--error-color, #db4437) 40%, var(--primary-text-color, #212121));
      }
      .controls {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 4px 8px;
      }
      .nav {
        display: flex;
        align-items: center;
        gap: 2px;
      }
      .spin {
        animation: spin 1s linear infinite;
      }
      @keyframes spin {
        to {
          transform: rotate(360deg);
        }
      }
      @media (prefers-reduced-motion: reduce) {
        .spin {
          animation: none;
        }
      }

      .grid {
        display: grid;
        row-gap: 6px;
        padding: 4px 12px 16px;
      }
      .day-bg {
        grid-row: 1 / -1;
        border-inline-start: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .day-bg:first-child {
        border-inline-start-color: transparent;
      }
      .day-bg.today {
        border-radius: 8px;
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
      }
      .day-head {
        grid-row: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 2px;
        min-width: 0;
        padding: 6px 0 2px;
        font-size: 0.75rem;
        color: var(--secondary-text-color, #727272);
      }
      .day-head .dow {
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .day-head .dom {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 28px;
        height: 28px;
        border-radius: 14px;
        color: var(--primary-text-color, #212121);
        font-size: 0.9375rem;
        font-weight: 500;
      }
      .day-head.today .dow {
        color: var(--primary-color, #03a9f4);
        font-weight: 600;
      }
      .day-head.today .dom {
        background: var(--primary-color, #03a9f4);
        color: var(--text-primary-color, #fff);
      }
      .grid .chip {
        align-self: start;
        margin: 0 3px;
      }
      .grid .chip.cont-before {
        margin-inline-start: 0;
      }
      .grid .chip.cont-after {
        margin-inline-end: 0;
      }
      .week-empty {
        grid-column: 1 / -1;
        grid-row: 2;
        margin: 0;
        padding: 16px 0;
        color: var(--secondary-text-color, #727272);
        text-align: center;
      }
      .week-empty.stacked {
        padding: 8px 16px;
      }
      .later {
        margin: 0;
        padding: 4px 16px 12px;
        font-size: 0.875rem;
      }
      .filters {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        padding: 0 16px 8px;
      }

      .days {
        display: flex;
        flex-direction: column;
        gap: 2px;
        margin: 0;
        padding: 4px 12px 16px;
        list-style: none;
      }
      .day {
        display: flex;
        flex-direction: column;
        gap: 6px;
        padding: 8px;
        border-radius: 8px;
      }
      .day.compact {
        flex-direction: row;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 8px;
        padding: 4px 8px;
      }
      .day.today {
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
      }
      .day-label {
        display: flex;
        align-items: center;
        gap: 6px;
        margin: 0;
        font-size: 0.875rem;
        font-weight: 500;
      }
      .day.compact .day-label {
        font-weight: 400;
        color: var(--secondary-text-color, #727272);
      }
      .day.compact .muted {
        font-size: 0.8125rem;
      }
      .day.today .day-label {
        color: var(--primary-color, #03a9f4);
      }
      .day-chips {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
    `,
  ];

  declare private _config: WeekCardConfig;
  /** Weeks before (negative) or after the current one. */
  declare private _weekOffset: number;
  /** The days are stacked because the card is narrow. */
  declare private _narrow: boolean;
  declare private _refreshing: boolean;

  private _resizeObserver: ResizeObserver | null = null;
  private _resizeFrame = 0;
  private _layoutCache: {
    snapshot: Snapshot;
    monday: string;
    showArchived: boolean;
    filter: ParcelFilter;
    layout: WeekLayout;
    /** What tells rows that read the same apart (#49). */
    tags: Map<string, string>;
  } | null = null;
  private _attentionCache: { snapshot: Snapshot; count: number } | null = null;

  constructor() {
    super();
    this._config = weekCardConfig({});
    this._weekOffset = 0;
    this._narrow = false;
    this._refreshing = false;
  }

  static getStubConfig(): Record<string, unknown> {
    return {};
  }

  setConfig(config: unknown): void {
    this._config = weekCardConfig(config);
  }

  getCardSize(): number {
    const layout = this._layout();
    if (!layout) {
      return 4;
    }
    if (this._narrow) {
      const chips = layout.perDay.reduce((total, items) => total + items.length, 0);
      const lateGroup = layout.items.some(isLateItem) ? 1 : 0;
      return 2 + 7 + lateGroup + chips;
    }
    return 3 + Math.max(1, layout.lanes);
  }

  getGridOptions(): Record<string, unknown> {
    return { columns: "full", rows: "auto", min_columns: 6 };
  }

  override connectedCallback(): void {
    super.connectedCallback();
    if (typeof ResizeObserver !== "undefined") {
      this._resizeObserver ??= new ResizeObserver((entries) => {
        const width = entries[entries.length - 1]?.contentRect.width ?? 0;
        // Not in the observer callback, to avoid "ResizeObserver loop" errors.
        cancelAnimationFrame(this._resizeFrame);
        this._resizeFrame = requestAnimationFrame(() => this._measure(width));
      });
      this._resizeObserver.observe(this);
    }
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this._resizeObserver?.disconnect();
    cancelAnimationFrame(this._resizeFrame);
  }

  protected override firstUpdated(changed: PropertyValues): void {
    super.firstUpdated(changed);
    this._measure(this.getBoundingClientRect().width);
  }

  protected override focusFallback(): HTMLElement | null {
    return this.renderRoot.querySelector<HTMLElement>("[data-focus-fallback]");
  }

  private _measure(width: number): void {
    if (width <= 0) {
      return;
    }
    if (width < NARROW_BELOW) {
      this._narrow = true;
    } else if (width >= WIDE_FROM) {
      this._narrow = false;
    }
  }

  private _monday(snapshot: Snapshot): string {
    return addDays(startOfWeek(snapshot.settings.today), 7 * this._weekOffset);
  }

  private _layout(): WeekLayout | null {
    const snapshot = this.snapshot;
    if (!snapshot) {
      return null;
    }
    const monday = this._monday(snapshot);
    const showArchived = this._config.show_archived;
    const filter = this._filter;
    const cache = this._layoutCache;
    if (
      cache &&
      cache.snapshot === snapshot &&
      cache.monday === monday &&
      cache.showArchived === showArchived &&
      cache.filter === filter
    ) {
      return cache.layout;
    }
    const layout = layoutWeek(
      this.filterParcels(snapshot, snapshot.parcels),
      monday,
      { today: snapshot.settings.today, timeZone: snapshot.settings.time_zone },
      { showArchived },
      this.filterReturns(snapshot, snapshot.returns),
    );
    const tags = twinTags(
      layout.items.flatMap((item) =>
        item.type === "parcel" ? [{ parcel: item.parcel, members: item.members }] : [],
      ),
    );
    this._layoutCache = { snapshot, monday, showArchived, filter, layout, tags };
    return layout;
  }

  protected override render(): TemplateResult {
    const snapshot = this.snapshot;
    const layout = this._layout();
    const title = cardTitle(this._config.title, STRINGS.defaultWeekTitle);
    const range = layout ? formatDateRange(layout.start, layout.end, this.locale, RANGE_FORMAT) : "";
    return html`<ha-card>
        <div class="header">
          <div class="heading">
            ${title ? html`<h2 class="title" tabindex="-1">${title}</h2>` : nothing}
            ${range ? html`<p class="range" aria-live="polite">${range}</p>` : nothing}
            ${snapshot ? this._renderAttention(snapshot) : nothing}
          </div>
          <div class="controls">
            <div class="nav" role="group" aria-label=${STRINGS.weekNavigation}>
              <button
                type="button"
                class="icon-btn"
                aria-label=${STRINGS.previousWeek}
                title=${STRINGS.previousWeek}
                @click=${this._previousWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-left" aria-hidden="true"></ha-icon>
              </button>
              <button type="button" class="btn" title=${STRINGS.goToToday} @click=${this._thisWeek}>
                ${STRINGS.today}
              </button>
              <button
                type="button"
                class="icon-btn"
                aria-label=${STRINGS.nextWeek}
                title=${STRINGS.nextWeek}
                @click=${this._nextWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-right" aria-hidden="true"></ha-icon>
              </button>
            </div>
            <button
              type="button"
              class="icon-btn"
              aria-label=${STRINGS.refresh}
              title=${STRINGS.refresh}
              aria-disabled=${this._refreshing ? "true" : "false"}
              @click=${this._refresh}
            >
              <ha-icon
                class=${this._refreshing ? "spin" : ""}
                icon="mdi:refresh"
                aria-hidden="true"
              ></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${STRINGS.searchParcels}
              title=${STRINGS.searchParcels}
              aria-haspopup="dialog"
              data-search
              @click=${this._openSearch}
            >
              <ha-icon icon="mdi:magnify" aria-hidden="true"></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${STRINGS.calendarFeed}
              title=${STRINGS.calendarFeed}
              aria-haspopup="dialog"
              data-calendar-feed
              @click=${this._openFeed}
            >
              <ha-icon icon="mdi:calendar-export" aria-hidden="true"></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${STRINGS.exportParcels}
              title=${STRINGS.exportParcels}
              aria-haspopup="dialog"
              data-export
              @click=${this._openExport}
            >
              <ha-icon icon="mdi:file-download-outline" aria-hidden="true"></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${STRINGS.statistics}
              title=${STRINGS.statistics}
              aria-haspopup="dialog"
              data-statistics
              @click=${this._openStatistics}
            >
              <ha-icon icon="mdi:chart-box-outline" aria-hidden="true"></ha-icon>
            </button>
            <button type="button" class="btn" data-focus-fallback @click=${this._openAdd}>
              <ha-icon icon="mdi:plus" aria-hidden="true"></ha-icon>${STRINGS.addParcel}
            </button>
          </div>
        </div>
        ${this._renderFilters()} ${this.renderBanners()}
        ${snapshot && layout
          ? html`${this._narrow
              ? this._renderStacked(snapshot, layout, range)
              : this._renderGrid(snapshot, layout, range)}${this._renderLater(
              snapshot,
              layout,
            )}${this._renderNotMine(snapshot, layout)}`
          : html`<div class="content">${this.renderLoading()}</div>`}
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}
      <parcels-add-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-add-dialog>
      <parcels-feed-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-feed-dialog>
      <parcels-search-dialog
        .parcels=${snapshot?.parcels ?? []}
        .locale=${this.locale}
        .timeZone=${snapshot?.settings.time_zone ?? "UTC"}
        .onOpen=${this.openDetails}
      ></parcels-search-dialog>
      <parcels-export-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-export-dialog>
      <parcels-stats-dialog
        .hass=${this.hass}
        .locale=${this.locale}
        @parcels-error=${this._onAddError}
      ></parcels-stats-dialog>`;
  }

  /**
   * "2 need attention · 1 to review" under the title, each a link; nothing
   * when there's neither. Anyone but an administrator reviews only possible
   * duplicates.
   */
  private _renderAttention(snapshot: Snapshot): TemplateResult | typeof nothing {
    const count = this._attentionCount(snapshot);
    const review = snapshot.settings.user_is_admin
      ? reviewCount(snapshot)
      : snapshot.merge_suggestions.length;
    if (count === 0 && review === 0) {
      return nothing;
    }
    const attentionLink = count
      ? html`<button
          type="button"
          class="link-btn attention-link"
          title=${STRINGS.attentionLabel}
          @click=${this._showAttention}
        >
          ${count === 1 ? STRINGS.attentionOne : fmt(STRINGS.attentionMany, { count })}
        </button>`
      : nothing;
    const reviewLink = review
      ? html`<button
          type="button"
          class="link-btn"
          title=${STRINGS.attentionReviewLabel}
          @click=${this._showReview}
        >
          ${review === 1 ? STRINGS.attentionReviewOne : fmt(STRINGS.attentionReview, { count: review })}
        </button>`
      : nothing;
    const separator = count && review ? html`<span aria-hidden="true"> · </span>` : nothing;
    return html`<p class="attention">${attentionLink}${separator}${reviewLink}</p>`;
  }

  /**
   * The parcels that need attention, whatever the filter shows, a shipment's
   * packages counting once.
   */
  private _attentionCount(snapshot: Snapshot): number {
    const cache = this._attentionCache;
    if (cache && cache.snapshot === snapshot) {
      return cache.count;
    }
    const context = { today: snapshot.settings.today, timeZone: snapshot.settings.time_zone };
    const count = attentionCount(snapshot.parcels, context);
    this._attentionCache = { snapshot, count };
    return count;
  }

  /**
   * Needs attention for every card on the page, back to this week, at the
   * first such parcel: the late ones are at the top of today.
   */
  private _showAttention(): void {
    this.setFilter("attention");
    this._thisWeek();
    this._focusAttention();
  }

  /** Once the week shows, focus moves to its first box that needs attention. */
  private _focusAttention(): void {
    void this.updateComplete.then(() => {
      const chip = this.renderRoot.querySelector<HTMLElement>(".chip.attention");
      chip?.scrollIntoView?.({ block: "nearest" });
      chip?.querySelector<HTMLElement>("button.chip-main")?.focus({ preventScroll: true });
    });
  }

  /**
   * Under Needs attention, "1 more in a later week", a link to the first such
   * week, where focus moves to its first box that needs attention: the link
   * may go with the week it leaves. The count under the title counts every
   * week.
   */
  private _renderLater(snapshot: Snapshot, layout: WeekLayout): TemplateResult | typeof nothing {
    if (this._filter !== "attention") {
      return nothing;
    }
    const context = { today: snapshot.settings.today, timeZone: snapshot.settings.time_zone };
    const later = attentionAfter(snapshot.parcels, layout.end, context);
    if (!later) {
      return nothing;
    }
    const { count, first } = later;
    const offset = diffDays(startOfWeek(snapshot.settings.today), startOfWeek(first)) / 7;
    return html`<p class="later">
      <button
        type="button"
        class="link-btn"
        title=${STRINGS.attentionLaterLabel}
        @click=${() => this._showWeek(offset)}
      >
        ${count === 1 ? STRINGS.attentionLaterOne : fmt(STRINGS.attentionLater, { count })}
      </button>
    </p>`;
  }

  /**
   * "Not for this home: Shop A · Shop B", whatever the filter or
   * `show_archived`: the parcels archived with a notification's Not mine
   * button leave the week's days, and each name opens its parcel's details,
   * where Undo brings it back (see notMineInWeek).
   */
  private _renderNotMine(snapshot: Snapshot, layout: WeekLayout): TemplateResult | typeof nothing {
    const context = { today: snapshot.settings.today, timeZone: snapshot.settings.time_zone };
    const parcels = notMineInWeek(snapshot.parcels, layout.start, context);
    if (!parcels.length) {
      return nothing;
    }
    // Keyed, so a name brought back leaves with its button: focus then goes
    // to the parcel's box, never to another name.
    return html`<p class="later not-mine">
      ${STRINGS.notMineLine}
      ${repeat(
        parcels,
        (parcel) => parcel.id,
        (parcel, index) => {
          const title = parcelTitle(parcel);
          return html`${index ? html`<span aria-hidden="true"> · </span>` : nothing}<button
              type="button"
              class="link-btn"
              title=${STRINGS.notMineOpenTitle}
              aria-label=${fmt(STRINGS.notMineOpenLabel, { title })}
              data-not-mine=${parcel.id}
              @click=${(event: Event) => this.openDetails(parcel, event.currentTarget as HTMLElement)}
            >
              ${title}
            </button>`;
        },
      )}
    </p>`;
  }

  private _showWeek(offset: number): void {
    this._weekOffset = offset;
    this._focusAttention();
  }

  /** Asks the page's review card to show Needs review; says so when the page has none. */
  private _showReview(): void {
    if (!showReview()) {
      this.showActionError(STRINGS.reviewCardMissing);
    }
  }

  private _renderGrid(snapshot: Snapshot, layout: WeekLayout, range: string): TemplateResult {
    const locale = this.locale;
    const today = snapshot.settings.today;
    const empty = layout.items.length === 0;
    const columns = layout.busy
      .map((busy) => (busy || empty ? "minmax(0, 1fr)" : "minmax(0, 0.6fr)"))
      .join(" ");
    const gridStyle = {
      "grid-template-columns": columns,
      "grid-template-rows": `auto repeat(${Math.max(1, layout.lanes)}, auto)`,
    };
    return html`<div
      class="grid"
      role="group"
      aria-label=${fmt(STRINGS.weekOf, { range })}
      style=${styleMap(gridStyle)}
    >
      ${layout.days.map(
        (day, column) =>
          html`<div
            class="day-bg ${day === today ? "today" : ""}"
            style=${styleMap({ "grid-column": String(column + 1) })}
            aria-hidden="true"
          ></div>`,
      )}
      ${layout.days.map(
        (day, column) =>
          html`<div
            class="day-head ${day === today ? "today" : ""}"
            style=${styleMap({ "grid-column": String(column + 1) })}
            aria-current=${day === today ? "date" : nothing}
          >
            <span class="dow" aria-hidden="true">${formatDate(day, locale, DAY_SHORT)}</span>
            <span class="dom" aria-hidden="true">${formatDate(day, locale, DAY_NUMBER)}</span>
            <span class="sr-only">${formatDate(day, locale, DAY_LONG)}</span>
          </div>`,
      )}
      ${empty ? html`<p class="week-empty">${this._emptyText()}</p>` : nothing}
      ${repeat(
        layout.items,
        itemKey,
        (item) => this._chip(item, false, {
          "grid-column": `${item.startCol + 1} / ${item.endCol + 2}`,
          "grid-row": String(item.lane + 2),
        }),
      )}
    </div>`;
  }

  private _renderStacked(snapshot: Snapshot, layout: WeekLayout, range: string): TemplateResult {
    const locale = this.locale;
    const today = snapshot.settings.today;
    const filteredOut = this._filter !== "all" && layout.items.length === 0;
    return html`${filteredOut ? html`<p class="week-empty stacked">${this._emptyText()}</p>` : nothing}
      <ol class="days" aria-label=${fmt(STRINGS.weekOf, { range })}>
      ${layout.days.map((day, column) => {
        const all = layout.perDay[column] ?? [];
        // Late parcels, carried into today, come first in a group of their own.
        const late = all.filter(isLateItem);
        const items = late.length ? all.filter((item) => !isLateItem(item)) : all;
        const isToday = day === today;
        return html`${late.length ? this._renderLateGroup(late, column, day) : nothing}<li
          class="day ${items.length ? "" : "compact"} ${isToday ? "today" : ""}"
          aria-current=${isToday ? "date" : nothing}
        >
          <p class="day-label">
            ${formatDate(day, locale, DAY_STACKED)}${isToday
              ? html`<span class="badge info">${STRINGS.todayTag}</span>`
              : nothing}
          </p>
          ${items.length
            ? html`<ul class="day-chips">
                ${repeat(
                  items,
                  itemKey,
                  (item) => html`<li>${this._chip(item, true, undefined, column, day)}</li>`,
                )}
              </ul>`
            : html`<span class="muted">${STRINGS.noDeliveriesThisDay}</span>`}
        </li>`;
      })}
    </ol>`;
  }

  /** The narrow card's "Late" group, just before today. */
  private _renderLateGroup(late: readonly WeekItem[], column: number, day: string): TemplateResult {
    return html`<li class="day late-group">
      <p class="day-label">${STRINGS.lateGroup}</p>
      <ul class="day-chips">
        ${repeat(
          late,
          itemKey,
          (item) => html`<li>${this._chip(item, true, undefined, column, day)}</li>`,
        )}
      </ul>
    </li>`;
  }

  /**
   * A chip in the grid (one per parcel or shipment box, spanning its days) or
   * in a stacked day (one per day; the continuation marks only on its first and
   * last day, the orders it may hold only on their `day`). A customer return
   * is a chip on its pickup day.
   */
  private _chip(
    item: LayoutItem,
    stacked: boolean,
    position?: Record<string, string>,
    column?: number,
    day?: string,
  ): TemplateResult {
    if (item.type === "return") {
      return renderReturnChip(item.ret, {
        locale: this.locale,
        today: this.snapshot?.settings.today ?? "",
        position,
        onOpen: this.openReturn,
      });
    }
    const continuesBefore = item.continuesBefore && (!stacked || column === item.startCol);
    const continuesAfter = item.continuesAfter && (!stacked || column === item.endCol);
    const settings = this.snapshot?.settings;
    // A box over several days says what it may hold on their day only (#46 review 3).
    const riders =
      day === undefined || !settings
        ? item.riders
        : item.riders.filter((rider) => ridingDay(rider, settings.today, settings.time_zone) === day);
    return renderChip(item.parcel, {
      locale: this.locale,
      placement: item.placement,
      continuesBefore,
      continuesAfter,
      showRange: stacked,
      members: item.members,
      riders,
      // Nor, on its other days, "Possibly" with the orders that ride along (#49 review 5).
      possibly: item.riders.length ? null : this.possiblyFor(item.members),
      tag: this._layoutCache?.tags.get(item.parcel.id) ?? null,
      busy: item.members.some((member) => this._busyParcels.has(member.id)),
      position,
      onOpen: this.openDetails,
      onUndoMerge: this.undoMerge,
      onKeepMerge: this.keepMerge,
      onUndoInferred: this.undoInferred,
      onKeepInferred: this.keepInferred,
      onAddNumber: this.addNumber,
    });
  }

  /** All, Active, Recent, Needs attention or Completed; the choice is kept on this device. */
  private _renderFilters(): TemplateResult {
    return html`<div class="filters" role="group" aria-label=${STRINGS.filterLabel}>
      ${PARCEL_FILTERS.map(
        (filter) =>
          html`<button
            type="button"
            class="filter-btn"
            aria-pressed=${this._filter === filter ? "true" : "false"}
            title=${FILTER_HINTS[filter] ?? nothing}
            @click=${() => this.setFilter(filter)}
          >
            ${FILTER_LABELS[filter]}
          </button>`,
      )}
    </div>`;
  }

  private _emptyText(): string {
    return this._filter === "all" ? STRINGS.noDeliveriesThisWeek : STRINGS.filterEmptyWeek;
  }

  private _previousWeek(): void {
    this._weekOffset -= 1;
  }

  private _nextWeek(): void {
    this._weekOffset += 1;
  }

  private _thisWeek(): void {
    this._weekOffset = 0;
  }

  private async _refresh(): Promise<void> {
    if (this._refreshing) {
      return;
    }
    this._refreshing = true;
    try {
      await this.callService("refresh", {}, STRINGS.refreshFailed);
    } finally {
      this._refreshing = false;
    }
  }

  private _openAdd(event: MouseEvent): void {
    const button = event.currentTarget as HTMLElement;
    const dialog = this.renderRoot.querySelector<ParcelsAddDialog>("parcels-add-dialog");
    void dialog?.open(() => {
      if (button.isConnected) {
        button.focus();
      }
    });
  }

  private _openFeed(event: MouseEvent): void {
    const button = event.currentTarget as HTMLElement;
    const dialog = this.renderRoot.querySelector<ParcelsFeedDialog>("parcels-feed-dialog");
    void dialog?.open(() => {
      if (button.isConnected) {
        button.focus();
      }
    });
  }

  private _openSearch(event: MouseEvent): void {
    const button = event.currentTarget as HTMLElement;
    const dialog = this.renderRoot.querySelector<ParcelsSearchDialog>("parcels-search-dialog");
    void dialog?.open(() => {
      if (button.isConnected) {
        button.focus();
      }
    });
  }

  private _openExport(event: MouseEvent): void {
    const button = event.currentTarget as HTMLElement;
    const dialog = this.renderRoot.querySelector<ParcelsExportDialog>("parcels-export-dialog");
    void dialog?.open(() => {
      if (button.isConnected) {
        button.focus();
      }
    });
  }

  private _openStatistics(event: MouseEvent): void {
    const button = event.currentTarget as HTMLElement;
    const dialog = this.renderRoot.querySelector<ParcelsStatsDialog>("parcels-stats-dialog");
    void dialog?.open(() => {
      if (button.isConnected) {
        button.focus();
      }
    });
  }

  /** An add or a calendar link that failed after its dialog was closed. */
  private _onAddError(event: CustomEvent<string>): void {
    this.showActionError(event.detail);
  }
}

defineElement("parcels-week-card", ParcelsWeekCard);
registerCard("parcels-week-card", STRINGS.weekCardName, STRINGS.weekCardDescription);

declare global {
  interface HTMLElementTagNameMap {
    "parcels-week-card": ParcelsWeekCard;
  }
}
