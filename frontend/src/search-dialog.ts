/**
 * The week card's search: one box over what the page holds, every parcel
 * Parcels keeps, archived ones included until they're purged, as the page
 * shows them to this user (see search.ts). A result opens the parcel's
 * details; focus comes back to it when they close.
 */
import {
  css,
  html,
  nothing,
  type CSSResultGroup,
  type PropertyDeclarations,
  type TemplateResult,
} from "lit";
import { repeat } from "lit/directives/repeat.js";
import { ParcelsDialogBase, type ReturnFocus } from "./dialog-base.ts";
import { MEDIUM_DATE, formatDate, localeOptions, type LocaleOptions } from "./format.ts";
import { parcelStatusLabel, parcelTitle } from "./labels.ts";
import { defineElement } from "./register.ts";
import {
  MAX_RESULTS,
  MIN_QUERY,
  foldText,
  parcelBadges,
  parcelDay,
  resultDetail,
  searchParcels,
} from "./search.ts";
import { STRINGS, fmt } from "./strings.ts";
import { baseStyles, dialogStyles } from "./styles.ts";
import { twinTags } from "./twins.ts";
import type { Parcel } from "./types.ts";

/** How long typing must pause before the count is announced. */
export const ANNOUNCE_DELAY = 500;

/** "3 parcels found", "1 parcel found", "No parcels found"; nothing before a query. */
export function countText(query: string, count: number): string {
  if (foldText(query).length < MIN_QUERY) {
    return "";
  }
  if (count === 0) {
    return STRINGS.searchNone;
  }
  return count === 1 ? STRINGS.searchOne : fmt(STRINGS.searchMany, { count });
}

export class ParcelsSearchDialog extends ParcelsDialogBase {
  static override properties: PropertyDeclarations = {
    parcels: { attribute: false },
    locale: { attribute: false },
    timeZone: { attribute: false },
    _query: { state: true },
    _announced: { state: true },
  };

  static override styles: CSSResultGroup = [
    baseStyles,
    dialogStyles,
    css`
      .search-field {
        width: 100%;
        box-sizing: border-box;
      }
      .results {
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .results li + li {
        border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .result {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 8px;
        width: 100%;
        padding: 10px 4px;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        text-align: start;
        cursor: pointer;
      }
      .result:hover {
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 6%, transparent);
      }
      .result:focus-visible {
        outline: 2px solid var(--primary-color, #03a9f4);
        outline-offset: -2px;
      }
      .result-title {
        flex: 1 1 100%;
        font-weight: 500;
      }
      .result-line {
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
    `,
  ];

  /** The parcels the page holds, as the snapshot gives them. */
  declare parcels: readonly Parcel[];
  declare locale: LocaleOptions;
  /** Home Assistant's time zone, for the days of deliveries. */
  declare timeZone: string;
  /** Opens a result's details; focus goes back to `opener` when they close. */
  onOpen: ((parcel: Parcel, opener: HTMLElement) => void) | null = null;
  declare private _query: string;
  /** What the status region says: the count, once typing pauses. */
  declare private _announced: string;
  private _announceTimer: ReturnType<typeof setTimeout> | undefined;

  constructor() {
    super();
    this.parcels = [];
    this.locale = localeOptions(undefined);
    this.timeZone = "UTC";
    this._query = "";
    this._announced = "";
  }

  /** Opens the dialog on an empty box; `returnFocus` runs when it closes. */
  async open(returnFocus: ReturnFocus | null = null): Promise<void> {
    this._query = "";
    this._announced = "";
    await this.showDialog(returnFocus);
  }

  protected override dialogClosed(): void {
    clearTimeout(this._announceTimer);
    this._query = "";
    this._announced = "";
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    clearTimeout(this._announceTimer);
  }

  /** The parcels the query finds, newest day first. */
  get results(): Parcel[] {
    return searchParcels(this.parcels, this._query, this.locale, this.timeZone);
  }

  protected override renderContent(): TemplateResult {
    const results = this.results;
    const shown = results.slice(0, MAX_RESULTS);
    const count = countText(this._query, results.length);
    const tags = twinTags(shown.map((parcel) => ({ parcel })));
    return html`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${STRINGS.searchTitle}</h2>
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
        <label class="field-label" for="search-query">${STRINGS.searchLabel}</label>
        <input
          id="search-query"
          class="search-field"
          type="search"
          autocomplete="off"
          spellcheck="false"
          enterkeyhint="search"
          aria-describedby="search-hint"
          aria-controls="search-results"
          data-autofocus
          .value=${this._query}
          @input=${this._onInput}
          @keydown=${this._onQueryKey}
        />
        <p class="hint" id="search-hint">${STRINGS.searchHint}</p>
        <p class="hint" data-count>${count}</p>
        <p class="sr-only" role="status">${this._announced}</p>
        <ul
          class="results"
          id="search-results"
          aria-label=${STRINGS.searchResults}
          @keydown=${this._onResultKey}
        >
          ${repeat(
            shown,
            (parcel) => parcel.id,
            (parcel) => this._renderResult(parcel, tags.get(parcel.id) ?? null),
          )}
        </ul>
        ${results.length > MAX_RESULTS
          ? html`<p class="hint" data-more>${fmt(STRINGS.searchMore, { count: MAX_RESULTS })}</p>`
          : nothing}
      </div>
      <div class="dialog-actions">
        <button type="button" class="btn" @click=${this.closeDialog}>${STRINGS.close}</button>
      </div>
    `;
  }

  /**
   * Its title as the page shows it, its status ("Waiting for pickup at Loja
   * CTT Exemplo") and day, what tells it apart from the shop's other parcels
   * (its items, or its number's end, and its order's end when another
   * result reads the same, #49), and its badges.
   */
  private _renderResult(parcel: Parcel, tag: string | null = null): TemplateResult {
    const day = parcelDay(parcel, this.timeZone);
    const status = parcelStatusLabel(parcel);
    const line = day ? `${status} · ${formatDate(day, this.locale, MEDIUM_DATE)}` : status;
    const detail = resultDetail(parcel, tag);
    return html`<li>
      <button
        type="button"
        class="result"
        data-result=${parcel.id}
        @click=${(event: Event) => this._openResult(parcel, event.currentTarget as HTMLElement)}
      >
        <span class="result-title">${parcelTitle(parcel)}</span>
        <span class="result-line">${line}</span>
        ${detail ? html`<span class="result-line" data-detail>${detail}</span>` : nothing}
        ${parcelBadges(parcel).map((badge) => html`<span class="badge">${badge}</span>`)}
      </button>
    </li>`;
  }

  private _onInput(event: Event): void {
    this._query = (event.currentTarget as HTMLInputElement).value;
    clearTimeout(this._announceTimer);
    // Said once typing pauses, not at every key.
    this._announceTimer = setTimeout(() => {
      this._announced = countText(this._query, this.results.length);
    }, ANNOUNCE_DELAY);
  }

  private _openResult(parcel: Parcel, opener: HTMLElement): void {
    this.onOpen?.(parcel, opener);
  }

  private _resultButtons(): HTMLElement[] {
    return [...this.renderRoot.querySelectorAll<HTMLElement>("button.result")];
  }

  /** Down from the box goes to the first result. */
  private _onQueryKey(event: KeyboardEvent): void {
    if (event.key !== "ArrowDown") {
      return;
    }
    const first = this._resultButtons()[0];
    if (first) {
      event.preventDefault();
      first.focus();
    }
  }

  /** Up and down, Home and End move between results; up from the first goes back to the box. */
  private _onResultKey(event: KeyboardEvent): void {
    const buttons = this._resultButtons();
    const at = buttons.indexOf(event.target as HTMLElement);
    if (at < 0) {
      return;
    }
    let next: HTMLElement | undefined;
    if (event.key === "ArrowDown") {
      next = buttons[Math.min(at + 1, buttons.length - 1)];
    } else if (event.key === "ArrowUp") {
      next =
        at === 0
          ? (this.renderRoot.querySelector<HTMLElement>("#search-query") ?? undefined)
          : buttons[at - 1];
    } else if (event.key === "Home") {
      next = buttons[0];
    } else if (event.key === "End") {
      next = buttons[buttons.length - 1];
    } else {
      return;
    }
    event.preventDefault();
    next?.focus();
  }
}

defineElement("parcels-search-dialog", ParcelsSearchDialog);

declare global {
  interface HTMLElementTagNameMap {
    "parcels-search-dialog": ParcelsSearchDialog;
  }
}
