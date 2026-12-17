/**
 * The week card's Statistics: how the deliveries of the last 3 or 12 months
 * went, per carrier or per shop (parcels/statistics, the figures of
 * parcels.get_statistics). Counts always show; a percentage from 20 parcels
 * with a promise and the slowest from 30, approximate
 * (research-070-ai-stats-export.md, D). The same for every user: private
 * parcels are only counted.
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
import { callParcelsCommand } from "./api.ts";
import { ParcelsDialogBase, type ReturnFocus } from "./dialog-base.ts";
import { errorMessage } from "./errors.ts";
import { formatDate, localeOptions, type LocaleOptions } from "./format.ts";
import { defineElement } from "./register.ts";
import { STRINGS, fmt } from "./strings.ts";
import { baseStyles, dialogStyles } from "./styles.ts";

/** What the figures of a carrier, a shop or all of them say. */
export interface Figures {
  delivered: number;
  inferred: number;
  timed: number;
  typical_days: number | null;
  slowest_days: number | null;
  promised: number;
  on_time: number;
  early: number;
  late: number;
  on_time_percent: number | null;
  missed: number;
  pickups: number;
}

export interface StatisticsRow extends Figures {
  key: string;
  name: string | null;
}

export interface Statistics {
  from: string;
  to: string;
  months: number;
  private_not_counted: number;
  total: Figures;
  carriers: StatisticsRow[];
  shops: StatisticsRow[];
}

export type Group = "carriers" | "shops";
export type SortKey =
  | "name"
  | "delivered"
  | "typical"
  | "slowest"
  | "on_time"
  | "early"
  | "late"
  | "missed"
  | "pickups";
export interface Sort {
  key: SortKey;
  descending: boolean;
}

export const PERIODS = [3, 12] as const;
/** 31 working days or more. */
const MORE_THAN = 31;
const UNKNOWN = "unknown";
const MONTH_FORMAT: Intl.DateTimeFormatOptions = { month: "short", year: "numeric" };

function count(value: unknown): number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0 ? value : 0;
}

function maybe(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : null;
}

function normalizeFigures(value: unknown): Figures {
  const data = typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};
  return {
    delivered: count(data.delivered),
    inferred: count(data.inferred),
    timed: count(data.timed),
    typical_days: maybe(data.typical_days),
    slowest_days: maybe(data.slowest_days),
    promised: count(data.promised),
    on_time: count(data.on_time),
    early: count(data.early),
    late: count(data.late),
    on_time_percent: maybe(data.on_time_percent),
    missed: count(data.missed),
    pickups: count(data.pickups),
  };
}

function normalizeRows(value: unknown, keyName: string): StatisticsRow[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.flatMap((item: unknown) => {
    if (typeof item !== "object" || item === null) {
      return [];
    }
    const data = item as Record<string, unknown>;
    const key = data[keyName];
    if (typeof key !== "string" || key === "") {
      return [];
    }
    const name = typeof data.name === "string" && data.name !== "" ? data.name : null;
    return [{ key, name, ...normalizeFigures(data) }];
  });
}

/** The command's answer; null when it isn't one. */
export function normalizeStatistics(value: unknown): Statistics | null {
  if (typeof value !== "object" || value === null) {
    return null;
  }
  const data = value as Record<string, unknown>;
  if (typeof data.from !== "string" || typeof data.to !== "string") {
    return null;
  }
  return {
    from: data.from,
    to: data.to,
    months: count(data.months),
    private_not_counted: count(data.private_not_counted),
    total: normalizeFigures(data.total),
    carriers: normalizeRows(data.carriers, "carrier"),
    shops: normalizeRows(data.shops, "shop"),
  };
}

/** A row's name as shown: its own, or "Unknown carrier" or "Unknown shop". */
export function rowName(row: StatisticsRow, group: Group): string {
  if (row.name) {
    return row.name;
  }
  if (row.key === UNKNOWN) {
    return group === "carriers" ? STRINGS.statsUnknownCarrier : STRINGS.statsUnknownShop;
  }
  return row.key;
}

function sortValue(row: StatisticsRow, key: SortKey): number | null {
  switch (key) {
    case "typical":
      return row.typical_days;
    case "slowest":
      return row.slowest_days;
    case "on_time":
      // The share once there is a promise, so that 4 of 5 is above 1 of 3.
      return row.promised ? row.on_time / row.promised : null;
    case "name":
      return null;
    default:
      return row[key];
  }
}

/** The rows sorted by a column; rows without a value last, then by name. */
export function sortRows(rows: readonly StatisticsRow[], sort: Sort, group: Group): StatisticsRow[] {
  const byName = (a: StatisticsRow, b: StatisticsRow): number =>
    rowName(a, group).localeCompare(rowName(b, group), undefined, { sensitivity: "base" });
  return [...rows].sort((a, b) => {
    if (sort.key === "name") {
      return sort.descending ? byName(b, a) : byName(a, b);
    }
    const first = sortValue(a, sort.key);
    const second = sortValue(b, sort.key);
    if (first === null || second === null) {
      return first === second ? byName(a, b) : first === null ? 1 : -1;
    }
    if (first !== second) {
      return sort.descending ? second - first : first - second;
    }
    return byName(a, b);
  });
}

/** "1 day", "4 days", "over 30 days"; "—" without one. */
export function daysText(days: number | null): string {
  if (days === null) {
    return "—";
  }
  if (days >= MORE_THAN) {
    return STRINGS.statsDaysMore;
  }
  return days === 1 ? STRINGS.statsDay : fmt(STRINGS.statsDays, { count: days });
}

/** "4 of 5", with "80%" from 20 promised; "—" without a promise. */
export function onTimeText(figures: Figures): string {
  if (!figures.promised) {
    return "—";
  }
  const share = fmt(STRINGS.statsOnTimeOf, { count: figures.on_time, total: figures.promised });
  return figures.on_time_percent === null
    ? share
    : `${share} · ${fmt(STRINGS.statsPercent, { percent: figures.on_time_percent })}`;
}

const COLUMNS: readonly { key: SortKey; label: () => string }[] = [
  { key: "delivered", label: () => STRINGS.statsDelivered },
  { key: "typical", label: () => STRINGS.statsTypical },
  { key: "slowest", label: () => STRINGS.statsSlowest },
  { key: "on_time", label: () => STRINGS.statsOnTime },
  { key: "early", label: () => STRINGS.statsEarly },
  { key: "late", label: () => STRINGS.statsLate },
  { key: "missed", label: () => STRINGS.statsMissed },
  { key: "pickups", label: () => STRINGS.statsPickups },
];

function cells(figures: Figures): (string | number)[] {
  return [
    figures.delivered,
    daysText(figures.typical_days),
    figures.slowest_days === null
      ? "—"
      : fmt(STRINGS.statsApprox, { value: daysText(figures.slowest_days) }),
    onTimeText(figures),
    figures.promised ? figures.early : "—",
    figures.promised ? figures.late : "—",
    figures.missed,
    figures.pickups,
  ];
}

export class ParcelsStatsDialog extends ParcelsDialogBase {
  static override properties: PropertyDeclarations = {
    locale: { attribute: false },
    _months: { state: true },
    _group: { state: true },
    _sort: { state: true },
    _stats: { state: true },
    _overflows: { state: true },
  };

  static override styles: CSSResultGroup = [
    baseStyles,
    dialogStyles,
    css`
      .toggles {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 16px;
        margin-bottom: 12px;
      }
      .toggles [role="group"] {
        display: flex;
        gap: 4px;
      }
      /* Wider than the dialog, the table scrolls sideways; shadows at the
         edges say there are more columns that way, as do the hint above it
         and the name column, which stays put. */
      .table-wrap {
        --parcels-surface: var(
          --ha-dialog-surface-background,
          var(--mdc-theme-surface, var(--card-background-color, #fff))
        );
        overflow-x: auto;
        max-width: 100%;
        min-width: 0;
        margin: 8px 0 12px;
        background:
          linear-gradient(to right, var(--parcels-surface) 30%, transparent) left / 32px 100%
            no-repeat local,
          linear-gradient(to left, var(--parcels-surface) 30%, transparent) right / 32px 100%
            no-repeat local,
          radial-gradient(farthest-side at 0 50%, rgba(0, 0, 0, 0.28), transparent) left /
            14px 100% no-repeat scroll,
          radial-gradient(farthest-side at 100% 50%, rgba(0, 0, 0, 0.28), transparent) right /
            14px 100% no-repeat scroll;
      }
      .table-wrap:focus-visible {
        outline: 2px solid var(--primary-color, #03a9f4);
        outline-offset: 2px;
      }
      .scroll-hint {
        display: flex;
        align-items: center;
        gap: 4px;
        margin: 4px 0 0;
      }
      table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.875rem;
      }
      th,
      td {
        padding: 6px 8px;
        text-align: end;
        white-space: nowrap;
        border-bottom: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      th:first-child,
      td:first-child {
        position: sticky;
        inset-inline-start: 0;
        z-index: 1;
        text-align: start;
        white-space: normal;
        min-width: 8rem;
        background: var(--parcels-surface);
      }
      th {
        font-weight: 500;
        color: var(--secondary-text-color, #727272);
      }
      th button {
        padding: 0;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        cursor: pointer;
      }
      tfoot td {
        font-weight: 500;
        border-bottom: 0;
      }
      .notes {
        margin: 0;
        padding-inline-start: 20px;
      }
      .notes li + li {
        margin-top: 4px;
      }
    `,
  ];

  declare locale: LocaleOptions;
  declare private _months: number;
  declare private _group: Group;
  declare private _sort: Sort;
  /** The figures of the chosen months; null while they load. */
  declare private _stats: Statistics | null;
  /** Whether the table is wider than the dialog, and scrolls sideways. */
  declare private _overflows: boolean;
  private readonly _onResize = (): void => this._measure();
  /** Counts requests, so that a late answer for another period is dropped. */
  private _request = 0;

  constructor() {
    super();
    this.locale = localeOptions(undefined);
    this._months = 3;
    this._group = "carriers";
    this._sort = { key: "delivered", descending: true };
    this._stats = null;
    this._overflows = false;
  }

  override connectedCallback(): void {
    super.connectedCallback();
    globalThis.addEventListener?.("resize", this._onResize);
  }

  override disconnectedCallback(): void {
    globalThis.removeEventListener?.("resize", this._onResize);
    super.disconnectedCallback();
  }

  protected override updated(changed: PropertyValues): void {
    super.updated(changed);
    this._measure();
  }

  /** Notes whether the table scrolls sideways, for the hint above it. */
  private _measure(): void {
    const wrap = this.renderRoot?.querySelector?.<HTMLElement>(".table-wrap");
    const overflows = wrap ? wrap.scrollWidth > wrap.clientWidth + 1 : false;
    if (overflows !== this._overflows) {
      this._overflows = overflows;
    }
  }

  /** Opens the dialog and loads the figures; `returnFocus` runs when it closes. */
  async open(returnFocus: ReturnFocus | null = null): Promise<void> {
    this._stats = null;
    await this.showDialog(returnFocus);
    await this._load();
  }

  protected override dialogClosed(): void {
    this._stats = null;
    this._request += 1;
  }

  private async _load(): Promise<void> {
    const hass = this.hass;
    if (!hass || !this.isOpen) {
      return;
    }
    this._request += 1;
    const request = this._request;
    this._stats = null;
    this._error = null;
    try {
      const answer = await callParcelsCommand<unknown>(hass, "statistics", {
        months: this._months,
      });
      if (request !== this._request || !this.isOpen) {
        return;
      }
      this._stats = normalizeStatistics(answer);
      if (this._stats === null) {
        this._error = STRINGS.statsFailed;
      }
    } catch (error) {
      if (request === this._request && this.isOpen) {
        this._error = fmt(STRINGS.actionFailed, { message: errorMessage(error) });
      }
    }
  }

  private _setMonths(months: number): void {
    if (months !== this._months) {
      this._months = months;
      void this._load();
    }
  }

  private _sortBy(key: SortKey): void {
    const sort = this._sort;
    this._sort =
      sort.key === key ? { key, descending: !sort.descending } : { key, descending: key !== "name" };
  }

  protected override renderContent(): TemplateResult {
    const stats = this._stats;
    return html`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${STRINGS.statsTitle}</h2>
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
        <div class="toggles">
          <div role="group" aria-label=${STRINGS.statsPeriod}>
            ${PERIODS.map(
              (months) => html`<button
                type="button"
                class="filter-btn"
                data-months=${months}
                aria-pressed=${this._months === months ? "true" : "false"}
                @click=${() => this._setMonths(months)}
              >
                ${months === 3 ? STRINGS.statsLast3 : STRINGS.statsLast12}
              </button>`,
            )}
          </div>
          <div role="group" aria-label=${STRINGS.statsGroup}>
            ${(["carriers", "shops"] as const).map(
              (group) => html`<button
                type="button"
                class="filter-btn"
                data-group=${group}
                aria-pressed=${this._group === group ? "true" : "false"}
                @click=${() => {
                  this._group = group;
                }}
              >
                ${group === "carriers" ? STRINGS.statsCarriers : STRINGS.statsShops}
              </button>`,
            )}
          </div>
        </div>
        ${stats
          ? this._renderStats(stats)
          : this._error
            ? nothing
            : html`<p class="hint" role="status">${STRINGS.statsLoading}</p>`}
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
        <button type="button" class="btn" data-autofocus @click=${this.closeDialog}>
          ${STRINGS.close}
        </button>
      </div>
    `;
  }

  private _monthText(month: string): string {
    return formatDate(`${month}-01`, this.locale, MONTH_FORMAT);
  }

  private _renderStats(stats: Statistics): TemplateResult {
    const group = this._group;
    const rows = sortRows(group === "carriers" ? stats.carriers : stats.shops, this._sort, group);
    const delivered = stats.total.delivered;
    const summary = fmt(delivered === 1 ? STRINGS.statsSummaryOne : STRINGS.statsSummary, {
      count: delivered,
      from: this._monthText(stats.from),
      to: this._monthText(stats.to),
    });
    const hidden = stats.private_not_counted;
    return html`<p class="hint" role="status" data-summary>
        ${summary}${hidden
          ? html` ${hidden === 1 ? STRINGS.statsPrivateOne : fmt(STRINGS.statsPrivate, { count: hidden })}`
          : nothing}
      </p>
      ${rows.length ? this._renderTable(rows, stats.total, group) : html`<p>${STRINGS.statsNone}</p>`}
      <ul class="notes hint">
        <li>${STRINGS.statsNoteOnTime}</li>
        <li>${STRINGS.statsNoteDays}</li>
        <li>${STRINGS.statsNoteCount}</li>
      </ul>`;
  }

  private _renderTable(rows: StatisticsRow[], total: Figures, group: Group): TemplateResult {
    const nameLabel = group === "carriers" ? STRINGS.statsCarrier : STRINGS.statsShop;
    return html`${this._overflows
        ? html`<p class="hint scroll-hint" data-scroll-hint>
            <ha-icon icon="mdi:gesture-swipe-horizontal" aria-hidden="true"></ha-icon>
            ${STRINGS.statsScrollHint}
          </p>`
        : nothing}
      <div class="table-wrap" role="region" aria-label=${STRINGS.statsTitle} tabindex="0">
      <table>
        <caption class="sr-only">
          ${STRINGS.statsTitle}
        </caption>
        <thead>
          <tr>
            ${this._header("name", nameLabel)}
            ${COLUMNS.map((column) => this._header(column.key, column.label()))}
          </tr>
        </thead>
        <tbody>
          ${rows.map(
            (row) => html`<tr data-row=${row.key}>
              <th scope="row">${rowName(row, group)}</th>
              ${cells(row).map((cell) => html`<td>${cell}</td>`)}
            </tr>`,
          )}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row">${STRINGS.statsAll}</th>
            ${cells(total).map((cell) => html`<td>${cell}</td>`)}
          </tr>
        </tfoot>
      </table>
    </div>`;
  }

  private _header(key: SortKey, label: string): TemplateResult {
    const sorted = this._sort.key === key;
    const order = sorted ? (this._sort.descending ? "descending" : "ascending") : "none";
    return html`<th scope="col" aria-sort=${order}>
      <button
        type="button"
        data-sort=${key}
        title=${fmt(STRINGS.statsSortBy, { column: label })}
        @click=${() => this._sortBy(key)}
      >
        ${label}${sorted ? (this._sort.descending ? " ↓" : " ↑") : ""}
      </button>
    </th>`;
  }
}

defineElement("parcels-stats-dialog", ParcelsStatsDialog);

declare global {
  interface HTMLElementTagNameMap {
    "parcels-stats-dialog": ParcelsStatsDialog;
  }
}
