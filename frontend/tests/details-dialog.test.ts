import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import type { TemplateResult } from "lit";

import {
  ParcelsDetailsDialog,
  type DetailsOpenOptions,
} from "../src/details-dialog.ts";
import type { LocaleOptions } from "../src/format.ts";
import { TEST_EMAIL_EVENT } from "../src/dialog-base.ts";
import { normalizeDetails, normalizeSnapshot } from "../src/normalize.ts";
import type { TestEmailRequest } from "../src/test-email-dialog.ts";
import type {
  Concern,
  Estimate,
  Parcel,
  ParcelDetails,
  Snapshot,
  TimelineEntry,
} from "../src/types.ts";
import { flush, makeParcel } from "./helpers.ts";
import { listener, renderText } from "./render.ts";

interface DetailsHost {
  hass: unknown;
  snapshot: Snapshot | null;
  renderRoot: unknown;
  _open: boolean;
  _busy: boolean;
  _parcelId: string | null;
  _details: ParcelDetails | null;
  _mode: string;
  _numberForm: string;
  _numberError: string | null;
  _error: string | null;
  open(
    parcelId: string,
    returnFocus: null,
    options?: DetailsOpenOptions,
  ): Promise<void>;
  _renderBody(parcel: Parcel | null): TemplateResult;
  _renderView(parcel: Parcel): TemplateResult;
  _renderActions(parcel: Parcel): TemplateResult;
  _renderStatus(): TemplateResult;
  _renderTimeline(timeline: readonly TimelineEntry[]): TemplateResult;
  locale: LocaleOptions;
  _undoDelivery(): void;
  _unarchive(): void;
  _undoMerge(): void;
  _undoHandMerge(): void;
  _keepMerge(): void;
  _keepInferred(): void;
  _addNumber(): void;
  _onNumberInput(event: Event): void;
  _saveNumber(event: Event): void;
  _startMerge(): void;
  _merge(): void;
  _mergeTarget: string;
  _mergeAsk: boolean;
  _mergeAskedAt: number;
  _hadFocus: boolean;
  willUpdate(changed: Map<string, unknown>): void;
  updated(changed: Map<string, unknown>): void;
}

const MARKED = makeParcel({
  id: "p1",
  merchant: "Example Shop",
  status: "delivered",
  delivered_at: "2030-03-04T10:42:00+00:00",
  delivered_by_hand: true,
});

function dialog(parcel: Parcel = MARKED): DetailsHost {
  const host = new ParcelsDetailsDialog() as unknown as DetailsHost;
  host.snapshot = normalizeSnapshot({ parcels: [] });
  host.snapshot = { ...host.snapshot, parcels: [parcel] };
  host._parcelId = parcel.id;
  return host;
}

describe("a parcel's pages", () => {
  const TRACKING = "https://tracking.dpd.pt/pt?reference=01234567890128";
  const MANAGE = "https://www.dpdgroup.com/pt/mydpd/";
  const ORDER =
    "https://www.amazon.es/your-orders/order-details?orderID=302-1234567-1234567";
  const ORDERS = "https://www.leroymerlin.pt/area-de-cliente/seguir-encomenda/";
  const LINKED = makeParcel({
    id: "p1",
    merchant: "Amazon",
    carrier: "dpd",
    carrier_name: "DPD",
    tracking_number: "01234567890128",
    tracking_url: TRACKING,
    manage_url: MANAGE,
    live_url: MANAGE,
    order_numbers: ["302-1234567-1234567"],
    order_links: [
      { url: ORDER, order: "302-1234567-1234567" },
      { url: ORDERS, order: null },
    ],
  });

  test("open the carrier's change page and the shop's orders, in new tabs", () => {
    const html = renderText(dialog(LINKED)._renderView(LINKED));
    assert.match(
      html,
      new RegExp(
        `href="${MANAGE}" target="_blank" rel="noopener noreferrer" data-manage`,
      ),
    );
    // The live map is myDPD's page too: one link for both.
    assert.doesNotMatch(html, /data-live/);
    assert.match(
      html,
      /302-1234567-1234567\s*<a class="link" href="[^"]+orderID=302-1234567-1234567"[^>]*>\s*Open order/,
    );
    assert.match(
      html,
      new RegExp(`href="${ORDERS}"[^>]*>\\s*Open your orders`),
    );
  });

  test("name each order's link with its number", () => {
    const html = renderText(dialog(LINKED)._renderView(LINKED));
    assert.match(
      html,
      /Open order<span class="sr-only">(?:<!--[^>]*-->)* 302-1234567-1234567(?:<!--[^>]*-->)* \(opens in a new tab\)/,
    );
  });

  test("a page that is the tracking page isn't repeated", () => {
    const same = {
      ...LINKED,
      manage_url: TRACKING,
      live_url: TRACKING,
      order_links: [],
    };
    const html = renderText(dialog(same)._renderView(same));
    assert.doesNotMatch(html, /data-manage|data-live|data-order-link/);
    assert.match(html, /302-1234567-1234567/);
  });

  test("someone else's private parcel shows none", () => {
    const hidden = { ...LINKED, restricted: true };
    const html = renderText(dialog(hidden)._renderView(hidden));
    assert.doesNotMatch(
      html,
      /data-manage|data-live|data-order-link|amazon\.es|dpdgroup/,
    );
  });
});

describe("a parcel archived as not for this home", () => {
  const NOT_MINE = makeParcel({
    id: "p1",
    merchant: "Example Shop",
    archived: true,
    not_mine: true,
  });

  test("is brought back through parcels.unarchive", async () => {
    const host = dialog(NOT_MINE);
    const html = renderText(host._renderView(NOT_MINE));
    assert.match(
      html,
      /Archived as not for this home, with a notification's Not mine button\./,
    );
    assert.match(
      html,
      /data-unarchive aria-label="Undo archiving Example Shop as not mine"/,
    );
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    host._open = true;
    const undo = listener(host._renderView(NOT_MINE), "data-unarchive");
    assert.equal(undo, host._unarchive);
    (undo as () => void).call(host);
    await Promise.resolve();
    assert.deepEqual(calls, [
      ["parcels", "unarchive", { parcel_id: "p1" }, undefined, false],
    ]);
  });

  test("isn't offered for a parcel archived otherwise, nor on someone's private parcel", () => {
    for (const parcel of [
      { ...NOT_MINE, not_mine: false },
      { ...NOT_MINE, restricted: true },
    ]) {
      assert.doesNotMatch(
        renderText(dialog(parcel)._renderView(parcel)),
        /data-unarchive/,
      );
    }
  });
});

describe("a delivery marked by hand", () => {
  test("can be undone from the parcel's details", () => {
    const html = renderText(dialog()._renderView(MARKED));
    assert.match(
      html,
      /Marked delivered by hand\. Undo if it hasn't arrived\./,
    );
    assert.match(
      html,
      /<button type="button" class="btn" data-undo-delivered aria-label="Undo marking Example Shop delivered" aria-disabled="false"> Undo <\/button>/,
    );
  });

  test("Undo waits for the action in progress", () => {
    const host = dialog();
    host._busy = true;
    assert.match(
      renderText(host._renderView(MARKED)),
      /data-undo-delivered [^>]*aria-disabled="true"/,
    );
  });

  test("takes the delivery back through parcels.undo_delivery", async () => {
    const host = dialog();
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    host._open = true;
    const undo = listener(host._renderView(MARKED), "data-undo-delivered");
    assert.equal(undo, host._undoDelivery);
    (undo as () => void).call(host);
    await Promise.resolve();
    assert.deepEqual(calls, [
      ["parcels", "undo_delivery", { parcel_id: "p1" }, undefined, false],
    ]);
  });

  test("isn't offered for a reported or an inferred delivery, nor on someone's private parcel", () => {
    const reported = { ...MARKED, delivered_by_hand: false };
    const inferred = {
      ...reported,
      inferred: true,
      inferred_reason: "shop" as const,
    };
    const restricted = { ...MARKED, restricted: true };
    for (const parcel of [reported, restricted]) {
      const html = renderText(dialog(parcel)._renderView(parcel));
      assert.doesNotMatch(html, /data-undo-delivered|Marked delivered by hand/);
    }
    const html = renderText(dialog(inferred)._renderView(inferred));
    assert.doesNotMatch(html, /data-undo-delivered|Marked delivered by hand/);
    assert.match(
      html,
      /aria-label="Undo the inferred delivery of Example Shop"/,
    );
  });

  test("shares its Undo with an inferred delivery", () => {
    const inferred = {
      ...MARKED,
      delivered_by_hand: false,
      inferred: true,
      inferred_reason: "shop" as const,
    };
    const host = dialog(inferred);
    const view = host._renderView(inferred);
    assert.equal(
      listener(view, "Undo the inferred delivery of Example Shop"),
      host._undoDelivery,
    );
    assert.equal(
      listener(view, "Keep the inferred delivery of Example Shop"),
      host._keepInferred,
    );
  });
});

describe("a delivery only the shop's news of its order told", () => {
  const TOLD = makeParcel({
    id: "p1",
    merchant: "Example Shop",
    carrier: "paack",
    tracking_number: "40000000001200100033",
    status: "delivered",
    delivered_at: "2030-03-04T13:04:00+00:00",
    delivered_by_shop: "Zara",
  });

  test("names the shop, and Undo says it hasn't come", async () => {
    const host = dialog(TOLD);
    const html = renderText(host._renderView(TOLD));
    assert.match(
      html,
      /Zara said the order was delivered; the carrier hasn't\. Undo if it hasn't arrived\./,
    );
    assert.match(
      html,
      /<button type="button" class="btn" data-undo-shop-delivered aria-label="Undo the delivery Zara reported for Example Shop" aria-disabled="false"> Undo <\/button>/,
    );
    assert.doesNotMatch(html, /Marked delivered by hand/);
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    host._open = true;
    const undo = listener(host._renderView(TOLD), "data-undo-shop-delivered");
    assert.equal(undo, host._undoDelivery);
    (undo as () => void).call(host);
    await Promise.resolve();
    assert.deepEqual(calls, [
      ["parcels", "undo_delivery", { parcel_id: "p1" }, undefined, false],
    ]);
  });

  test("isn't offered once something else says it came, nor on someone's private parcel", () => {
    for (const parcel of [
      { ...TOLD, delivered_by_shop: null },
      { ...TOLD, restricted: true },
    ]) {
      assert.doesNotMatch(
        renderText(dialog(parcel)._renderView(parcel)),
        /data-shop-delivered|said the order was delivered/,
      );
    }
  });
});

describe("an automatic merge", () => {
  const merged = makeParcel({
    id: "p2",
    merchant: "Example Shop",
    status: "delivered",
    auto_merged: {
      origin: "o2",
      at: "2030-03-04T10:42:00+00:00",
      reason: "same_order",
      parts: [],
    },
  });

  function loaded(parcelId: string, differ: boolean): ParcelDetails | null {
    return normalizeDetails({
      parcel: { id: parcelId },
      merged_items_differ: differ,
    });
  }

  test("says when its e-mails list different items", () => {
    const host = dialog(merged);
    const plain =
      /Merged automatically \(same order\)\. Check that it's one parcel\./;
    assert.match(renderText(host._renderView(merged)), plain);
    host._details = loaded("p2", false);
    assert.match(renderText(host._renderView(merged)), plain);
    host._details = loaded("p2", true);
    assert.match(
      renderText(host._renderView(merged)),
      /Merged automatically \(same order\), though its e-mails list different items\. Check that it's one parcel\./,
    );
    const unknown = {
      ...merged,
      auto_merged: {
        origin: "o2",
        at: "2030-03-04T10:42:00+00:00",
        reason: "",
        parts: [],
      },
    };
    assert.match(
      renderText(host._renderView(unknown)),
      /Merged automatically, though its e-mails list different items\. Check that it's one parcel\./,
    );
  });

  test("goes by the details of the parcel shown", () => {
    const host = dialog(merged);
    host._details = loaded("p1", true);
    assert.doesNotMatch(
      renderText(host._renderView(merged)),
      /different items/,
    );
  });

  test("says when its Undo worked, as the notice goes with the merge", async () => {
    const host = dialog(merged);
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    host._open = true;
    const undo = listener(
      host._renderView(merged),
      "Undo the automatic merge of Example Shop",
    );
    assert.equal(undo, host._undoMerge);
    (undo as () => void).call(host);
    assert.doesNotMatch(renderText(host._renderStatus()), /Merge undone/);
    await flush();
    assert.deepEqual(calls, [
      ["parcels", "undo_merge", { parcel_id: "p2", by_hand: false }, undefined, false],
    ]);
    assert.match(
      renderText(host._renderStatus()),
      /role="status"> <div class="alert" data-origin-notice tabindex="-1">.*Merge undone\./,
    );
  });

  for (const [first, call] of [
    ["Undo", ["parcels", "undo_merge", { parcel_id: "p2", by_hand: false }, undefined, false]],
    [
      "Keep",
      [
        "parcels",
        "update",
        { parcel_id: "p2", confirm_merge: true },
        undefined,
        false,
      ],
    ],
  ] as const) {
    test(`waits after its ${first} worked, until the parcel shown loses the merge`, async () => {
      const host = dialog(merged);
      const calls: unknown[][] = [];
      host.hass = {
        callService: async (...args: unknown[]) => {
          calls.push(args);
        },
      };
      host._open = true;
      (first === "Undo" ? host._undoMerge : host._keepMerge).call(host);
      await flush();
      host._undoMerge();
      host._keepMerge();
      await flush();
      assert.deepEqual(calls, [call]);
      assert.equal(
        /Merge undone\./.test(renderText(host._renderStatus())),
        first === "Undo",
      );
      const view = renderText(host._renderView(merged));
      for (const label of ["Undo", "Keep"]) {
        assert.match(
          view,
          new RegExp(
            `aria-label="${label} the automatic merge of Example Shop" aria-disabled="true"`,
          ),
        );
      }
      const later = {
        ...merged,
        auto_merged: {
          origin: "o3",
          at: "2030-03-05T09:00:00+00:00",
          reason: "relay",
          parts: [],
        },
      };
      host.snapshot = { ...(host.snapshot as Snapshot), parcels: [later] };
      assert.match(
        renderText(host._renderView(later)),
        /aria-label="Undo the automatic merge of Example Shop" aria-disabled="false"/,
      );
    });
  }

  test("once undone, focus goes to the Undo of merges by hand, else the message (#49 review 5)", async () => {
    for (const [gone, expected] of [
      [[], "dialog [data-undo-hand-merge]"],
      [["data-undo-hand-merge"], "dialog [data-origin-notice]"],
    ] as const) {
      const host = dialog(merged);
      host.hass = { callService: async () => undefined };
      host._open = true;
      const focused = watchFocus(host, gone);
      host._undoMerge();
      await flush();
      assert.deepEqual(focused, [expected]);
    }
  });

  test("once its Undo is in, an update that takes away what has focus sends it on, not to ✕ (#49 review 5)", async () => {
    const host = dialog(merged);
    host.hass = { callService: async () => undefined };
    host._open = true;
    const focused = watchFocus(host);
    host._undoMerge();
    await flush();
    assert.deepEqual(focused, ["dialog [data-undo-hand-merge]"]);
    // A second tap focused this Undo again, and the update took it away.
    Object.defineProperty(host, "shadowRoot", { value: { activeElement: null } });
    host._hadFocus = true;
    host.updated(new Map());
    assert.deepEqual(focused, ["dialog [data-undo-hand-merge]", "dialog [data-undo-hand-merge]"]);
  });

  test("says nothing when its Undo fails", async () => {
    const host = dialog(merged);
    host.hass = {
      callService: async () => {
        throw new Error("Not merged");
      },
    };
    host._open = true;
    host._undoMerge();
    await flush();
    assert.doesNotMatch(renderText(host._renderStatus()), /Merge undone/);
    assert.match(
      renderText(host._renderView(merged)),
      /aria-label="Undo the automatic merge of Example Shop" aria-disabled="false"/,
    );
  });
});

describe("a merge by hand", () => {
  const merged = makeParcel({
    id: "p2",
    merchant: "Example Shop",
    status: "in_transit",
    hand_merged: { at: "2030-03-04T10:42:00+00:00", parcels: 2, parts: [["o2"], ["o3"]] },
  });

  test("says what was merged in, and Undo takes it apart (#49)", async () => {
    const host = dialog(merged);
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    host._open = true;
    const view = host._renderView(merged);
    assert.match(renderText(view), /You merged 2 parcels into this one\./);
    assert.doesNotMatch(renderText(view), /Merged automatically/);
    const undo = listener(view, "Undo: take 2 parcels out of Example Shop");
    assert.equal(undo, host._undoHandMerge);
    (undo as () => void).call(host);
    await flush();
    host._undoHandMerge();
    await flush();
    assert.deepEqual(calls, [
      ["parcels", "undo_merge", { parcel_id: "p2", by_hand: true }, undefined, false],
    ]);
    assert.match(renderText(host._renderStatus()), /Merge undone\./);
    assert.match(
      renderText(host._renderView(merged)),
      /aria-label="Undo: take 2 parcels out of Example Shop" aria-disabled="true"/,
    );
    const one = {
      ...merged,
      hand_merged: { at: "2030-03-04T11:00:00+00:00", parcels: 1, parts: [["o2"]] },
    };
    assert.match(renderText(host._renderView(one)), /You merged another parcel into this one\./);
  });

  test("isn't shown to someone who may not see the parcel's e-mails", () => {
    const host = dialog(merged);
    assert.doesNotMatch(
      renderText(host._renderView({ ...merged, restricted: true })),
      /You merged/,
    );
  });

  test("once undone, focus goes to the other merge's Undo, else the message (#49 review 5)", async () => {
    for (const [gone, expected] of [
      [[], "dialog [data-undo-merge]"],
      [["data-undo-merge"], "dialog [data-origin-notice]"],
    ] as const) {
      const host = dialog(merged);
      host.hass = { callService: async () => undefined };
      host._open = true;
      const focused = watchFocus(host, gone);
      host._undoHandMerge();
      await flush();
      assert.deepEqual(focused, [expected]);
    }
  });
});

describe("a merge's parts (#51)", () => {
  const box = makeParcel({
    id: "p2",
    merchant: "Amazon",
    status: "out_for_delivery",
    auto_merged: {
      origin: "o2",
      at: "2030-03-04T10:42:00+00:00",
      reason: "amazon_tracking",
      parts: [["o2"], ["o3"]],
    },
  });
  const details = normalizeDetails({
    parcel: { id: "p2" },
    origins: [
      { id: "o1", tracking_number: "3230007200000101" },
      { id: "o2", order_numbers: ["405-1111111-0012345"], items: ["Cabo USB-C 2 m"] },
      { id: "o3", order_numbers: ["405-2222222-0067890"] },
    ],
  });

  test("each order has its Undo, next to Undo for all", async () => {
    const host = dialog(box);
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    host._open = true;
    assert.doesNotMatch(renderText(host._renderView(box)), /data-merge-parts/);
    host._details = details;
    const view = host._renderView(box);
    const text = renderText(view);
    assert.match(text, /data-merge-parts="auto" aria-label="Merged into this parcel"/);
    assert.match(text, /Cabo USB-C 2 m · Order …12345/);
    assert.match(text, /<span class="grow">Order …67890<\/span>/);
    assert.match(text, /Undo all/);
    const one = listener(view, "Undo: take Order\u00a0…67890 out of Amazon");
    (one as () => void).call(host);
    await flush();
    assert.deepEqual(calls, [
      [
        "parcels",
        "undo_merge",
        { parcel_id: "p2", by_hand: false, origins: ["o3"] },
        undefined,
        false,
      ],
    ]);
    assert.match(renderText(host._renderStatus()), /Taken out: Order …67890\./);
    // Until the details show it, the order taken out has no Undo of its own.
    const after = renderText(host._renderView(box));
    assert.doesNotMatch(after, /data-merge-parts/);
    assert.doesNotMatch(after, /Undo all/);
  });

  test("after one's Undo, focus goes to the next Undo, else the message, else Status (#49 review 5)", async () => {
    const undo = "Undo: take Cabo USB-C 2 m · Order\u00a0…12345 out of Amazon";
    const cases: [readonly string[], string][] = [
      [[], 'dialog [data-merge-parts="auto"] [data-undo-part="0"]'],
      [["data-undo-part"], "dialog [data-undo-merge]"],
      [["data-undo-part", "data-undo-merge"], "dialog [data-origin-notice]"],
      [["data-undo-part", "data-undo-merge", "data-origin-notice"], "dialog #status-title"],
    ];
    for (const [gone, expected] of cases) {
      const host = dialog(box);
      host.hass = { callService: async () => undefined };
      host._open = true;
      host._details = details;
      const focused = watchFocus(host, gone);
      (listener(host._renderView(box), undo) as () => void).call(host);
      await flush();
      assert.deepEqual(focused, [expected]);
    }
    // The last one shown: the one before it takes its place.
    const host = dialog(box);
    host.hass = { callService: async () => undefined };
    host._open = true;
    host._details = details;
    const focused = watchFocus(host, ['[data-undo-part="1"]']);
    (listener(host._renderView(box), "Undo: take Order\u00a0…67890 out of Amazon") as () => void).call(host);
    await flush();
    assert.deepEqual(focused, ['dialog [data-merge-parts="auto"] [data-undo-part="0"]']);
  });

  test("Undo all names how many parcels it takes out of the box (#49 review 5)", () => {
    const merged = {
      ...box,
      auto_merged: null,
      hand_merged: { at: "2030-03-04T10:42:00+00:00", parcels: 2, parts: [["o2"], ["o3"]] },
    };
    const host = dialog(merged);
    host._details = details;
    const text = renderText(host._renderView(merged));
    assert.match(text, /data-undo-hand-merge aria-label="Undo all: take 2 parcels out of Amazon"/);
    assert.match(text, /data-merge-parts="hand"/);
  });

  test("with one part left, its Undo still names it (#49 review 5)", async () => {
    const merged = {
      ...box,
      auto_merged: null,
      hand_merged: { at: "2030-03-04T10:42:00+00:00", parcels: 2, parts: [["o2"], ["o3"]] },
    };
    const host = dialog(merged);
    host.hass = { callService: async () => undefined };
    host._open = true;
    host._details = details;
    watchFocus(host);
    (listener(host._renderView(merged), "Undo: take Cabo USB-C 2 m · Order\u00a0…12345 out of Amazon") as () => void).call(host);
    await flush();
    const text = renderText(host._renderView(merged));
    assert.doesNotMatch(text, /data-merge-parts/);
    assert.match(text, /data-undo-hand-merge aria-label="Undo: take Order …67890 out of Amazon"/);
    const last = {
      ...merged,
      hand_merged: { at: "2030-03-04T11:00:00+00:00", parcels: 1, parts: [["o3"]] },
    };
    assert.match(
      renderText(host._renderView(last)),
      /data-undo-hand-merge aria-label="Undo: take Order …67890 out of Amazon"/,
    );
  });

  test("by hand, Undo of one parcel says so too", async () => {
    const merged = {
      ...box,
      auto_merged: null,
      hand_merged: { at: "2030-03-04T10:42:00+00:00", parcels: 2, parts: [["o2"], ["o3"]] },
    };
    const host = dialog(merged);
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    host._open = true;
    host._details = details;
    const one = listener(
      host._renderView(merged),
      "Undo: take Cabo USB-C 2 m · Order\u00a0…12345 out of Amazon",
    );
    (one as () => void).call(host);
    await flush();
    assert.deepEqual(calls, [
      [
        "parcels",
        "undo_merge",
        { parcel_id: "p2", by_hand: true, origins: ["o2"] },
        undefined,
        false,
      ],
    ]);
  });
});

describe("possible matches", () => {
  test("give the order's packages and other deliveries a hint each", () => {
    const delivery = makeParcel({
      id: "d1",
      merchant: "Example Shop",
      order_numbers: ["A100"],
      status: "delivered",
      delivered_at: "2030-03-04T15:00:00+00:00",
    });
    const relayed = makeParcel({
      id: "c1",
      carrier: "dhl",
      tracking_number: "JD000000000001",
      status: "delivered",
      delivered_at: "2030-03-04T13:00:00+00:00",
    });
    const sibling = makeParcel({
      id: "k1",
      merchant: "Example Shop",
      order_numbers: ["A100"],
      carrier: "dhl",
      tracking_number: "JD000000000002",
      status: "out_for_delivery",
    });
    const host = dialog(delivery);
    host.snapshot = {
      ...host.snapshot!,
      parcels: [delivery, relayed, sibling],
      merge_suggestions: [
        {
          id: "m1",
          reason: "relay",
          merchant: null,
          day: "2030-03-04",
          parcel: relayed,
          candidates: [delivery],
        },
        {
          id: "m2",
          reason: "same_order",
          merchant: "Example Shop",
          day: null,
          parcel: sibling,
          candidates: [delivery],
        },
      ],
    };
    const groups = renderText(host._renderView(delivery))
      .split('<p class="hint" id="')
      .slice(1);
    assert.equal(groups.length, 2);
    const ids = groups.map((group) => group.slice(0, group.indexOf('"')));
    assert.equal(new Set(ids).size, 2);
    groups.forEach((group, index) => {
      // Each list is named by its own hint, and each of its buttons described by it.
      const id = ids[index];
      assert.match(
        group,
        new RegExp(
          `^${id}">[^<]+</p> <ul class="possible-list" aria-labelledby="${id}">`,
        ),
      );
      assert.equal(group.split(`aria-describedby="${id}"`).length - 1, 2);
      assert.equal(group.split("aria-describedby=").length - 1, 2);
    });
    const relayGroup = groups.find((group) =>
      group.includes('data-possible="c1"'),
    );
    const orderGroup = groups.find((group) =>
      group.includes('data-possible="k1"'),
    );
    assert.match(
      relayGroup ?? "",
      /^[\w-]+">Not confirmed: the carrier's e-mails for this delivery don't name an order\./,
    );
    assert.doesNotMatch(relayGroup ?? "", /data-possible="k1"/);
    assert.match(
      orderGroup ?? "",
      /^[\w-]+">Not confirmed: both name the same order, which may come in more than one package\./,
    );
    assert.doesNotMatch(orderGroup ?? "", /data-possible="c1"/);
  });
});

describe("Merge with…", () => {
  const TODAY = "2030-03-04";
  const ctt = makeParcel({
    id: "p1",
    merchant: "Loja Cinco Exemplo",
    carrier: "ctt",
    tracking_number: "RR123456721PT",
    eta_start: TODAY,
    eta_end: TODAY,
  });
  const dpd = makeParcel({
    id: "p2",
    merchant: "Loja Cinco Exemplo",
    carrier: "dpd",
    tracking_number: "05347220000212",
    eta_start: "2030-03-05",
    eta_end: "2030-03-05",
  });
  const order = makeParcel({ id: "p3", merchant: "Loja Cinco Exemplo", eta_start: TODAY });

  function merging(target: string): { host: DetailsHost; calls: unknown[][] } {
    const host = dialog(ctt);
    host.snapshot = {
      ...host.snapshot!,
      parcels: [ctt, dpd, order],
      settings: { ...host.snapshot!.settings, today: TODAY, time_zone: "Europe/Lisbon" },
    };
    host.locale = { language: "en-GB", hour12: false, timeZone: "Europe/Lisbon" };
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    host._open = true;
    host._startMerge();
    host._mergeTarget = target;
    return { host, calls };
  }

  test("says why a parcel looks like another package, and asks before merging it (#45)", async () => {
    const { host, calls } = merging("p2");
    assert.match(
      renderText(host._renderBody(ctt)),
      /Another package: DPD …00212, due tomorrow/,
    );
    host._merge();
    await flush();
    assert.deepEqual(calls, []);
    assert.equal(host._mergeAsk, true);
    assert.match(
      renderText(host._renderBody(ctt)),
      /These look like two packages: CTT …721PT, due today, and DPD …00212, due tomorrow\. Merge anyway\? You can take it apart later with Split…/,
    );
    assert.match(renderText(host._renderActions(ctt)), /> Merge anyway </);
    host._mergeAskedAt -= 1000;
    host._merge();
    await flush();
    assert.deepEqual(calls, [
      ["parcels", "merge", { parcel_ids: ["p1", "p2"] }, undefined, false],
    ]);
  });

  test("a double press, by click or Enter, never answers the question (#45)", async () => {
    const { host, calls } = merging("p2");
    host._merge();
    host._merge();
    await flush();
    assert.deepEqual(calls, []);
    assert.equal(host._mergeAsk, true);
  });

  test("merges a parcel that may be the same package at once", async () => {
    const { host, calls } = merging("p3");
    const row = renderText(host._renderBody(ctt))
      .split('<label class="merge-option">')
      .find((option) => option.includes('value="p3"'));
    assert.ok(row);
    assert.doesNotMatch(row, /Another package/);
    host._merge();
    await flush();
    assert.deepEqual(calls, [
      ["parcels", "merge", { parcel_ids: ["p1", "p3"] }, undefined, false],
    ]);
  });
});

describe("Mark delivered", () => {
  test("is a secondary button, as it can be undone", () => {
    const parcel = makeParcel({
      id: "p1",
      merchant: "Example Shop",
      status: "out_for_delivery",
    });
    const html = renderText(dialog(parcel)._renderActions(parcel));
    assert.match(
      html,
      /<button type="button" class="btn" aria-disabled="false">[^<]*<ha-icon icon="mdi:check"/,
    );
    assert.doesNotMatch(html, /class="btn primary"/);
  });
});

describe("a package the shop shipped without a tracking number", () => {
  const ORDER_PAGE = "https://shop.example/orders/A100/status";
  const awaiting = makeParcel({
    id: "p3",
    merchant: "Example Shop",
    order_numbers: ["A100"],
    status: "shipped",
    awaiting_number: true,
    order_link: ORDER_PAGE,
  });

  /** The dialog with what saving needs: Home Assistant, whose calls are kept, and an open dialog. */
  function saving(): { host: DetailsHost; calls: unknown[][] } {
    const host = dialog(awaiting);
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    host._open = true;
    host._addNumber();
    return { host, calls };
  }

  function typed(host: DetailsHost, value: string): void {
    host._onNumberInput({ currentTarget: { value } } as unknown as Event);
  }

  function save(host: DetailsHost): void {
    host._saveNumber({ preventDefault: () => {} } as unknown as Event);
  }

  test("says so, with the shop's order page and a way to add the number", () => {
    const host = dialog(awaiting);
    const view = host._renderView(awaiting);
    const html = renderText(view);
    assert.match(
      html,
      /<div class="alert" data-awaiting-number> <ha-icon icon="mdi:barcode-off" aria-hidden="true"><\/ha-icon> <div class="grow"> <span>No tracking number from the shop\. Find it on the shop's order page, then add it here\.<\/span>/,
    );
    assert.ok(
      html.includes(
        `<a class="btn" href="${ORDER_PAGE}" target="_blank" rel="noopener noreferrer" aria-label="Open the order page of Example Shop (opens in a new tab)">`,
      ),
    );
    assert.match(
      html,
      /data-mode="number" aria-label="Add tracking number to Example Shop"> Add tracking number <\/button>/,
    );
    assert.equal(
      listener(view, "Add tracking number to Example Shop"),
      host._addNumber,
    );
  });

  test("without the order page's link, sends the user to the shop's website", () => {
    for (const order_link of [null, "javascript:alert(1)"]) {
      const parcel = { ...awaiting, order_link };
      const html = renderText(dialog(parcel)._renderView(parcel));
      assert.match(
        html,
        /No tracking number from the shop\. Find it in your account on the shop's website, then add it here\./,
      );
      assert.doesNotMatch(html, /<a |Open order page/);
      assert.match(html, /Add tracking number/);
    }
  });

  test("isn't shown once it has a number, nor on someone's private parcel", () => {
    const numbered = {
      ...awaiting,
      awaiting_number: false,
      tracking_number: "1Z999AA10123456784",
    };
    const restricted = { ...awaiting, restricted: true };
    for (const parcel of [numbered, restricted]) {
      const html = renderText(dialog(parcel)._renderView(parcel));
      assert.doesNotMatch(
        html,
        /data-awaiting-number|No tracking number|Add tracking number|Open order page/,
      );
    }
  });

  test("Add tracking number opens a form with only the number, saved with Save", () => {
    const { host } = saving();
    assert.equal(host._mode, "number");
    const form = renderText(host._renderBody(awaiting));
    assert.match(
      form,
      /<form id="number-form" novalidate> <label class="field"> <span class="field-label">Tracking number<\/span> <input name="tracking_number" required autocomplete="off" autocapitalize="characters" spellcheck="false" data-first aria-invalid="false" aria-describedby="number-hint" ?\/?>/,
    );
    assert.match(
      form,
      /<p class="hint" id="number-hint">Parcels finds the carrier from the number\.<\/p>/,
    );
    const actions = renderText(host._renderActions(awaiting));
    assert.match(actions, /data-cancel/);
    assert.match(
      actions,
      /<button type="submit" form="number-form" class="btn primary" aria-disabled="false"> Save <\/button>/,
    );
  });

  test("sets the number through parcels.update, as Edit does, then shows the parcel", async () => {
    const { host, calls } = saving();
    typed(host, "  1Z999AA10123456784 ");
    save(host);
    await flush();
    assert.deepEqual(calls, [
      [
        "parcels",
        "update",
        { parcel_id: "p3", tracking_number: "1Z999AA10123456784" },
        undefined,
        false,
      ],
    ]);
    assert.equal(host._mode, "view");
    assert.equal(host._numberForm, "");
  });

  test("asks for a number instead of saving an empty one", async () => {
    const { host, calls } = saving();
    typed(host, "   ");
    save(host);
    await flush();
    assert.deepEqual(calls, []);
    assert.equal(host._mode, "number");
    const form = renderText(host._renderBody(awaiting));
    assert.match(
      form,
      /aria-invalid="true" aria-describedby="number-error number-hint"/,
    );
    assert.match(
      form,
      /<div class="alert error" id="number-error" role="alert"> <span class="grow">Enter a tracking number\.<\/span>/,
    );
    typed(host, "1Z");
    assert.equal(host._numberError, null);
  });

  test("refuses words without calling the service, as a reply to the reminder", async () => {
    for (const words of [
      "obrigado",
      "não sei",
      "já chegou",
      "thanks",
      "later",
      "Straße 12",
      "12",
    ]) {
      const { host, calls } = saving();
      typed(host, words);
      save(host);
      await flush();
      assert.deepEqual(calls, [], words);
      assert.equal(host._mode, "number");
      const form = renderText(host._renderBody(awaiting));
      assert.match(
        form,
        /aria-invalid="true" aria-describedby="number-error number-hint"/,
      );
      assert.match(
        form,
        /<span class="grow">Enter a tracking number of 5 to 40 letters and digits, with at least one digit\.<\/span>/,
      );
    }
  });

  test("saves numbers of any carrier's shape", async () => {
    for (const number of [
      "1234567891",
      "1z 999 aa1 012 345 678 4",
      "Wx4Hn8Tz3_1",
      "RR-123.456.785-PT",
    ]) {
      const { host, calls } = saving();
      typed(host, number);
      save(host);
      await flush();
      assert.deepEqual(calls, [
        [
          "parcels",
          "update",
          { parcel_id: "p3", tracking_number: number },
          undefined,
          false,
        ],
      ]);
      assert.equal(host._mode, "view");
    }
  });

  test("keeps the form open with the service's error, in the form, until the number changes", async () => {
    const { host } = saving();
    host.hass = {
      callService: async () => {
        throw new Error(
          "Validation error: This parcel is private to someone else.",
        );
      },
    };
    typed(host, "1Z999AA10123456784");
    save(host);
    await flush();
    assert.equal(host._mode, "number");
    assert.equal(host._numberForm, "1Z999AA10123456784");
    assert.equal(
      host._numberError,
      "That didn't work: This parcel is private to someone else.",
    );
    const form = renderText(host._renderBody(awaiting));
    assert.match(
      form,
      /aria-invalid="true" aria-describedby="number-error number-hint"/,
    );
    assert.match(
      form,
      /<div class="alert error" id="number-error" role="alert"> <span class="grow">That didn't work: This parcel is private to someone else\.<\/span>/,
    );
    assert.doesNotMatch(form, /Validation error/);
    // In the form only, not again at the dialog's foot.
    assert.equal(host._error, null);
    typed(host, "1Z999AA10123456784");
    assert.equal(
      host._numberError,
      "That didn't work: This parcel is private to someone else.",
    );
    typed(host, "1Z999AA1012345678");
    assert.equal(host._numberError, null);
  });

  /** Opens the dialog as the card's Add button does; the mode it shows and where focus went. */
  async function openedForNumber(
    parcel: Parcel,
  ): Promise<{ mode: string; focused: string[] }> {
    const host = dialog(parcel);
    const focused: string[] = [];
    const element = { open: false, showModal: () => (element.open = true) };
    host.renderRoot = {
      querySelector: (selector: string) =>
        selector === "dialog"
          ? element
          : { focus: () => focused.push(selector) },
    };
    Object.defineProperty(host, "isConnected", { value: true });
    // Never really connected, it never updates: what waits for its next render runs at once instead.
    Object.defineProperty(host, "updateComplete", {
      value: Promise.resolve(true),
    });
    await host.open(parcel.id, null, { mode: "number" });
    return { mode: host._mode, focused };
  }

  test("opens from the card on the number form, focused, but never on someone's private parcel", async () => {
    assert.deepEqual(await openedForNumber(awaiting), {
      mode: "number",
      focused: ["dialog [data-autofocus]", "dialog [data-first]"],
    });
    assert.deepEqual(await openedForNumber({ ...awaiting, restricted: true }), {
      mode: "view",
      focused: ["dialog [data-autofocus]"],
    });
  });
});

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

describe("a parcel that needs attention", () => {
  test("says why in its details, each reason", () => {
    const parcel = makeParcel({
      id: "p1",
      merchant: "Example Shop",
      eta_start: "2030-03-04",
      eta_end: "2030-03-04",
      attention: [
        concern({ reason: "late", expected: "2030-03-04" }),
        concern({ reason: "delayed", at: "2030-03-04T09:15:00+00:00" }),
      ],
    });
    const html = renderText(dialog(parcel)._renderView(parcel));
    assert.match(
      html,
      /data-attention>.*It was expected on Mon, Mar 4, 2030 and isn't delivered yet\. The carrier said it's delayed \(Mon, Mar 4 at 9:15\sAM\)\./su,
    );
    const quiet = makeParcel({
      id: "p1",
      attention: [
        concern({
          reason: "stuck",
          days: 5,
          last_news: "2030-02-26T10:00:00+00:00",
        }),
      ],
    });
    assert.match(
      renderText(dialog(quiet)._renderView(quiet)),
      /No news for 5 working days: the last came Tue, Feb 26 at 10:00\sAM\. The carrier's tracking may know more\./u,
    );
    assert.doesNotMatch(
      renderText(dialog(MARKED)._renderView(MARKED)),
      /data-attention/,
    );
  });
});

describe("a return window", () => {
  const delivered = {
    id: "p1",
    merchant: "Example Shop",
    status: "delivered",
    delivered_at: "2030-03-04T10:42:00+00:00",
  } as const;

  function withToday(host: DetailsHost): DetailsHost {
    assert.ok(host.snapshot);
    host.snapshot = {
      ...host.snapshot,
      settings: { ...host.snapshot.settings, today: "2030-03-06" },
    };
    return host;
  }

  test("says until when the parcel can be returned, and when that's only typical", () => {
    const parcel = makeParcel({
      ...delivered,
      return_window: { last_day: "2030-03-18", typical: true, report: false },
    });
    const html = renderText(withToday(dialog(parcel))._renderView(parcel));
    assert.match(
      html,
      /<dt>Return by<\/dt><dd>Mon, Mar 18, 2030 · 12 days left/,
    );
    assert.match(
      html,
      /data-return-hint>Typical for this shop; its own terms decide\.</,
    );
    assert.match(
      html,
      /Remind everyone 2 days before the return window closes/,
    );

    const told = makeParcel({
      ...delivered,
      return_window: { last_day: "2030-03-07", typical: false, report: false },
    });
    const own = renderText(withToday(dialog(told))._renderView(told));
    assert.match(own, /<dd>Thu, Mar 7, 2030 · 1 day left/);
    assert.doesNotMatch(own, /data-return-hint/);
  });

  test("is a last day to report a problem on a marketplace", () => {
    const parcel = makeParcel({
      ...delivered,
      merchant: "Vinted",
      return_window: { last_day: "2030-03-06", typical: true, report: true },
    });
    const html = renderText(withToday(dialog(parcel))._renderView(parcel));
    assert.match(
      html,
      /<dt>Report a problem by<\/dt><dd>Wed, Mar 6, 2030 · last day/,
    );
    assert.match(
      html,
      /Remind everyone before the last day to report a problem/,
    );
  });

  test("its reminder switch turns the reminder on", async () => {
    const parcel = makeParcel({
      ...delivered,
      return_window: { last_day: "2030-03-18", typical: true, report: false },
    });
    const host = dialog(parcel);
    const calls: unknown[][] = [];
    host.hass = {
      callService: async (...args: unknown[]) => {
        calls.push(args);
      },
    };
    const toggle = (host as unknown as { _toggleReminder(event: Event): void })
      ._toggleReminder;
    toggle.call(host, { currentTarget: { checked: true } } as unknown as Event);
    await flush();
    assert.deepEqual(calls, [
      [
        "parcels",
        "update",
        { parcel_id: "p1", return_reminder: true },
        undefined,
        false,
      ],
    ]);
  });

  test("isn't there without a window, nor for someone else's private parcel", () => {
    assert.doesNotMatch(
      renderText(dialog()._renderView(MARKED)),
      /Return by|Remind everyone/,
    );
    const hidden = makeParcel({
      ...delivered,
      restricted: true,
      return_window: { last_day: "2030-03-18", typical: true, report: false },
    });
    assert.doesNotMatch(
      renderText(dialog(hidden)._renderView(hidden)),
      /Return by|Remind everyone/,
    );
  });
});

describe("what Home Assistant saw at the door", () => {
  const UTC = { language: "en-GB", hour12: false, timeZone: "UTC" };

  function timeline(rows: Array<[string, string, string?]>): string {
    const details = normalizeDetails({
      parcel: { id: "p1", status: "delivered" },
      timeline: rows.map(([time, status, home]) => ({
        time,
        status,
        ...(home ? { home, source: "home" } : { source: "parser" }),
        label: "",
      })),
    });
    assert.ok(details);
    const host = dialog();
    host.locale = UTC;
    return renderText(host._renderTimeline(details.timeline));
  }

  function rows(html: string): Array<[string, string, string]> {
    return [
      ...html.matchAll(
        /<li ([^>]*)>.*?<div class="entry-title">([^<]*)<\/div>\s*(?:<div class="entry-meta">([^<]*)<\/div>)?/gs,
      ),
    ].map((found) => [
      found[1]?.startsWith('class="note"') ? "note" : "status",
      found[2] ?? "",
      found[3] ?? "",
    ]);
  }

  test("is a lighter note of the timeline, under the delivery of its time", () => {
    const html = timeline([
      ["2030-03-04T09:05:00+00:00", "out_for_delivery"],
      ["2030-03-04T10:42:00+00:00", "home", "doorbell"],
      ["2030-03-04T10:42:00+00:00", "delivered"],
      ["2030-03-04T11:15:00+00:00", "home", "camera"],
      ["2030-03-04T11:20:00+00:00", "home", "sensor"],
    ]);
    assert.deepEqual(rows(html), [
      ["note", "Sensor triggered", "4 Mar 2030, 11:20 · Home Assistant"],
      ["note", "Package seen", "4 Mar 2030, 11:15 · Home Assistant"],
      ["status", "Delivered", "4 Mar 2030, 10:42 · E-mail"],
      ["note", "Doorbell rang", "4 Mar 2030, 10:42 · Home Assistant"],
      ["status", "Out for delivery", "4 Mar 2030, 09:05 · E-mail"],
    ]);
    const items = html.split("<li ").slice(1);
    assert.match(
      items[3] ?? "",
      /^class="note" style="--dot-color: var\(--secondary-text-color, #727272\)"/,
    );
    assert.doesNotMatch(
      items[2] ?? "",
      /class="note"|--dot-color: var\(--secondary-text-color/,
    );
  });

  test("folds one day's notes of one kind between two statuses into one row", () => {
    const html = timeline([
      ["2030-03-04T09:05:00+00:00", "out_for_delivery"],
      ["2030-03-04T21:30:00+00:00", "home", "doorbell"],
      ["2030-03-04T21:31:00+00:00", "home", "camera"],
      ["2030-03-04T21:36:00+00:00", "home", "sensor"],
      ["2030-03-04T21:41:00+00:00", "home", "doorbell"],
      ["2030-03-04T21:45:00+00:00", "home", "camera"],
      ["2030-03-04T21:52:00+00:00", "home", "doorbell"],
      ["2030-03-04T21:55:00+00:00", "delivered"],
      ["2030-03-04T22:10:00+00:00", "home", "doorbell"],
      ["2030-03-05T00:05:00+00:00", "home", "doorbell"],
      ["2030-03-05T00:20:00+00:00", "home", "doorbell"],
    ]);
    // How a range spaces its dash depends on the browser.
    const found = rows(html).map(([kind, title, meta]) => [
      kind,
      title,
      meta.replace(/\s*–\s*/g, "–"),
    ]);
    assert.deepEqual(found, [
      [
        "note",
        "Doorbell rang twice",
        "5 Mar 2030, 00:05–00:20 · Home Assistant",
      ],
      ["note", "Doorbell rang", "4 Mar 2030, 22:10 · Home Assistant"],
      ["status", "Delivered", "4 Mar 2030, 21:55 · E-mail"],
      [
        "note",
        "Doorbell rang 3 times",
        "4 Mar 2030, 21:30–21:52 · Home Assistant",
      ],
      [
        "note",
        "Package seen twice",
        "4 Mar 2030, 21:31–21:45 · Home Assistant",
      ],
      ["note", "Sensor triggered", "4 Mar 2030, 21:36 · Home Assistant"],
      ["status", "Out for delivery", "4 Mar 2030, 09:05 · E-mail"],
    ]);
  });
});

describe("an estimated delivery", () => {
  const estimate: Estimate = {
    start: "2030-03-07",
    end: "2030-03-08",
    low: 2,
    high: 4,
    samples: 6,
    basis: "shipped",
    scope: "shop_carrier",
  };

  test("is the Expected row, labelled and explained, while there's no expected day", () => {
    const parcel = makeParcel({
      id: "p1",
      merchant: "Example Shop",
      carrier: "dpd",
      estimate,
    });
    const html = renderText(dialog(parcel)._renderView(parcel));
    assert.match(
      html,
      /<dt>Expected<\/dt><dd>Estimated Thu, Mar 7 – Fri, Mar 8, 2030 /,
    );
    assert.match(
      html,
      /data-estimate-reason>From 6 earlier deliveries by DPD from this shop, which mostly took 2–4 working days after shipping\.</,
    );
    const ordered = {
      ...parcel,
      estimate: {
        ...estimate,
        low: 3,
        high: 3,
        basis: "ordered",
        scope: "shop",
      },
    } as Parcel;
    assert.match(
      renderText(dialog(ordered)._renderView(ordered)),
      /From 6 earlier deliveries from this shop, which mostly took 3 working days after the order\./,
    );
  });

  test("gives way to an expected day", () => {
    const parcel = makeParcel({
      id: "p1",
      estimate,
      eta_start: "2030-03-09",
      eta_end: "2030-03-09",
    });
    assert.doesNotMatch(
      renderText(dialog(parcel)._renderView(parcel)),
      /Estimated/,
    );
  });
});

/** Every string a template binds, properties included, as `.value=${text}`. */
function bound(value: unknown): string[] {
  if (typeof value === "string") {
    return [value];
  }
  if (Array.isArray(value)) {
    return value.flatMap(bound);
  }
  if (typeof value === "object" && value !== null && "values" in value) {
    return bound((value as { values: unknown[] }).values);
  }
  return [];
}

const LISBON = { language: "en-GB", hour12: false, timeZone: "Europe/Lisbon" };

/** A dialog that writes dates as in Lisbon, in British English. */
function gbDialog(parcel?: Parcel): PickupHost {
  const host = dialog(parcel) as PickupHost;
  host.locale = LISBON;
  return host;
}

interface PickupHost extends DetailsHost {
  _renderOriginBody(row: unknown, inLabel: boolean): TemplateResult;
  _startShare(): void;
  _startHelp(): void;
  _showCode(): void;
  _backToView(): void;
  _shareCode: boolean;
}

describe("a parcel at a pickup point", () => {
  const POINT = "Cacifo InPost LIS01M, Rua Exemplo 1, 1000-001 Lisboa";
  const MAP = "https://www.google.com/maps/search/?api=1&query=Cacifo%20InPost";
  const WAITING = makeParcel({
    id: "p1",
    merchant: "Zalando",
    carrier: "inpost",
    carrier_name: "InPost",
    tracking_number: "TESTTRACK000",
    status: "ready_for_pickup",
    pickup_point: POINT,
    pickup_map_url: MAP,
    collect_by: "2026-12-09",
    collect_by_typical: true,
    has_code: true,
  });

  function loaded(parcel: Parcel): PickupHost {
    const host = gbDialog(parcel);
    host._details = {
      parcel: { ...parcel, pickup_code: "482913" },
      timeline: [],
      orders: [],
      origins: [],
      contradicted: [],
      elsewhere: [],
      merged_items_differ: false,
    };
    return host;
  }

  test("shows its typical last day and a map of its address", () => {
    const html = renderText(loaded(WAITING)._renderView(WAITING));
    assert.match(html, /Wed, 9 Dec 2026 · typical/);
    assert.match(
      html,
      /data-typical>The carrier's usual time: its e-mail gave no day\./,
    );
    assert.ok(
      html.includes(
        `href="${MAP}" target="_blank" rel="noopener noreferrer" data-map`,
      ),
    );
    assert.doesNotMatch(html, /data-bring-id|data-collect-soon/);
  });

  test("says what to bring, and to collect it soon without a time", () => {
    const counter = {
      ...WAITING,
      carrier: "ctt",
      carrier_name: "CTT",
      pickup_point: "Loja CTT Avenidas Novas",
      pickup_map_url: null,
      collect_by: null,
      collect_by_typical: false,
      collect_soon: true,
      bring_id: true,
    };
    const html = renderText(loaded(counter)._renderView(counter));
    assert.match(html, /data-bring-id>Bring an ID\./);
    assert.match(
      html,
      /data-collect-soon>Collect it soon: its carrier gives no time\./,
    );
    assert.doesNotMatch(html, /data-map|data-typical/);
  });

  test("shows its code large, read a character at a time", () => {
    const host = loaded(WAITING);
    assert.match(
      renderText(host._renderView(WAITING)),
      /482913<button type="button" class="link-btn" data-show-code data-mode="code">/,
    );
    host._mode = "code";
    const html = renderText(host._renderBody(WAITING));
    assert.match(
      html,
      /data-counter-code> <span aria-hidden="true">482913<\/span><span class="sr-only">4 8 2 9 1 3<\/span>/,
    );
    assert.match(html, /<p>Cacifo InPost LIS01M<\/p>/);
    // Its typical last day says so, as in the details.
    assert.match(html, /data-counter-collect>[^<]*Collect by[^<]*\(typical\)/);
  });

  test("a view gives focus back to the button that opened it, and Share opens on Share", async () => {
    const host = loaded(WAITING);
    const focused: string[] = [];
    let missing = new Set(["dialog [data-first]"]);
    host.renderRoot = {
      querySelector: (selector: string) =>
        missing.has(selector) ? null : { focus: () => focused.push(selector) },
    };
    host._open = true;
    Object.defineProperty(host, "updateComplete", {
      value: Promise.resolve(true),
    });

    // The code's view has only Done.
    host._showCode();
    await flush();
    host._backToView();
    await flush();
    assert.deepEqual(focused, [
      "dialog [data-cancel]",
      'dialog [data-mode="code"]',
    ]);

    // Share's view has Done, then Share: Share gets focus.
    missing = new Set();
    focused.length = 0;
    host._startShare();
    await flush();
    assert.deepEqual(focused, ["dialog [data-first]"]);
  });

  test("shares the tracking number, and the code only when chosen", () => {
    const host = loaded(WAITING);
    host._startShare();
    assert.equal(host._mode, "share");
    const html = renderText(host._renderBody(WAITING));
    assert.match(html, /data-share-number/);
    assert.match(html, /data-share-code/);
    const texts = () =>
      bound(host._renderBody(WAITING)).filter((value) =>
        value.startsWith("Zalando · InPost\n"),
      );
    const [text] = texts();
    assert.match(text ?? "", /Tracking number: TESTTRACK000/);
    assert.doesNotMatch(text ?? "", /482913/);
    host._shareCode = true;
    assert.match(texts()[0] ?? "", /PIN or pickup code: 482913/);
  });

  test("isn't shared by someone who may not see it", () => {
    const hidden = { ...WAITING, restricted: true };
    assert.doesNotMatch(
      renderText(dialog(hidden)._renderActions(hidden)),
      /data-mode="share"/,
    );
    assert.match(
      renderText(dialog(WAITING)._renderActions(WAITING)),
      /data-mode="share"/,
    );
  });
});

describe("a parcel shown delivered", () => {
  const ORDER =
    "https://www.amazon.es/your-orders/order-details?orderID=302-1234567-1234567";
  const DELIVERED = makeParcel({
    id: "p1",
    merchant: "Amazon",
    status: "delivered",
    delivered_at: "2026-12-07T14:32:00+00:00",
    order_numbers: ["302-1234567-1234567"],
    order_links: [{ url: ORDER, order: "302-1234567-1234567" }],
  });

  test("offers a message for when it didn't arrive, with its order's page", () => {
    const host = gbDialog(DELIVERED);
    assert.match(
      renderText(host._renderActions(DELIVERED)),
      /data-mode="help">\s*Not received\?/,
    );
    host._startHelp();
    const body = host._renderBody(DELIVERED);
    assert.ok(
      bound(body).some((value) =>
        value.includes("shows as delivered on 7 Dec 2026"),
      ),
    );
    assert.ok(
      renderText(body).includes(
        `href="${ORDER}" target="_blank" rel="noopener noreferrer" data-order-link>`,
      ),
    );
    const coming = { ...DELIVERED, status: "in_transit" as const };
    assert.doesNotMatch(
      renderText(host._renderActions(coming)),
      /data-mode="help"/,
    );
  });
});

describe("a parcel held at customs", () => {
  const PORTAL = "https://p1.appserver.ctt.pt/ProcessoAduaneiro/";
  const HELD = makeParcel({
    id: "p1",
    merchant: "AliExpress",
    carrier: "ctt",
    carrier_name: "CTT",
    status: "exception",
    customs: {
      payment: true,
      amount: "6.75",
      currency: "EUR",
      pay_by: "2026-12-07",
      pay_by_typical: false,
    },
    pay_url: PORTAL,
  });

  test("says what to pay and links the payment page", () => {
    const html = renderText(gbDialog(HELD)._renderView(HELD));
    assert.match(html, /<dt id="status-title" tabindex="-1">Status<\/dt><dd>Pay customs<\/dd>/);
    assert.match(html, /data-customs>Pay €6\.75 by Mon, 7 Dec 2026</);
    assert.match(
      html,
      new RegExp(
        `href="${PORTAL}" target="_blank" rel="noopener noreferrer" data-pay>\\s*Pay customs`,
      ),
    );
  });

  test("says where to pay without a payment page, and nothing to someone who may not see it", () => {
    const ups = { ...HELD, carrier: "ups", carrier_name: "UPS", pay_url: null };
    assert.match(
      renderText(dialog(ups)._renderView(ups)),
      /data-pay-through>Pay through UPS's official site or app\./,
    );
    const hidden = { ...HELD, restricted: true, customs: null, pay_url: null };
    assert.doesNotMatch(
      renderText(dialog(hidden)._renderView(hidden)),
      /data-customs|data-pay/,
    );
  });
});

describe("an e-mail of a parcel", () => {
  test("opens in its mailbox, for its owner", () => {
    const host = dialog() as PickupHost;
    const row = {
      ids: ["m1"],
      lead: "m1",
      header: "CTT",
      when: "",
      said: "",
      facts: [],
      items: [],
      ai: null,
      email: true,
      emailUrl:
        "https://mail.google.com/mail/u/?authuser=alex@example.com#all/18c1f3a2b4d5e6f7",
      edits: false,
      splitBlocked: null,
      sender: "email:CTT",
    };
    const html = renderText(host._renderOriginBody(row, false));
    assert.match(
      html,
      /href="https:\/\/mail\.google\.com\/mail\/u\/\?authuser=alex@example\.com#all\/18c1f3a2b4d5e6f7"[^>]*data-email-link>\s*Open the e-mail/,
    );
    assert.doesNotMatch(
      renderText(host._renderOriginBody({ ...row, emailUrl: null }, false)),
      /data-email-link/,
    );
    assert.doesNotMatch(
      renderText(host._renderOriginBody(row, true)),
      /data-email-link/,
    );
  });

  test("an administrator can test it: the card opens Test this e-mail over the details", () => {
    const host = dialog() as PickupHost & {
      _renderRowActions(row: unknown, movable: boolean): TemplateResult;
      dispatchEvent(event: Event): boolean;
    };
    const row = {
      ids: ["m1", "m1:ai"],
      lead: "m1",
      header: "CTT",
      when: "",
      said: "",
      facts: [],
      items: [],
      ai: null,
      email: true,
      emailUrl: null,
      edits: false,
      splitBlocked: null,
      sender: "email:CTT",
    };
    assert.doesNotMatch(renderText(host._renderRowActions(row, false)), /data-test-email/);

    host.snapshot = { ...host.snapshot!, settings: { ...host.snapshot!.settings, user_is_admin: true } };
    const actions = host._renderRowActions(row, false);
    assert.match(
      renderText(actions),
      /data-test-email aria-label="Test this e-mail: CTT" aria-haspopup="dialog"> Test this e-mail </,
    );
    const sent: CustomEvent<TestEmailRequest>[] = [];
    host.dispatchEvent = (event: Event) => sent.push(event as CustomEvent<TestEmailRequest>) > 0;
    const button = { focus() {} };
    (listener(actions, "data-test-email") as (event: MouseEvent) => void)({
      currentTarget: button,
    } as unknown as MouseEvent);
    assert.equal(sent[0]?.type, TEST_EMAIL_EVENT);
    assert.deepEqual(sent[0]?.detail, {
      pick: { parcel_id: MARKED.id, origin_id: "m1" },
      opener: button,
    });
  });
});

describe("who a parcel is for", () => {
  const SAM_NAME = { "person.sam": { attributes: { friendly_name: "Sam Example" } } };

  function answering(parcel: Parcel): {
    host: DetailsHost & { _renderFacts(parcel: Parcel): TemplateResult };
    sent: Record<string, unknown>[];
  } {
    const host = dialog(parcel) as DetailsHost & { _renderFacts(parcel: Parcel): TemplateResult };
    const sent: Record<string, unknown>[] = [];
    host.hass = {
      states: SAM_NAME,
      callWS: async (message: Record<string, unknown>) => {
        sent.push(message);
        return null;
      },
    };
    host._open = true;
    return { host, sent };
  }

  test("asks, without changing anything until Yes or No", async () => {
    const parcel = makeParcel({ id: "p1", merchant: "Example Shop", recipient_question: "person.sam" });
    const { host, sent } = answering(parcel);
    const html = renderText(host._renderView(parcel));
    assert.match(html, /data-recipient-question> .*<strong id="recipient-question">For Sam Example\?<\/strong>/);
    assert.match(html, /data-recipient-yes aria-label="Yes, it's for Sam Example" aria-disabled="false"> Yes </);
    assert.match(html, /data-recipient-no aria-label="No, it isn't for Sam Example" aria-disabled="false"> No </);
    assert.doesNotMatch(html, /data-recipient>/);

    (listener(host._renderView(parcel), "data-recipient-yes") as () => void).call(host);
    await flush();
    assert.deepEqual(sent, [
      { type: "parcels/recipient", parcel_id: "p1", person_id: "person.sam", answer: "yes" },
    ]);
  });

  test("names the person it's for, and how Parcels knows", async () => {
    const parcel = makeParcel({
      id: "p1",
      recipient: "person.sam",
      recipient_automatic: true,
      recipient_answerable: true,
    });
    const { host, sent } = answering(parcel);
    const facts = host._renderFacts(parcel);
    assert.match(
      renderText(facts),
      /<dt>For<\/dt><dd><span data-recipient>Sam Example · named in its e-mail<\/span> <button type="button" class="link-btn" data-recipient-not aria-disabled="false"> Not for Sam Example <\/button><\/dd>/,
    );
    (listener(facts, "data-recipient-not") as () => void).call(host);
    await flush();
    assert.equal(sent[0]?.answer, "no");

    const confirmed = { ...parcel, recipient_automatic: false, recipient_answerable: false };
    const html = renderText(answering(confirmed).host._renderFacts(confirmed));
    assert.match(html, /<span data-recipient>Sam Example · you said so<\/span><\/dd>/);
    assert.doesNotMatch(html, /data-recipient-not/);
  });

  test("says nothing of a person Home Assistant doesn't have", () => {
    const parcel = makeParcel({ id: "p1", recipient: "person.gone", recipient_question: "person.gone" });
    const { host } = answering(parcel);
    const html = renderText(host._renderView(parcel));
    assert.doesNotMatch(html, /data-recipient/);
  });
});

describe("a tracker's news in another language", () => {
  test("shows the translation, with the tracker's own words one tap away", () => {
    const details = normalizeDetails({
      parcel: { id: "p1", status: "in_transit" },
      timeline: [
        {
          time: "2030-03-04T09:05:00+00:00",
          status: "in_transit",
          source: "seventeentrack",
          label: "Objeto em trânsito",
          translated: "Item in transit",
        },
        { time: "2030-03-04T10:00:00+00:00", status: "in_transit", source: "seventeentrack", label: "Sorted" },
      ],
    });
    assert.ok(details);
    const host = dialog() as DetailsHost & { _toggleOriginal(key: string): void };
    host.locale = { language: "en-GB", hour12: false, timeZone: "UTC" };
    const html = renderText(host._renderTimeline(details.timeline));
    assert.match(
      html,
      /<div>Item in transit<\/div> <div class="entry-meta" data-translated> Translated · <button type="button" class="link-btn"> Show original <\/button>/,
    );
    assert.doesNotMatch(html, /Objeto em trânsito/);
    assert.equal(html.match(/data-translated/g)?.length, 1);

    const show = listener(host._renderTimeline(details.timeline), 'class="link-btn"') as () => void;
    show.call(host);
    const original = renderText(host._renderTimeline(details.timeline));
    assert.match(
      original,
      /<div>Objeto em trânsito<\/div> <div class="entry-meta" data-translated> Original · <button type="button" class="link-btn"> Show translation <\/button>/,
    );
    assert.doesNotMatch(original, /Item in transit/);
  });
});

describe("a parcel opened by its link", () => {
  function opened(snapshot: Snapshot | null, error: Error): DetailsHost & { _load(): Promise<void> } {
    const host = new ParcelsDetailsDialog() as unknown as DetailsHost & { _load(): Promise<void> };
    host.snapshot = snapshot;
    host._parcelId = "p9";
    host.hass = {
      callWS: async () => {
        throw error;
      },
    };
    return host;
  }

  test("says someone else's private parcel is private, with nothing to try again", async () => {
    const error = Object.assign(new Error("This parcel is private to someone else."), {
      code: "home_assistant_error",
      translation_key: "not_allowed",
      translation_domain: "parcels",
    });
    for (const snapshot of [null, normalizeSnapshot({ parcels: [] })]) {
      const host = opened(snapshot, error);
      await host._load();
      const text = renderText(host._renderBody(null));
      assert.match(text, /This parcel is private\./);
      assert.doesNotMatch(text, /Try again|Couldn't load/);
    }
  });

  test("says someone else's private parcel in the week is private, without asking for it", async () => {
    let asked = 0;
    const host = opened(
      normalizeSnapshot({ parcels: [{ id: "p9", status: "in_transit", private: true, restricted: true }] }),
      new Error("This parcel is private to someone else."),
    );
    host.hass = {
      callWS: async () => {
        asked += 1;
        throw new Error("This parcel is private to someone else.");
      },
    };
    await host._load();
    assert.equal(asked, 0);
    const parcel = host.snapshot?.parcels[0] ?? null;
    assert.ok(parcel);
    const text = renderText(host._renderBody(parcel));
    assert.match(text, /This parcel is private\./);
    assert.doesNotMatch(text, /Try again|Couldn't load/);
  });

  test("offers to try again after another error", async () => {
    const host = opened(null, new Error("Connection lost"));
    await host._load();
    const text = renderText(host._renderBody(null));
    assert.match(text, /Couldn't load the details: Connection lost/);
    assert.match(text, /Try again/);
  });
});

describe("orders riding along (#46)", () => {
  const BOX = makeParcel({
    id: "box",
    merchant: "Amazon",
    carrier: "correos_express",
    carrier_name: "Correos Express",
    tracking_number: "3230000000000011",
    status: "out_for_delivery",
    status_time: "2030-03-04T07:00:00+00:00",
    eta_start: "2030-03-04",
    eta_end: "2030-03-04",
  });
  const CABLE = makeParcel({
    id: "cable",
    merchant: "Amazon",
    order_numbers: ["405-1234567-0000001"],
    eta_start: "2030-03-04",
    eta_end: "2030-03-04",
    rides_with: ["box"],
    order_label: "Cabo USB-C 2 m",
  });
  const HAT = makeParcel({
    ...CABLE,
    id: "hat",
    order_numbers: ["405-1234567-0000002"],
    order_label: null,
  });

  /** The dialog on a parcel, and where focus goes once it shows another. */
  function shown(parcel: Parcel): { host: DetailsHost; focused: string[] } {
    const host = dialog(parcel);
    host.snapshot = { ...host.snapshot!, parcels: [BOX, CABLE, HAT] };
    host._open = true;
    const focused: string[] = [];
    host.renderRoot = {
      querySelector: (selector: string) => ({ focus: () => focused.push(selector) }),
    };
    Object.defineProperty(host, "updateComplete", { value: Promise.resolve(true) });
    return { host, focused };
  }

  test("a package lists what it may hold, each order with its own status", async () => {
    const { host, focused } = shown(BOX);
    const html = renderText(host._renderView(BOX));
    // Right after the status, so it's near by keyboard.
    assert.match(
      html,
      /<div><dt id="status-title" tabindex="-1">Status<\/dt><dd>[^<]*<\/dd><\/div> <div><dt id="riding-title" tabindex="-1">May hold<\/dt><dd><p class="hint" id="may-hold-hint" data-may-hold-hint>Due the same day, so they may be in this package\. They keep their own status\.<\/p> <ul class="packages" data-may-hold="" aria-describedby="may-hold-hint">/,
    );
    assert.match(
      html,
      /data-parcel="cable" aria-label="Show order Cabo USB-C 2 m" aria-disabled="false"> Cabo USB-C 2 m<\/button> · In transit · Mon, Mar 4 <\/li>/,
    );
    // Without a name, the order is named as its row would be.
    assert.match(html, /aria-label="Show order Amazon"/);
    assert.doesNotMatch(html, /May be in/);

    withCss(() => (listener(host._renderView(BOX), "data-parcel=cable") as () => void)());
    assert.equal(host._parcelId, "cable");
    await flush();
    assert.deepEqual(focused, ['dialog [data-may-be-in] [data-parcel="box"]']);
  });

  test("an order says which package it may be in, which opens", async () => {
    const { host, focused } = shown(CABLE);
    const html = renderText(host._renderView(CABLE));
    assert.match(
      html,
      /<div><dt id="status-title" tabindex="-1">Status<\/dt><dd>In transit<\/dd><\/div> <div><dt id="riding-title" tabindex="-1">May be in this package<\/dt><dd><ul class="packages" data-may-be-in=""> <li> <button type="button" class="link-btn" data-parcel="box" aria-label="Show package Correos Express …00011" aria-disabled="false"> Correos Express …00011<\/button> · Out for delivery · Mon, Mar 4 <\/li> <\/ul><\/dd><\/div>/,
    );
    assert.doesNotMatch(html, /May hold/);

    withCss(() => (listener(host._renderView(CABLE), "data-parcel=box") as () => void)());
    assert.equal(host._parcelId, "box");
    await flush();
    assert.deepEqual(focused, ['dialog [data-may-hold] [data-parcel="cable"]']);
  });
});

describe("what a package may hold, asked about (#46 review)", () => {
  const BOX = makeParcel({
    id: "box",
    merchant: "Amazon",
    carrier: "correos_express",
    carrier_name: "Correos Express",
    tracking_number: "3230000000000011",
    status: "out_for_delivery",
    status_time: "2030-03-04T07:00:00+00:00",
    eta_start: "2030-03-04",
    eta_end: "2030-03-04",
  });
  const order = (id: string, rides: boolean): Parcel =>
    makeParcel({
      id,
      merchant: "Amazon",
      order_numbers: [`405-1234567-000000${id.length}`],
      eta_start: "2030-03-04",
      eta_end: "2030-03-04",
      rides_with: rides ? ["box"] : [],
      order_label: rides ? `Order ${id}` : null,
      items: [`Item ${id}`],
    });
  const CABLE = order("cable", true);
  const VASE = order("vase", false);

  /** The box's question asks about these orders. */
  function asked(box: Parcel, ...orders: Parcel[]): DetailsHost {
    const host = dialog(box);
    host.snapshot = {
      ...host.snapshot!,
      parcels: [box, CABLE, VASE],
      merge_suggestions: [
        {
          id: "m1",
          reason: "box_more",
          merchant: "Amazon",
          day: "2030-03-04",
          parcel: box,
          candidates: orders,
        },
      ] as Snapshot["merge_suggestions"],
    };
    return host;
  }

  test("an order it holds is asked about there, not again under Possibly", () => {
    const html = renderText(asked(BOX, CABLE, VASE)._renderView(BOX));
    const hold = html.slice(html.indexOf('<dt id="riding-title" tabindex="-1">May hold</dt>'), html.indexOf("<dt>Expected</dt>"));
    assert.match(hold, /data-parcel="cable"/);
    assert.match(hold, /data-accept/);
    assert.match(hold, /data-dismiss/);
    const possible = html.slice(html.indexOf('<section class="possible"'), html.indexOf("<dl"));
    assert.doesNotMatch(possible, /Item cable/);
    assert.match(possible, /Item vase/);
    // Done stays with the order still asked about there.
    assert.match(possible, /data-box-done/);
    assert.doesNotMatch(hold, /data-box-done/);
  });

  test("when all it asks about rides along, Done comes along", () => {
    const html = renderText(asked(BOX, CABLE)._renderView(BOX));
    assert.doesNotMatch(html, /<section class="possible"/);
    const hold = html.slice(html.indexOf('<dt id="riding-title" tabindex="-1">May hold</dt>'), html.indexOf("<dt>Expected</dt>"));
    assert.match(hold, /data-accept/);
    assert.match(hold, /data-box-done/);
  });

  test("once the package came, it may have held them", () => {
    const came = { ...BOX, status: "delivered", delivered_at: "2030-03-04T10:00:00+00:00" } as const;
    const html = renderText(asked(came)._renderView(came));
    assert.match(html, /<dt id="riding-title" tabindex="-1">May have held<\/dt>/);
  });

  test("its buttons' names start with what they say, and name the order and the package (#46 review 3)", () => {
    const html = renderText(asked(BOX, CABLE, VASE)._renderView(BOX));
    assert.match(html, /aria-label="Merge Order cable into Correos Express …00011"/);
    assert.match(html, /aria-label="Not this one: Order cable isn't in Correos Express …00011"/);
    // Under Possibly, two that may be one package.
    assert.match(html, /data-dismiss aria-label="Not this one: [^"]+ isn't Amazon"/);
    assert.match(html, /aria-label="Done: no other order came in Correos Express …00011"/);
    // The order's details name them alike.
    const order = asked(BOX, CABLE);
    order._parcelId = CABLE.id;
    assert.match(
      renderText(order._renderView(CABLE)),
      /aria-label="Not this one: Order cable isn't in Correos Express …00011"/,
    );
  });

  describe("once answered, focus goes on down the list, never up to ✕ (#46 review 3)", () => {
    const TEAPOT = order("teapot", true);

    /** Answers with the button named `marker`; what was sent, and where focus went. */
    async function answer(
      marker: string,
      orders: readonly Parcel[],
      gone: readonly string[] = [],
    ): Promise<{ sent: unknown[]; focused: string[] }> {
      const host = asked(BOX, ...orders);
      host.snapshot = { ...host.snapshot!, parcels: [BOX, CABLE, TEAPOT, VASE] };
      host._open = true;
      const sent: unknown[] = [];
      host.hass = {
        callWS: async (message: Record<string, unknown>) => {
          sent.push(message);
          return null;
        },
      };
      const focused: string[] = [];
      host.renderRoot = {
        querySelector: (selector: string) =>
          gone.some((part) => selector.includes(part))
            ? null
            : { focus: () => focused.push(selector) },
      };
      Object.defineProperty(host, "updateComplete", { value: Promise.resolve(true) });
      withCss(() => (listener(host._renderView(BOX), marker) as () => void)());
      await flush();
      return { sent, focused };
    }

    test("Not this one: the next line's first button", async () => {
      const { sent, focused } = await answer("Not this one: Order cable", [CABLE, TEAPOT]);
      assert.deepEqual(sent, [
        { type: "parcels/suggestion/dismiss", suggestion_id: "m1", parcel_id: "cable" },
      ]);
      assert.deepEqual(focused, ['dialog [data-may-hold] [data-parcel="teapot"]']);
    });

    test("Merge on the last line: the line before", async () => {
      const { focused } = await answer("Merge Order teapot", [CABLE, TEAPOT]);
      assert.deepEqual(focused, ['dialog [data-may-hold] [data-parcel="cable"]']);
    });

    test("Done: the Undo of a merge still shown, else the Status line (#49 review 5)", async () => {
      assert.deepEqual((await answer("Done: no other order", [CABLE, TEAPOT])).focused, [
        "dialog [data-undo-merge]",
      ]);
      const unmerged = ["data-undo-merge", "data-undo-hand-merge"];
      assert.deepEqual((await answer("Done: no other order", [CABLE, TEAPOT], unmerged)).focused, [
        "dialog #status-title",
      ]);
    });

    test("No line left: the section's heading, else the Status line", async () => {
      const lines = ["teapot", "cable"];
      assert.deepEqual((await answer("Not this one: Order cable", [CABLE, TEAPOT], lines)).focused, [
        "dialog #riding-title",
      ]);
      const gone = [...lines, "riding-title"];
      assert.deepEqual((await answer("Not this one: Order cable", [CABLE, TEAPOT], gone)).focused, [
        "dialog #status-title",
      ]);
      // Under Possibly too.
      assert.deepEqual((await answer("isn't Amazon", [VASE])).focused, ["dialog #possible-title"]);
    });
  });
});

/**
 * Records where the dialog puts focus once rendered; elements whose selector
 * holds one of `gone` aren't shown.
 */
function watchFocus(host: DetailsHost, gone: readonly string[] = []): string[] {
  const focused: string[] = [];
  host.renderRoot = {
    querySelector: (selector: string) =>
      gone.some((part) => selector.includes(part)) ? null : { focus: () => focused.push(selector) },
  };
  Object.defineProperty(host, "updateComplete", { value: Promise.resolve(true) });
  return focused;
}

/** Node has no CSS.escape, which the dialog's selectors use. */
function withCss(body: () => void): void {
  const host = globalThis as { CSS?: unknown };
  const had = "CSS" in host;
  host.CSS ??= { escape: (value: string) => value };
  try {
    body();
  } finally {
    if (!had) {
      delete host.CSS;
    }
  }
}

describe("a package whose carrier's e-mails name the shop, asked about (#54)", () => {
  const PACKAGE = makeParcel({
    id: "pkg",
    merchant: "Loja Dupla Exemplo",
    carrier: "ctt",
    carrier_name: "CTT",
    tracking_number: "RR000000727PT",
    status: "in_transit",
  });
  const order = (id: string, number: string, items: string[]): Parcel =>
    makeParcel({ id, merchant: "Loja Dupla Exemplo", order_numbers: [number], items, status: "shipped" });
  const BARE = order("bare", "#7504", []);
  const NOTEBOOK = order("notebook", "#7502", ["Caderno Exemplo A5"]);

  function asked(shown: Parcel): DetailsHost {
    const host = dialog(shown);
    host._parcelId = shown.id;
    host.snapshot = {
      ...host.snapshot!,
      parcels: [PACKAGE, BARE, NOTEBOOK],
      merge_suggestions: [
        {
          id: "m1",
          reason: "same_merchant",
          merchant: "Loja Dupla Exemplo",
          day: null,
          parcel: PACKAGE,
          candidates: [BARE, NOTEBOOK],
        },
      ] as Snapshot["merge_suggestions"],
    };
    return host;
  }

  test("its buttons name each order, and the package by its carrier and number", () => {
    const html = renderText(asked(PACKAGE)._renderView(PACKAGE));
    assert.match(html, /aria-label="Merge Order #7504 into CTT …727PT"/);
    assert.match(html, /aria-label="Not this one: Order #7504 isn't in CTT …727PT"/);
    assert.match(html, /aria-label="Merge Caderno Exemplo A5 · Order #7502 into CTT …727PT"/);
    assert.doesNotMatch(html, /isn't Loja Dupla Exemplo"/);
    // The order's details name them alike.
    const shown = renderText(asked(BARE)._renderView(BARE));
    assert.match(shown, /aria-label="Merge Order #7504 into CTT …727PT"/);
    assert.match(shown, /aria-label="Not this one: Order #7504 isn't in CTT …727PT"/);
  });
});

describe("the details follow a parcel that joined another (#54)", () => {
  const SHOP = "Loja Sem Dia Exemplo";
  const ORDER = makeParcel({
    id: "order",
    merchant: SHOP,
    order_numbers: ["#7505"],
    status: "shipped",
    origins: ["msg:s1#0"],
  });
  const box = (id: string, number: string, origins: string[]): Parcel =>
    makeParcel({
      id,
      merchant: SHOP,
      carrier: "ctt",
      carrier_name: "CTT",
      tracking_number: number,
      status: "in_transit",
      origins,
    });
  const FIRST = box("first", "RR000000721PT", ["msg:c1#0"]);
  const SECOND = box("second", "RR000000723PT", ["msg:c2#0"]);
  // The order joined the second package by itself.
  const JOINED: Parcel = {
    ...SECOND,
    origins: ["msg:c2#0", "msg:s1#0"],
    auto_merged: {
      origin: "msg:s1#0",
      at: "2030-03-04T10:00:00+00:00",
      reason: "same_merchant",
      parts: [["msg:s1#0"]],
    },
  };

  function shown(parcel: Parcel): DetailsHost {
    const host = dialog(parcel);
    host.snapshot = {
      ...host.snapshot!,
      parcels: [ORDER, FIRST, SECOND],
      merge_suggestions: [FIRST, SECOND].map((box, index) => ({
        id: `m${index}`,
        reason: "same_merchant",
        merchant: SHOP,
        day: null,
        parcel: box,
        candidates: [ORDER],
      })) as Snapshot["merge_suggestions"],
    };
    host._open = true;
    host.hass = { callWS: async () => null };
    return host;
  }

  /** A new snapshot comes, with these parcels. */
  function update(host: DetailsHost, parcels: Parcel[]): void {
    const before = host.snapshot;
    host.snapshot = { ...before!, parcels, merge_suggestions: [] };
    host.willUpdate(new Map([["snapshot", before]]));
  }

  test("after Not this one, to the package the order joined, with its notice", async () => {
    const host = shown(ORDER);
    const focused = watchFocus(host);
    withCss(() => (listener(host._renderView(ORDER), "#7505 isn't in CTT …721PT") as () => void)());
    await flush();
    focused.length = 0;

    update(host, [FIRST, JOINED]);

    assert.equal(host._parcelId, "second");
    const html = renderText(host._renderView(JOINED));
    assert.match(html, /Merged automatically \(the carrier's e-mails name the shop\)/);
    assert.match(html, /data-undo-merge/);
    // The render that took the order's buttons away: focus goes to Status, not ✕.
    host._hadFocus = true;
    host.updated(new Map());
    assert.deepEqual(focused, ["dialog #status-title"]);
  });

  test("with a new snapshot alone, from a form back to the view", () => {
    const host = shown(ORDER);
    host._mode = "date";
    update(host, [FIRST, JOINED]);
    assert.equal(host._parcelId, "second");
    assert.equal(host._mode, "view");
  });

  test("never to someone else's private parcel, nor when nothing holds its e-mails", () => {
    const hidden: Parcel = { ...JOINED, restricted: true, origins: [] };
    for (const parcels of [
      [FIRST, hidden],
      [FIRST, SECOND],
    ]) {
      const host = shown(ORDER);
      update(host, parcels);
      assert.equal(host._parcelId, "order");
      assert.match(renderText(host._renderBody(null)), /This parcel no longer exists\./);
    }
  });
});
