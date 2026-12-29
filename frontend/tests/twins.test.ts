import assert from "node:assert/strict";
import { describe, test } from "node:test";

import { renderChip, type ChipOptions } from "../src/chip.ts";
import type { LocaleOptions } from "../src/format.ts";
import { resultDetail } from "../src/search.ts";
import { twinTags } from "../src/twins.ts";
import { makeParcel } from "./helpers.ts";
import { renderText } from "./render.ts";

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

function order(id: string, number: string, overrides = {}) {
  return makeParcel({
    id,
    merchant: "Amazon",
    carrier: "correos_express",
    order_numbers: [number],
    items: ["Escova de dentes elétrica Exemplo"],
    ...overrides,
  });
}

describe("twinTags (#49)", () => {
  test("tells two orders of the same product apart by their order's end", () => {
    const first = order("p1", "171-0000001-0012345");
    const second = order("p2", "171-0000002-0067890");
    const other = order("p3", "171-0000003-0011111", { items: ["Capa de telemóvel"] });
    const tags = twinTags([first, second, other].map((parcel) => ({ parcel })));
    assert.deepEqual(
      [...tags],
      [
        ["p1", "Order\u00a0…12345"],
        ["p2", "Order\u00a0…67890"],
      ],
    );
  });

  test("uses the tracking number's end when their orders end alike", () => {
    const first = order("p1", "171-0000001-0012345", { tracking_number: "3230007200000101" });
    const second = order("p2", "171-0000002-0012345", { tracking_number: "3230007200000202" });
    const tags = twinTags([{ parcel: first }, { parcel: second }]);
    assert.deepEqual(
      [...tags],
      [
        ["p1", "No.\u00a0…00101"],
        ["p2", "No.\u00a0…00202"],
      ],
    );
  });

  test("gives nothing to rows that don't read the same, nor to private parcels of others", () => {
    const first = order("p1", "171-0000001-0012345");
    const restricted = order("p2", "171-0000002-0067890", { restricted: true });
    assert.equal(twinTags([{ parcel: first }, { parcel: restricted }]).size, 0);
    assert.equal(twinTags([{ parcel: first }]).size, 0);
  });

  test("shows on the chip, its items taking the ellipsis, and in its name", () => {
    const parcel = order("p1", "171-0000001-0012345");
    const text = renderText(renderChip(parcel, { ...OPTIONS, tag: "Order\u00a0…12345" }));
    assert.match(
      text,
      /<span class="chip-items orders"><span class="chip-orders">Escova de dentes elétrica Exemplo<\/span><span class="chip-more" data-tag>· Order …12345<\/span><\/span>/,
    );
    assert.match(text, /aria-label="[^"]*Escova de dentes elétrica Exemplo, Order …12345/);
    assert.doesNotMatch(renderText(renderChip(parcel, OPTIONS)), /…12345/);
  });

  test("follows a search result's items", () => {
    const parcel = order("p1", "171-0000001-0012345");
    assert.equal(resultDetail(parcel), "Escova de dentes elétrica Exemplo");
    assert.equal(
      resultDetail(parcel, "Order\u00a0…12345"),
      "Escova de dentes elétrica Exemplo · Order\u00a0…12345",
    );
    const unknown = order("p2", "171-0000002-0067890", {
      items: [],
      tracking_number: "RR123456785PT",
    });
    assert.equal(resultDetail(unknown, "Order\u00a0…67890"), "No.\u00a0…785PT · Order\u00a0…67890");
    assert.equal(resultDetail(unknown, "No.\u00a0…785PT"), "No.\u00a0…785PT");
  });
});
