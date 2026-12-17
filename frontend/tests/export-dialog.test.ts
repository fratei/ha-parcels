import assert from "node:assert/strict";
import { afterEach, describe, test } from "node:test";

import "./dom.ts";

import { REVOKE_AFTER, downloadFile } from "../src/download.ts";
import {
  ParcelsExportDialog,
  defaultSeparator,
  normalizeExport,
  type ExportFile,
} from "../src/export-dialog.ts";
import { STRINGS } from "../src/strings.ts";
import { flush } from "./helpers.ts";
import { listener, renderText } from "./render.ts";

const BOM = "\uFEFF";
const CSV: ExportFile = {
  filename: "parcels-2026-12-17.csv",
  mime: "text/csv",
  content: `${BOM}"id","shop"\r\n"p1","Loja Exemplo"\r\n`,
  count: 1,
};

interface ExportHost {
  hass: unknown;
  renderRoot: unknown;
  _format: string;
  _separator: string;
  _archived: boolean;
  _file: ExportFile | null;
  _shareable: File | null;
  _outcome: string;
  _error: string | null;
  open(returnFocus: null): Promise<void>;
  renderContent(): unknown;
}

interface Pending {
  message: Record<string, unknown>;
  resolve(value: unknown): void;
}

/** The dialog as the week card opens it; Home Assistant answers each command when told to. */
async function opened(): Promise<{ host: ExportHost; pending: Pending[] }> {
  const host = new ParcelsExportDialog() as unknown as ExportHost;
  const pending: Pending[] = [];
  host.hass = {
    callWS: (message: Record<string, unknown>) =>
      new Promise((resolve) => pending.push({ message, resolve })),
  };
  const element = { open: false, showModal: () => (element.open = true) };
  host.renderRoot = {
    querySelector: (selector: string) => (selector === "dialog" ? element : { focus() {} }),
  };
  Object.defineProperty(host, "isConnected", { value: true });
  Object.defineProperty(host, "updateComplete", { value: Promise.resolve(true) });
  void host.open(null);
  await flush();
  return { host, pending };
}

function answer(file: ExportFile): Record<string, unknown> {
  return { filename: file.filename, mime: file.mime, content: file.content, count: file.count };
}

const restore: (() => void)[] = [];

/** Replaces a global for one test. */
function stub(name: string, value: unknown, target: object = globalThis): void {
  const before = Object.getOwnPropertyDescriptor(target, name);
  Object.defineProperty(target, name, { value, configurable: true, writable: true });
  restore.push(() => {
    if (before) {
      Object.defineProperty(target, name, before);
    } else {
      delete (target as Record<string, unknown>)[name];
    }
  });
}

afterEach(() => {
  while (restore.length) {
    restore.pop()?.();
  }
});

describe("the export's file", () => {
  test("defaults to a semicolon where decimals are written with a comma, as Excel does", () => {
    assert.equal(defaultSeparator(["pt-PT"]), ";");
    assert.equal(defaultSeparator(["de-DE", "en"]), ";");
    assert.equal(defaultSeparator(["en-GB"]), ",");
    assert.equal(defaultSeparator(["not a language!"]), ",");
  });

  test("reads Home Assistant's answer, anything unexpected as no file", () => {
    assert.deepEqual(normalizeExport(answer(CSV), "csv"), CSV);
    assert.equal(normalizeExport({ ...answer(CSV), filename: "../x.csv" }, "csv")?.filename, "parcels.csv");
    assert.equal(normalizeExport({ ...answer(CSV), mime: "text/html" }, "json")?.mime, "application/json");
    for (const value of [null, "x", {}, { content: 3, count: 1 }, { content: "", count: "1" }]) {
      assert.equal(normalizeExport(value, "csv"), null);
    }
  });

  test("downloads through an anchor, its address revoked only after ten seconds", () => {
    const clicked: string[] = [];
    const revoked: string[] = [];
    const timers: number[] = [];
    const anchor = {
      href: "",
      download: "",
      style: { display: "" },
      click: () => clicked.push(anchor.download),
      remove: () => {},
    };
    stub("document", { createElement: () => anchor, body: { append: () => {} } });
    stub("createObjectURL", () => "blob:parcels", URL);
    stub("revokeObjectURL", (url: string) => revoked.push(url), URL);
    stub("setTimeout", (run: () => void, delay: number) => {
      timers.push(delay);
      run();
    });

    downloadFile(CSV);

    assert.deepEqual(clicked, ["parcels-2026-12-17.csv"]);
    assert.equal(anchor.href, "blob:parcels");
    assert.deepEqual(timers, [REVOKE_AFTER]);
    assert.deepEqual(revoked, ["blob:parcels"]);
  });
});

describe("the export dialog", () => {
  test("asks for the file of its choices, and again when one changes", async () => {
    const { host, pending } = await opened();
    assert.deepEqual(pending.map((p) => p.message), [
      { type: "parcels/export", format: "csv", separator: host._separator, archived: true },
    ]);
    assert.match(renderText(host.renderContent()), new RegExp(STRINGS.exportPreparing));
    pending[0]?.resolve(answer(CSV));
    await flush();
    assert.deepEqual(host._file, CSV);
    assert.match(renderText(host.renderContent()), /1 parcel/);

    const choose = listener(host.renderContent(), "data-choice=format:json", "change");
    (choose as () => void).call(host);
    await flush();
    assert.equal(pending[1]?.message.format, "json");
    assert.equal(host._file, null);
  });

  test("keeps only the answer for the latest choices", async () => {
    const { host, pending } = await opened();
    const archived = listener(host.renderContent(), "data-archived", "change");
    (archived as (event: Event) => void).call(host, {
      currentTarget: { checked: false },
    } as unknown as Event);
    await flush();
    assert.equal(pending[1]?.message.archived, false);

    pending[1]?.resolve(answer({ ...CSV, count: 0 }));
    pending[0]?.resolve(answer(CSV));
    await flush();
    assert.equal(host._file?.count, 0);
  });

  test("copies the text without the byte order mark where the page may copy", async () => {
    const copied: string[] = [];
    stub("clipboard", { writeText: async (text: string) => void copied.push(text) }, navigator);
    const { host, pending } = await opened();
    pending[0]?.resolve(answer(CSV));
    await flush();
    const content = host.renderContent();
    assert.equal(listener(content, "data-share"), undefined);

    await (listener(content, "data-copy") as () => Promise<void>).call(host);

    assert.deepEqual(copied, [CSV.content.slice(1)]);
    assert.equal(host._outcome, "copied");
  });

  test("shares the file where the browser can, as the iPhone app", async () => {
    const shared: unknown[] = [];
    stub("canShare", () => true, navigator);
    stub("share", async (data: unknown) => void shared.push(data), navigator);
    const { host, pending } = await opened();
    pending[0]?.resolve(answer(CSV));
    await flush();
    const content = host.renderContent();
    assert.equal(listener(content, "data-copy"), undefined);

    await (listener(content, "data-share") as () => Promise<void>).call(host);

    const [data] = shared as { files: File[]; title: string }[];
    assert.equal(data?.title, CSV.filename);
    assert.equal(data?.files[0]?.name, CSV.filename);
    const bytes = new Uint8Array((await data?.files[0]?.arrayBuffer()) ?? new ArrayBuffer(0));
    // The byte order mark, then the CSV, as the download has them.
    assert.deepEqual(Array.from(bytes.subarray(0, 3)), [0xef, 0xbb, 0xbf]);
    assert.equal(new TextDecoder().decode(bytes), CSV.content.slice(1));
    assert.equal(host._outcome, "shared");
  });

  test("shows the text to select where the page can't copy, as on plain http", async () => {
    stub("clipboard", { writeText: async () => undefined }, navigator);
    stub("isSecureContext", false);
    const { host, pending } = await opened();
    pending[0]?.resolve(answer(CSV));
    await flush();
    const content = host.renderContent();
    assert.equal(listener(content, "data-copy"), undefined);
    assert.equal(listener(content, "data-share"), undefined);

    (listener(content, "data-show-text") as () => void).call(host);

    const text = renderText(host.renderContent());
    assert.match(text, /<textarea id="export-text" class="export-text" readonly rows="8" data-text/);
    assert.match(text, /aria-expanded="true"/);
  });

  test("offers Share and Copy together where both work", async () => {
    stub("clipboard", { writeText: async () => undefined }, navigator);
    stub("isSecureContext", true);
    stub("canShare", () => true, navigator);
    const { host, pending } = await opened();
    pending[0]?.resolve(answer(CSV));
    await flush();
    const content = host.renderContent();
    assert.equal(typeof listener(content, "data-share"), "function");
    assert.equal(typeof listener(content, "data-copy"), "function");
    assert.equal(listener(content, "data-show-text"), undefined);
  });

  test("says when the file couldn't be made", async () => {
    const { host, pending } = await opened();
    pending[0]?.resolve({ nothing: true });
    await flush();
    assert.equal(host._error, STRINGS.exportFailed);
    assert.equal(host._file, null);
  });
});
