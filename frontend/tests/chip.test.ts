import assert from "node:assert/strict";
import { describe, test } from "node:test";

import { renderChip, type ChipOptions } from "../src/chip.ts";
import type { LocaleOptions } from "../src/format.ts";
import type { Concern, Parcel } from "../src/types.ts";
import { makeParcel } from "./helpers.ts";
import { listener, renderText } from "./render.ts";

const GB: LocaleOptions = { language: "en-GB", hour12: false, timeZone: "Europe/Lisbon" };
const ignore = (): void => {};
const OPTIONS: ChipOptions = {
  locale: GB,
  onOpen: ignore,
  onUndoMerge: ignore,
  onKeepMerge: ignore,
  onUndoInferred: ignore,
  onKeepInferred: ignore,
};

function concern(overrides: Partial<Concern>): Concern {
  return {
    reason: "late",
    expected: null,
    since: false,
    days: null,
    last_news: null,
    window_start: null,
    window_end: null,
    at: null,
    ...overrides,
  };
}

function chip(overrides: Partial<Parcel>): string {
  return renderText(renderChip(makeParcel(overrides), OPTIONS));
}

describe("renderChip", () => {
  test("shows a missed delivery waiting at a point as a pickup", () => {
    const parcel = makeParcel({
      merchant: "Loja Exemplo",
      carrier: "ctt",
      status: "attempted",
      waiting: true,
      pickup_point: "Loja CTT Avenidas Novas, Rua Exemplo 1",
    });
    const placement = { kind: "pickup", from: "2026-12-12", to: "2026-12-13" } as const;
    const text = renderText(
      renderChip(parcel, { ...OPTIONS, placement, showStatus: true, statusIcon: true }),
    );
    assert.match(text, /--chip-color: var\(--purple-color, #926bc7\)/);
    assert.match(text, /<ha-icon class="status-icon" icon="mdi:storefront" aria-hidden="true">/);
    // One line on the cards; its name and the details say it was missed.
    assert.match(
      text,
      /<span class="chip-meta">CTT · Waiting for pickup at Loja CTT Avenidas Novas<\/span>/,
    );
    assert.match(
      text,
      /aria-label="Loja Exemplo, carrier CTT, waiting for pickup at Loja CTT Avenidas Novas since Sat 12 Dec, after a missed delivery"/,
    );
    assert.doesNotMatch(text, /Delivery attempted|alert-circle/);

    // A missed delivery with a next attempt is still one.
    const missed = renderText(
      renderChip({ ...parcel, waiting: false }, { ...OPTIONS, showStatus: true, statusIcon: true }),
    );
    assert.match(missed, /--chip-color: var\(--error-color, #db4437\)/);
    assert.match(missed, /CTT · Delivery attempted/);
  });

  test("titles a Parcel-app parcel without a shop with its name", () => {
    const text = chip({ name: "Oak shelf", carrier: "ups" });
    assert.match(text, /<span class="chip-title">Oak shelf<\/span>/);
    assert.match(text, /aria-label="Oak shelf, carrier UPS, In transit"/);
  });

  test("says the seller isn't known only without a shop or a name", () => {
    assert.match(chip({ carrier: "ups" }), /<span class="chip-title unknown">Unknown seller<\/span>/);
    assert.match(
      chip({ merchant: "Example Shop", name: "Oak shelf" }),
      /<span class="chip-title">Example Shop<\/span>/,
    );
    assert.match(
      chip({ name: "Oak shelf", restricted: true }),
      /<span class="chip-title">Private parcel<\/span>/,
    );
  });

  test("keeps a box's other orders on its line when the names are cut (#48)", () => {
    const html = chip({
      merchant: "Amazon",
      name: "3 orders: Escova de dentes elétrica Exemplo; Capa para telemóvel Exemplo, azul; +1",
      carried_orders: 3,
    });
    assert.match(
      html,
      /<span class="chip-orders">3 orders: Escova de dentes elétrica Exemplo; Capa para telemóvel Exemplo, azul;<\/span><span class="chip-more">\+1<\/span>/,
    );
  });

  test("says first that a parcel is late, also to screen readers", () => {
    const parcel = makeParcel({ merchant: "Example Shop", carrier: "ups", window_start: "13:00", window_end: "15:00" });
    const placement = { kind: "late", from: "2026-07-15", to: "2026-07-15", expected: "2026-07-14" } as const;
    const text = renderText(renderChip(parcel, { ...OPTIONS, placement }));
    assert.match(text, /<div class="chip late attention"/);
    assert.match(
      text,
      /<span class="chip-text"> <span class="chip-flag">Late · expected Tue 14<\/span> <span class="chip-title">Example Shop</,
    );
    assert.match(text, /aria-label="Late, expected Tue 14, Example Shop, carrier UPS, In transit"/);
    assert.doesNotMatch(text, /13:00/);
    const onTime = renderText(renderChip(parcel, { ...OPTIONS, placement: { kind: "eta", from: "2026-07-15", to: "2026-07-15" } }));
    assert.match(onTime, /<div class="chip"/);
    assert.doesNotMatch(onTime, /chip-flag|Late/);
  });

  test("says first why a parcel needs attention, a box's first reason", () => {
    const stuck = makeParcel({
      id: "a",
      merchant: "Example Shop",
      carrier: "dpd",
      shipment_group: "a",
      attention: [concern({ reason: "delayed" })],
    });
    const quiet = makeParcel({ ...stuck, id: "b", attention: [concern({ reason: "stuck", days: 5 })] });
    const text = renderText(renderChip(stuck, { ...OPTIONS, members: [stuck, quiet] }));
    assert.match(text, /<div class="chip attention"/);
    assert.match(text, /<span class="chip-flag">No news for 5 working days<\/span>/);
    assert.match(text, /aria-label="No news for 5 working days, Example Shop, 2 packages, carrier DPD, In transit"/);
    assert.match(renderText(renderChip(stuck, OPTIONS)), /<span class="chip-flag">Delayed<\/span>/);
  });
});

describe("a chip whose shop shipped without a tracking number", () => {
  const ORDER_PAGE = "https://shop.example/orders/A100/status";
  const awaiting = makeParcel({
    id: "p3",
    merchant: "Example Shop",
    status: "shipped",
    awaiting_number: true,
    order_link: ORDER_PAGE,
  });

  test("has a note with the shop's order page and Add tracking number", () => {
    const text = renderText(renderChip(awaiting, { ...OPTIONS, onAddNumber: ignore }));
    assert.match(
      text,
      /<div class="merge-note" data-awaiting-number> <ha-icon icon="mdi:barcode-off" aria-hidden="true"><\/ha-icon> <span class="merge-label">No tracking number from the shop<\/span>/,
    );
    assert.ok(
      text.includes(
        `<a class="link-btn" href="${ORDER_PAGE}" target="_blank" rel="noopener noreferrer" aria-label="Open the order page of Example Shop (opens in a new tab)">Open order page</a>`,
      ),
    );
    assert.match(text, /<button type="button" class="link-btn" aria-label="Add a tracking number to Example Shop"> Add tracking number <\/button>/);
    assert.match(text, /aria-label="Example Shop, carrier not known yet, Shipped, no tracking number from the shop"/);
  });

  test("its Add tracking number opens that package's number form", () => {
    const opened: [string, unknown][] = [];
    const chip = renderChip(awaiting, {
      ...OPTIONS,
      onAddNumber: (parcel, opener) => opened.push([parcel.id, opener]),
    });
    const add = listener(chip, "Add a tracking number to Example Shop");
    assert.equal(typeof add, "function");
    const button = { name: "add" };
    (add as (event: unknown) => void)({ currentTarget: button });
    assert.deepEqual(opened, [["p3", button]]);
  });

  test("links only to a safe order page, and offers Add only where the card handles it", () => {
    for (const order_link of [null, "javascript:alert(1)"]) {
      const text = renderText(renderChip({ ...awaiting, order_link }, { ...OPTIONS, onAddNumber: ignore }));
      assert.match(text, /No tracking number from the shop/);
      assert.doesNotMatch(text, /<a |Open order page/);
      assert.match(text, /Add tracking number/);
    }
    const text = renderText(renderChip(awaiting, OPTIONS));
    assert.match(text, /No tracking number from the shop/);
    assert.doesNotMatch(text, /Add tracking number/);
  });

  test("has no note once it has a number, nor on someone's private parcel", () => {
    const numbered = { ...awaiting, awaiting_number: false, tracking_number: "1Z999AA10123456784" };
    const restricted = { ...awaiting, restricted: true };
    for (const parcel of [numbered, restricted]) {
      const text = renderText(renderChip(parcel, { ...OPTIONS, onAddNumber: ignore }));
      assert.doesNotMatch(text, /data-awaiting-number|No tracking number|no tracking number|Open order page/);
    }
  });
});
