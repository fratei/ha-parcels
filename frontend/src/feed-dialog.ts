/**
 * The week card's calendar dialog: the user's own private link to a calendar
 * feed of the deliveries they can see, for Apple Calendar, Google Calendar or
 * Outlook to subscribe to. Making a new link or stopping it asks first, since
 * calendars that use the old link stop updating.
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
import { defineElement } from "./register.ts";
import { STRINGS } from "./strings.ts";
import { baseStyles, dialogStyles } from "./styles.ts";

/** A user's calendar feed as Home Assistant tells it; all null without one. */
export interface CalendarFeed {
  path: string | null;
  /** The full address, from Home Assistant's own URL; null when it has none. */
  url: string | null;
  created: string | null;
  /** Its events name items: Parcels' item names option, told also without a feed. */
  item_names: boolean;
}

/** What the user is asked to confirm. */
type Asking = "reset" | "delete" | null;
type CopyState = "idle" | "copied" | "failed";

function text(value: unknown): string | null {
  return typeof value === "string" && value !== "" ? value : null;
}

/**
 * A command's answer as a feed: anything unexpected reads as none, and item
 * names as not included unless it says they are.
 */
export function normalizeFeed(value: unknown): CalendarFeed {
  const data =
    typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};
  const path = text(data.path);
  const itemNames = data.item_names === true;
  return path
    ? { path, url: text(data.url), created: text(data.created), item_names: itemNames }
    : { path: null, url: null, created: null, item_names: itemNames };
}

/** The feed's address: Home Assistant's URL for phones, else the one this browser uses. */
export function feedAddress(feed: CalendarFeed, origin: string): string | null {
  if (!feed.path) {
    return null;
  }
  return feed.url ?? `${origin.replace(/\/+$/, "")}${feed.path}`;
}

export class ParcelsFeedDialog extends ParcelsDialogBase {
  static override properties: PropertyDeclarations = {
    _feed: { state: true },
    _asking: { state: true },
    _copyState: { state: true },
    _status: { state: true },
  };

  static override styles: CSSResultGroup = [
    baseStyles,
    dialogStyles,
    css`
      .dialog-content > p {
        margin: 0 0 12px;
      }
      .dialog-content > .hint {
        margin-bottom: 12px;
      }
      .link-label {
        display: block;
        margin-bottom: 4px;
      }
      .copy-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-bottom: 12px;
      }
      .copy-row input {
        flex: 1 1 100%;
        width: auto;
        min-width: 0;
        font-family: var(--code-font-family, monospace);
      }
      .copy-status:empty,
      .done:empty {
        display: none;
      }
      .copy-status {
        flex-basis: 100%;
      }
      .how {
        margin: 0 0 12px;
        padding-inline-start: 20px;
        font-size: 0.875rem;
      }
      .how li + li {
        margin-top: 4px;
      }
    `,
  ];

  /** The user's feed; null while it's loading. */
  declare private _feed: CalendarFeed | null;
  declare private _asking: Asking;
  declare private _copyState: CopyState;
  /** What the last change did, announced. */
  declare private _status: string;

  constructor() {
    super();
    this._feed = null;
    this._asking = null;
    this._copyState = "idle";
    this._status = "";
  }

  /** Opens the dialog and loads the user's link; `returnFocus` runs when it closes. */
  async open(returnFocus: ReturnFocus | null = null): Promise<void> {
    this._reset();
    await this.showDialog(returnFocus);
    await this._command("calendar_feed", "[data-autofocus]");
  }

  protected override dialogClosed(): void {
    this._reset();
  }

  private _reset(): void {
    this._feed = null;
    this._asking = null;
    this._copyState = "idle";
    this._status = "";
  }

  /** Runs a feed command and shows the feed it returns, then focuses `focus`. */
  private _command(command: string, focus: string, status = ""): Promise<void> {
    const hass = this.hass;
    if (!hass) {
      return Promise.resolve();
    }
    let answer: unknown = null;
    return this.runAction(
      async () => {
        answer = await callParcelsCommand<unknown>(hass, command);
      },
      () => {
        this._feed = normalizeFeed(answer);
        this._asking = null;
        this._copyState = "idle";
        this._status = status;
        void this.focusAfterRender(focus);
      },
    );
  }

  protected override renderContent(): TemplateResult {
    const feed = this._feed;
    return html`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${STRINGS.feedTitle}</h2>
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
        <p>${STRINGS.feedIntro}</p>
        <p class="hint">${STRINGS.feedWhat}</p>
        ${feed ? this._renderItemNames(feed) : nothing}
        ${
          feed === null
            ? this._error
              ? nothing
              : html`<p class="hint" role="status">${STRINGS.feedLoading}</p>`
            : feed.path
              ? this._renderLink(feed)
              : html`<p class="hint">${STRINGS.feedPrivacy}</p>`
        }
        <p class="hint done" role="status">${this._status}</p>
      </div>
      ${
        this._error
          ? html`<div class="dialog-error">
              <div class="alert error" role="alert">
                <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
                <span class="grow">${this._error}</span>
              </div>
            </div>`
          : nothing
      }
      ${this._asking ? this._renderAsking(this._asking) : nothing}
      <div class="dialog-actions">${this._renderActions(feed)}</div>
    `;
  }

  /** Whether events name items, said before a link is made: calendar services keep them. */
  private _renderItemNames(feed: CalendarFeed): TemplateResult {
    return feed.item_names
      ? html`<div class="alert" data-item-names>
          <ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${STRINGS.feedItemsOn}</span>
        </div>`
      : html`<p class="hint" data-item-names>${STRINGS.feedItemsOff}</p>`;
  }

  private _renderLink(feed: CalendarFeed): TemplateResult {
    const origin = typeof location === "undefined" ? "" : location.origin;
    const address = feedAddress(feed, origin) ?? "";
    return html`
      <label class="field-label link-label" for="feed-link">${STRINGS.feedLink}</label>
      <div class="copy-row">
        <input
          id="feed-link"
          readonly
          spellcheck="false"
          .value=${address}
          @focus=${(event: FocusEvent) => (event.currentTarget as HTMLInputElement).select()}
        />
        <button type="button" class="btn primary" data-copy data-autofocus @click=${this._copy}>
          <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${STRINGS.feedCopy}
        </button>
        <span class="copy-status hint" role="status">
          ${
            this._copyState === "copied"
              ? STRINGS.feedCopied
              : this._copyState === "failed"
                ? STRINGS.feedCopyFailed
                : ""
          }
        </span>
      </div>
      ${
        feed.url
          ? nothing
          : html`<div class="alert warning">
              <ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${STRINGS.feedNoUrl}</span>
            </div>`
      }
      <p class="hint">${STRINGS.feedPrivacy}</p>
      <h3 class="section-title">${STRINGS.feedHowTitle}</h3>
      <ul class="how">
        <li>${STRINGS.feedHowApple}</li>
        <li>${STRINGS.feedHowGoogle}</li>
        <li>${STRINGS.feedHowOutlook}</li>
      </ul>
      <p class="hint">${STRINGS.feedReach}</p>
    `;
  }

  private _renderAsking(asking: "reset" | "delete"): TemplateResult {
    const reset = asking === "reset";
    return html`<div class="dialog-status">
      <div class="alert warning" role="group" aria-labelledby="feed-ask">
        <span class="grow" id="feed-ask"
          >${reset ? STRINGS.feedResetAsk : STRINGS.feedDeleteAsk}</span
        >
        <button type="button" class="btn" data-ask-cancel @click=${this._cancelAsking}>
          ${STRINGS.cancel}
        </button>
        <button
          type="button"
          class=${reset ? "btn primary" : "btn danger primary"}
          data-ask-confirm
          aria-disabled=${this._busy ? "true" : "false"}
          @click=${reset ? this._resetLink : this._deleteLink}
        >
          ${reset ? STRINGS.feedReset : STRINGS.feedDelete}
        </button>
      </div>
    </div>`;
  }

  private _renderActions(feed: CalendarFeed | null): TemplateResult {
    const busy = this._busy ? "true" : "false";
    if (feed?.path) {
      return html`<button
          type="button"
          class="btn danger"
          data-ask="delete"
          aria-disabled=${busy}
          @click=${() => this._ask("delete")}
        >
          ${STRINGS.feedDelete}
        </button>
        <button
          type="button"
          class="btn"
          data-ask="reset"
          aria-disabled=${busy}
          @click=${() => this._ask("reset")}
        >
          ${STRINGS.feedReset}
        </button>
        <span class="spacer"></span>
        <button type="button" class="btn" @click=${this.closeDialog}>${STRINGS.close}</button>`;
    }
    return html`<button type="button" class="btn" @click=${this.closeDialog}>
        ${STRINGS.close}
      </button>
      ${
        feed
          ? html`<button
              type="button"
              class="btn primary"
              data-create
              data-autofocus
              aria-disabled=${busy}
              @click=${this._createLink}
            >
              ${STRINGS.feedCreate}
            </button>`
          : nothing
      }`;
  }

  private _ask(asking: "reset" | "delete"): void {
    if (this._busy) {
      return;
    }
    this._asking = asking;
    this._status = "";
    void this.focusAfterRender("[data-ask-cancel]");
  }

  /** Escape while it asks cancels the question only, back on its button. */
  protected override handleEscape(): boolean {
    if (this._asking === null) {
      return false;
    }
    this._cancelAsking();
    return true;
  }

  private _cancelAsking(): void {
    const asked = this._asking;
    this._asking = null;
    if (asked) {
      void this.focusAfterRender(`[data-ask="${asked}"]`);
    }
  }

  private _createLink(): void {
    void this._command("calendar_feed/create", "[data-copy]");
  }

  private _resetLink(): void {
    void this._command("calendar_feed/reset", "[data-copy]", STRINGS.feedResetDone);
  }

  private _deleteLink(): void {
    void this._command("calendar_feed/delete", "[data-create]", STRINGS.feedDeleteDone);
  }

  private async _copy(event: MouseEvent): Promise<void> {
    const button = event.currentTarget as HTMLElement;
    const input = this.renderRoot.querySelector<HTMLInputElement>("#feed-link");
    const address = input?.value;
    if (!address) {
      return;
    }
    this._copyState = "idle";
    try {
      if (!navigator.clipboard?.writeText) {
        throw new Error("Clipboard API unavailable");
      }
      await navigator.clipboard.writeText(address);
      this._copyState = "copied";
      return;
    } catch {
      // Not available (e.g. Home Assistant over plain http): copy the selected text instead.
    }
    input.focus();
    input.select();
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

defineElement("parcels-feed-dialog", ParcelsFeedDialog);

declare global {
  interface HTMLElementTagNameMap {
    "parcels-feed-dialog": ParcelsFeedDialog;
  }
}
