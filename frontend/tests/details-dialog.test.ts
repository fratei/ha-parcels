import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import type { TemplateResult } from "lit";

import { ParcelsDetailsDialog } from "../src/details-dialog.ts";
import { normalizeDetails, normalizeSnapshot } from "../src/normalize.ts";
import type { Parcel, ParcelDetails, Snapshot } from "../src/types.ts";
import { flush, makeParcel } from "./helpers.ts";
import { listener, renderText } from "./render.ts";

interface DetailsHost {
  hass: unknown;
  snapshot: Snapshot | null;
  _open: boolean;
  _busy: boolean;
  _parcelId: string | null;
  _details: ParcelDetails | null;
  _renderView(parcel: Parcel): TemplateResult;
  _renderActions(parcel: Parcel): TemplateResult;
  _renderStatus(): TemplateResult;
  _undoDelivery(): void;
  _undoMerge(): void;
  _keepMerge(): void;
  _keepInferred(): void;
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

describe("a delivery marked by hand", () => {
  test("can be undone from the parcel's details", () => {
    const html = renderText(dialog()._renderView(MARKED));
    assert.match(html, /Marked delivered by hand\. Undo if it hasn't arrived\./);
    assert.match(
      html,
      /<button type="button" class="btn" data-undo-delivered aria-label="Undo marking Example Shop delivered" aria-disabled="false"> Undo <\/button>/,
    );
  });

  test("Undo waits for the action in progress", () => {
    const host = dialog();
    host._busy = true;
    assert.match(renderText(host._renderView(MARKED)), /data-undo-delivered [^>]*aria-disabled="true"/);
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
    assert.deepEqual(calls, [["parcels", "undo_delivery", { parcel_id: "p1" }, undefined, false]]);
  });

  test("isn't offered for a reported or an inferred delivery, nor on someone's private parcel", () => {
    const reported = { ...MARKED, delivered_by_hand: false };
    const inferred = { ...reported, inferred: true, inferred_reason: "shop" as const };
    const restricted = { ...MARKED, restricted: true };
    for (const parcel of [reported, restricted]) {
      const html = renderText(dialog(parcel)._renderView(parcel));
      assert.doesNotMatch(html, /data-undo-delivered|Marked delivered by hand/);
    }
    const html = renderText(dialog(inferred)._renderView(inferred));
    assert.doesNotMatch(html, /data-undo-delivered|Marked delivered by hand/);
    assert.match(html, /aria-label="Undo the inferred delivery of Example Shop"/);
  });

  test("shares its Undo with an inferred delivery", () => {
    const inferred = { ...MARKED, delivered_by_hand: false, inferred: true, inferred_reason: "shop" as const };
    const host = dialog(inferred);
    const view = host._renderView(inferred);
    assert.equal(listener(view, "Undo the inferred delivery of Example Shop"), host._undoDelivery);
    assert.equal(listener(view, "Keep the inferred delivery of Example Shop"), host._keepInferred);
  });
});

describe("an automatic merge", () => {
  const merged = makeParcel({
    id: "p2",
    merchant: "Example Shop",
    status: "delivered",
    auto_merged: { origin: "o2", at: "2030-03-04T10:42:00+00:00", reason: "same_order" },
  });

  function loaded(parcelId: string, differ: boolean): ParcelDetails | null {
    return normalizeDetails({ parcel: { id: parcelId }, merged_items_differ: differ });
  }

  test("says when its e-mails list different items", () => {
    const host = dialog(merged);
    const plain = /Merged automatically \(same order\)\. Check that it's one parcel\./;
    assert.match(renderText(host._renderView(merged)), plain);
    host._details = loaded("p2", false);
    assert.match(renderText(host._renderView(merged)), plain);
    host._details = loaded("p2", true);
    assert.match(
      renderText(host._renderView(merged)),
      /Merged automatically \(same order\), though its e-mails list different items\. Check that it's one parcel\./,
    );
    const unknown = { ...merged, auto_merged: { origin: "o2", at: "2030-03-04T10:42:00+00:00", reason: "" } };
    assert.match(
      renderText(host._renderView(unknown)),
      /Merged automatically, though its e-mails list different items\. Check that it's one parcel\./,
    );
  });

  test("goes by the details of the parcel shown", () => {
    const host = dialog(merged);
    host._details = loaded("p1", true);
    assert.doesNotMatch(renderText(host._renderView(merged)), /different items/);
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
    const undo = listener(host._renderView(merged), "Undo the automatic merge of Example Shop");
    assert.equal(undo, host._undoMerge);
    (undo as () => void).call(host);
    assert.doesNotMatch(renderText(host._renderStatus()), /Merge undone/);
    await flush();
    assert.deepEqual(calls, [["parcels", "undo_merge", { parcel_id: "p2" }, undefined, false]]);
    assert.match(renderText(host._renderStatus()), /role="status"> <div class="alert" data-origin-notice>.*Merge undone\./);
  });

  for (const [first, call] of [
    ["Undo", ["parcels", "undo_merge", { parcel_id: "p2" }, undefined, false]],
    ["Keep", ["parcels", "update", { parcel_id: "p2", confirm_merge: true }, undefined, false]],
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
      assert.equal(/Merge undone\./.test(renderText(host._renderStatus())), first === "Undo");
      const view = renderText(host._renderView(merged));
      for (const label of ["Undo", "Keep"]) {
        assert.match(view, new RegExp(`aria-label="${label} the automatic merge of Example Shop" aria-disabled="true"`));
      }
      const later = { ...merged, auto_merged: { origin: "o3", at: "2030-03-05T09:00:00+00:00", reason: "relay" } };
      host.snapshot = { ...(host.snapshot as Snapshot), parcels: [later] };
      assert.match(
        renderText(host._renderView(later)),
        /aria-label="Undo the automatic merge of Example Shop" aria-disabled="false"/,
      );
    });
  }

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
        { id: "m1", reason: "relay", merchant: null, day: "2030-03-04", parcel: relayed, candidates: [delivery] },
        { id: "m2", reason: "same_order", merchant: "Example Shop", day: null, parcel: sibling, candidates: [delivery] },
      ],
    };
    const groups = renderText(host._renderView(delivery)).split('<p class="hint" id="').slice(1);
    assert.equal(groups.length, 2);
    const ids = groups.map((group) => group.slice(0, group.indexOf('"')));
    assert.equal(new Set(ids).size, 2);
    groups.forEach((group, index) => {
      // Each list is named by its own hint, and each of its buttons described by it.
      const id = ids[index];
      assert.match(group, new RegExp(`^${id}">[^<]+</p> <ul class="possible-list" aria-labelledby="${id}">`));
      assert.equal(group.split(`aria-describedby="${id}"`).length - 1, 2);
      assert.equal(group.split("aria-describedby=").length - 1, 2);
    });
    const relayGroup = groups.find((group) => group.includes('data-possible="c1"'));
    const orderGroup = groups.find((group) => group.includes('data-possible="k1"'));
    assert.match(relayGroup ?? "", /^[\w-]+">Not confirmed: the carrier's e-mails for this delivery don't name an order\./);
    assert.doesNotMatch(relayGroup ?? "", /data-possible="k1"/);
    assert.match(orderGroup ?? "", /^[\w-]+">Not confirmed: both name the same order, which may come in more than one package\./);
    assert.doesNotMatch(orderGroup ?? "", /data-possible="c1"/);
  });
});

describe("Mark delivered", () => {
  test("is a secondary button, as it can be undone", () => {
    const parcel = makeParcel({ id: "p1", merchant: "Example Shop", status: "out_for_delivery" });
    const html = renderText(dialog(parcel)._renderActions(parcel));
    assert.match(html, /<button type="button" class="btn" aria-disabled="false">[^<]*<ha-icon icon="mdi:check"/);
    assert.doesNotMatch(html, /class="btn primary"/);
  });
});
