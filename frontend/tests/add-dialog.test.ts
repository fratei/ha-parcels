import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import { ParcelsAddDialog } from "../src/add-dialog.ts";
import { STRINGS } from "../src/strings.ts";
import { flush } from "./helpers.ts";
import { renderText } from "./render.ts";

interface AddHost {
  hass: unknown;
  renderRoot: unknown;
  _form: Record<string, unknown>;
  _open: boolean;
  open(returnFocus: null): Promise<void>;
  renderContent(): unknown;
  _submit(event: Event): void;
}

/** The dialog, open, after adding a number; `parcels.add` answers with `response`. */
async function added(response: unknown): Promise<{ host: AddHost; calls: unknown[][] }> {
  const host = new ParcelsAddDialog() as unknown as AddHost;
  const calls: unknown[][] = [];
  host.hass = {
    callService: (...args: unknown[]) => {
      calls.push(args);
      return Promise.resolve({ response });
    },
  };
  const element = { open: false, showModal: () => (element.open = true), close: () => (element.open = false) };
  host.renderRoot = {
    querySelector: (selector: string) => (selector === "dialog" ? element : { focus() {} }),
  };
  Object.defineProperty(host, "isConnected", { value: true });
  Object.defineProperty(host, "updateComplete", { value: Promise.resolve(true) });
  void host.open(null);
  await flush();
  host._form = { tracking_number: "RR123456785PT", carrier: "", merchant: "", private: true };
  host._submit({ preventDefault() {} } as Event);
  await flush();
  return { host, calls };
}

describe("the add dialog", () => {
  test("says a number already tracked stays as it is, and stays open (#33)", async () => {
    const { host, calls } = await added({ parcel_id: "p1", already_tracked: true });

    assert.deepEqual(calls, [
      ["parcels", "add", { tracking_number: "RR123456785PT", private: true }, undefined, false, true],
    ]);
    assert.equal(host._open, true);
    const html = renderText(host.renderContent());
    assert.match(html, /<div class="dialog-status" role="status"> <div class="alert" data-add-notice>/);
    assert.ok(html.includes(STRINGS.addAlreadyTracked));
    assert.equal(STRINGS.addAlreadyTracked, "This number is already tracked; it stays as it is.");
    assert.match(html, /data-add-done[^>]*>\s*Close/);
    assert.doesNotMatch(html, new RegExp(`>\\s*${STRINGS.addSubmit}\\s*<`));
  });

  test("closes once it adds a parcel", async () => {
    const { host } = await added({ parcel_id: "p1", already_tracked: false });

    assert.equal(host._open, false);
  });
});
