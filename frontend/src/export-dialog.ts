/**
 * The week card's Export: a file of the parcels this user may see, as a CSV
 * for spreadsheets or a JSON, built by Home Assistant (parcels/export, the
 * rows of parcels.export). Downloaded as Home Assistant's own frontend does;
 * shared where the browser can share files (the iPhone app), copied where it
 * lets the page copy (a secure context), else shown as text to select
 * (research-070-ai-stats-export.md, E). The file is fetched when the dialog
 * opens and when a choice changes, so that sharing and copying run within
 * the tap, as iOS asks.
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
import { canCopy, downloadFile, shareableFile, type SavedFile } from "./download.ts";
import { errorMessage } from "./errors.ts";
import { defineElement } from "./register.ts";
import { STRINGS, fmt } from "./strings.ts";
import { baseStyles, dialogStyles } from "./styles.ts";

export type ExportFormat = "csv" | "json";
export type Separator = "," | ";";

/** The file Home Assistant built. */
export interface ExportFile extends SavedFile {
  count: number;
}

type Outcome = "idle" | "downloaded" | "shared" | "copied" | "copy-failed" | "share-failed";

const FILENAME = /^parcels-\d{4}-\d{2}-\d{2}\.(?:csv|json)$/;

/**
 * The separator Excel expects: ";" where the browser's language writes
 * decimals with a comma, else ",".
 */
export function defaultSeparator(languages: readonly string[] = browserLanguages()): Separator {
  try {
    const decimal = new Intl.NumberFormat(languages[0])
      .formatToParts(1.5)
      .find((part) => part.type === "decimal")?.value;
    return decimal === "," ? ";" : ",";
  } catch {
    return ",";
  }
}

function browserLanguages(): readonly string[] {
  if (typeof navigator === "undefined") {
    return [];
  }
  return navigator.languages?.length ? navigator.languages : [navigator.language];
}

/** The command's answer as a file; null when it isn't one. */
export function normalizeExport(value: unknown, format: ExportFormat): ExportFile | null {
  if (typeof value !== "object" || value === null) {
    return null;
  }
  const data = value as Record<string, unknown>;
  if (typeof data.content !== "string" || typeof data.count !== "number") {
    return null;
  }
  const filename =
    typeof data.filename === "string" && FILENAME.test(data.filename)
      ? data.filename
      : `parcels.${format}`;
  const mime = format === "csv" ? "text/csv" : "application/json";
  return { filename, mime, content: data.content, count: data.count };
}

export class ParcelsExportDialog extends ParcelsDialogBase {
  static override properties: PropertyDeclarations = {
    _format: { state: true },
    _separator: { state: true },
    _archived: { state: true },
    _file: { state: true },
    _shareable: { state: true },
    _outcome: { state: true },
    _asText: { state: true },
  };

  static override styles: CSSResultGroup = [
    baseStyles,
    dialogStyles,
    css`
      .export-text {
        box-sizing: border-box;
        width: 100%;
        margin-top: 4px;
        font-family: var(--code-font-family, monospace);
        font-size: 0.8125rem;
        white-space: pre;
        user-select: text;
        -webkit-user-select: text;
      }
      .dialog-content > p {
        margin: 0 0 12px;
      }
      fieldset {
        margin: 0 0 12px;
        padding: 0;
        border: 0;
      }
      legend {
        margin-bottom: 4px;
        padding: 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .check-row input[type="radio"] {
        flex: none;
        width: 18px;
        height: 18px;
        min-height: 0;
        margin: 0;
        padding: 0;
        accent-color: var(--primary-color, #03a9f4);
      }
      fieldset .hint {
        margin-top: 2px;
      }
      .outcome:empty {
        display: none;
      }
    `,
  ];

  declare private _format: ExportFormat;
  declare private _separator: Separator;
  declare private _archived: boolean;
  /** The file for the current choices; null while it's being made. */
  declare private _file: ExportFile | null;
  /** The file as the share sheet takes it; null where files can't be shared. */
  declare private _shareable: File | null;
  declare private _outcome: Outcome;
  /** The file shown as text to select, where the page can't copy it. */
  declare private _asText: boolean;
  /** Counts requests, so that a late answer for older choices is dropped. */
  private _request = 0;

  constructor() {
    super();
    this._format = "csv";
    this._separator = defaultSeparator();
    this._archived = true;
    this._file = null;
    this._shareable = null;
    this._outcome = "idle";
    this._asText = false;
  }

  /** Opens the dialog and makes the file; `returnFocus` runs when it closes. */
  async open(returnFocus: ReturnFocus | null = null): Promise<void> {
    this._file = null;
    this._shareable = null;
    this._outcome = "idle";
    await this.showDialog(returnFocus);
    await this._load();
  }

  protected override dialogClosed(): void {
    this._file = null;
    this._shareable = null;
    this._outcome = "idle";
    this._asText = false;
    this._request += 1;
  }

  /**
   * Asks Home Assistant for the file of the current choices. A choice made
   * meanwhile asks again, and only the latest answer counts.
   */
  private async _load(): Promise<void> {
    const hass = this.hass;
    if (!hass || !this.isOpen) {
      return;
    }
    this._request += 1;
    const request = this._request;
    const format = this._format;
    this._file = null;
    this._shareable = null;
    this._outcome = "idle";
    this._error = null;
    try {
      const answer = await callParcelsCommand<unknown>(hass, "export", {
        format,
        separator: this._separator,
        archived: this._archived,
      });
      if (request !== this._request || !this.isOpen) {
        return;
      }
      const file = normalizeExport(answer, format);
      this._file = file;
      this._shareable = file ? shareableFile(file) : null;
      if (file === null) {
        this._error = STRINGS.exportFailed;
      }
    } catch (error) {
      if (request === this._request && this.isOpen) {
        this._error = fmt(STRINGS.actionFailed, { message: errorMessage(error) });
      }
    }
  }

  private _choose(change: () => void): void {
    change();
    void this._load();
  }

  protected override renderContent(): TemplateResult {
    const file = this._file;
    const canShareFiles = this._shareable !== null;
    const copies = canCopy();
    const ready = file !== null;
    return html`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${STRINGS.exportTitle}</h2>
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
        <p class="hint">${STRINGS.exportIntro}</p>
        <fieldset>
          <legend>${STRINGS.exportFormat}</legend>
          ${this._radio("format", "csv", STRINGS.exportCsv, this._format === "csv", () => {
            this._format = "csv";
          })}
          ${this._radio("format", "json", STRINGS.exportJson, this._format === "json", () => {
            this._format = "json";
          })}
        </fieldset>
        ${this._format === "csv"
          ? html`<fieldset aria-describedby="export-separator-hint">
              <legend>${STRINGS.exportSeparator}</legend>
              ${this._radio("separator", ",", STRINGS.exportComma, this._separator === ",", () => {
                this._separator = ",";
              })}
              ${this._radio(
                "separator",
                ";",
                STRINGS.exportSemicolon,
                this._separator === ";",
                () => {
                  this._separator = ";";
                },
              )}
              <p class="hint" id="export-separator-hint">${STRINGS.exportSeparatorHint}</p>
            </fieldset>`
          : nothing}
        <label class="check-row">
          <input
            type="checkbox"
            data-archived
            .checked=${this._archived}
            @change=${(event: Event) =>
              this._choose(() => {
                this._archived = (event.currentTarget as HTMLInputElement).checked;
              })}
          />
          <span>${STRINGS.exportArchived}</span>
        </label>
        <p class="hint" role="status" data-ready>${this._readyText(file)}</p>
        <p class="hint outcome" role="status" data-outcome>${this._outcomeText(file)}</p>
        ${this._asText && file && !copies
          ? html`<label class="field-label" for="export-text">${STRINGS.exportTextLabel}</label>
              <textarea
                id="export-text"
                class="export-text"
                readonly
                rows="8"
                data-text
                @focus=${(event: Event) => (event.currentTarget as HTMLTextAreaElement).select()}
                .value=${file.content.replace(/^\uFEFF/, "")}
              ></textarea>`
          : nothing}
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
        <button type="button" class="btn" @click=${this.closeDialog}>${STRINGS.close}</button>
        <span class="spacer"></span>
        ${canShareFiles
          ? html`<button
              type="button"
              class="btn"
              data-share
              aria-disabled=${ready ? "false" : "true"}
              @click=${this._share}
            >
              <ha-icon icon="mdi:share-variant" aria-hidden="true"></ha-icon>${STRINGS.exportShare}
            </button>`
          : nothing}
        ${copies
          ? html`<button
              type="button"
              class="btn"
              data-copy
              aria-disabled=${ready ? "false" : "true"}
              @click=${this._copy}
            >
              <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${STRINGS.exportCopy}
            </button>`
          : html`<button
              type="button"
              class="btn"
              data-show-text
              aria-expanded=${this._asText ? "true" : "false"}
              aria-disabled=${ready ? "false" : "true"}
              @click=${() => {
                if (this._file) {
                  this._asText = !this._asText;
                }
              }}
            >
              <ha-icon icon="mdi:text-box-outline" aria-hidden="true"></ha-icon>${STRINGS.exportShowText}
            </button>`}
        <button
          type="button"
          class="btn primary"
          data-download
          data-autofocus
          aria-disabled=${ready ? "false" : "true"}
          @click=${this._download}
        >
          <ha-icon icon="mdi:download" aria-hidden="true"></ha-icon>${STRINGS.exportDownload}
        </button>
      </div>
    `;
  }

  private _radio(
    name: string,
    value: string,
    label: string,
    checked: boolean,
    change: () => void,
  ): TemplateResult {
    return html`<label class="check-row">
      <input
        type="radio"
        name=${name}
        value=${value}
        data-choice=${`${name}:${value}`}
        .checked=${checked}
        @change=${() => this._choose(change)}
      />
      <span>${label}</span>
    </label>`;
  }

  private _readyText(file: ExportFile | null): string {
    if (file === null) {
      return this._error ? "" : STRINGS.exportPreparing;
    }
    return file.count === 1 ? STRINGS.exportReadyOne : fmt(STRINGS.exportReady, { count: file.count });
  }

  private _outcomeText(file: ExportFile | null): string {
    switch (this._outcome) {
      case "downloaded":
        return fmt(STRINGS.exportDownloaded, { filename: file?.filename ?? "" });
      case "shared":
        return STRINGS.exportShared;
      case "copied":
        return STRINGS.exportCopied;
      case "copy-failed":
        return STRINGS.exportCopyFailed;
      case "share-failed":
        return STRINGS.exportShareFailed;
      default:
        return "";
    }
  }

  private _download(): void {
    const file = this._file;
    if (!file) {
      return;
    }
    downloadFile(file);
    this._outcome = "downloaded";
  }

  private async _share(): Promise<void> {
    const file = this._file;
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

  private async _copy(): Promise<void> {
    const file = this._file;
    if (!file) {
      return;
    }
    this._outcome = "idle";
    try {
      if (!navigator.clipboard?.writeText) {
        throw new Error("Clipboard API unavailable");
      }
      // Pasted text needs no byte order mark: it would start the first cell.
      await navigator.clipboard.writeText(file.content.replace(/^\uFEFF/, ""));
      this._outcome = "copied";
    } catch {
      this._outcome = "copy-failed";
    }
  }
}

defineElement("parcels-export-dialog", ParcelsExportDialog);

declare global {
  interface HTMLElementTagNameMap {
    "parcels-export-dialog": ParcelsExportDialog;
  }
}
