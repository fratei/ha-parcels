import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import { renderChip, type ChipOptions } from "../src/chip.ts";
import type { LocaleOptions } from "../src/format.ts";
import { ParcelsListCard } from "../src/list-card.ts";
import { normalizeParcel, normalizeSnapshot } from "../src/normalize.ts";
import { layoutWeek, type PlacementContext, type WeekItem } from "../src/placement.ts";
import { holdersOf, mayHoldLine, ridersOf } from "../src/riders.ts";
import { todayView } from "../src/today.ts";
import { ParcelsTodayCard } from "../src/today-card.ts";
import { ParcelsWeekCard } from "../src/week-card.ts";
import type { Parcel, Snapshot } from "../src/types.ts";
import { makeParcel } from "./helpers.ts";
import { renderText } from "./render.ts";

// Wednesday 2026-07-15; its week runs from Monday 2026-07-13 to Sunday 2026-07-19.
const TODAY = "2026-07-15";
const ctx: PlacementContext = { today: TODAY, timeZone: "Europe/Lisbon" };
const MONDAY = "2026-07-13";
const SHOW = { showArchived: false };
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

/** Correos Express's package of the day, from Amazon, naming no order. */
const BOX = makeParcel({
  id: "box",
  merchant: "Amazon",
  carrier: "correos_express",
  carrier_name: "Correos Express",
  tracking_number: "3230000000000011",
  status: "out_for_delivery",
  status_time: "2026-07-15T07:00:00Z",
  eta_start: TODAY,
  eta_end: TODAY,
});

/** An Amazon order due today, which the box may hold. */
function order(id: string, overrides: Partial<Parcel> = {}): Parcel {
  return makeParcel({
    id,
    merchant: "Amazon",
    order_numbers: [`405-1234567-00000${id.length}`],
    status: "in_transit",
    eta_start: TODAY,
    eta_end: TODAY,
    rides_with: ["box"],
    ...overrides,
  });
}

const CABLE = order("cable", { order_label: "Cabo USB-C 2 m" });
const CASE = order("case", { order_label: "Capa" });
const HAT = order("hat");

function parcels(items: readonly WeekItem[]): [string, string[]][] {
  return items.map((item) => [item.parcel.id, item.riders.map((rider) => rider.id)]);
}

function week(list: readonly Parcel[]): [string, string[]][] {
  const items = layoutWeek(list, MONDAY, ctx, SHOW).items.filter(
    (item): item is WeekItem => item.type === "parcel",
  );
  return parcels(items);
}

function snapshot(list: readonly Parcel[]): Snapshot {
  return {
    ...normalizeSnapshot({ settings: { today: TODAY, time_zone: "Europe/Lisbon" } }),
    parcels: [...list],
  };
}

describe("orders riding along (#46)", () => {
  test("have no row of their own on the week: the box's row holds them, named first", () => {
    assert.deepEqual(week([HAT, BOX, CASE, CABLE]), [["box", ["cable", "case", "hat"]]]);
  });

  test("keep their row where none of their packages shows", () => {
    // Filtered out, archived, or on another day: never hidden.
    assert.deepEqual(week([CABLE]), [["cable", []]]);
    assert.deepEqual(week([{ ...BOX, archived: true }, CABLE]), [["cable", []]]);
    const tomorrow = { ...BOX, eta_start: "2026-07-16", eta_end: "2026-07-16", status: "in_transit" };
    assert.deepEqual(
      week([tomorrow as Parcel, CABLE]).sort(),
      [
        ["box", []],
        ["cable", []],
      ],
    );
  });

  test("ride along on the day they came, on the week's earlier days", () => {
    const came = { status: "delivered", eta_start: MONDAY, eta_end: MONDAY } as const;
    const box = { ...BOX, ...came, delivered_at: "2026-07-13T12:10:00Z" };
    const lamp = order("lamp", { ...came, delivered_at: "2026-07-13T12:11:00Z" });
    // The next day: not with that box.
    const vase = order("vase", { ...came, delivered_at: "2026-07-14T09:00:00Z" });
    assert.deepEqual(week([box, lamp, vase]), [
      ["box", ["lamp"]],
      ["vase", []],
    ]);
  });

  test("an order two packages may hold is in both rows", () => {
    const other = { ...BOX, id: "box2", tracking_number: "3230000000000012" };
    const lamp = order("lamp", { rides_with: ["box", "box2"] });
    assert.deepEqual(week([BOX, other, lamp]), [
      ["box", ["lamp"]],
      ["box2", ["lamp"]],
    ]);
  });

  test("ride along on the Today card with a box it shows, for the person chosen", () => {
    const sams = { ...BOX, owners: ["person.sam"] };
    const alexs = { ...CABLE, owners: ["person.alex"] };
    const all = todayView(snapshot([sams, alexs]), null);
    assert.deepEqual(
      all.boxes.map((box) => [box.parcel.id, box.riders.map((rider) => rider.id)]),
      [["box", ["cable"]]],
    );
    // Alex's card doesn't show Sam's box: Alex's order keeps its row.
    const alex = todayView(snapshot([sams, alexs]), "person.alex");
    assert.deepEqual(
      alex.boxes.map((box) => [box.parcel.id, box.riders.length]),
      [["cable", 0]],
    );
  });

  test("ride along in the list of parcels without a date", () => {
    const undated = { eta_start: null, eta_end: null } as const;
    const box = { ...BOX, ...undated };
    const lamp = order("lamp", { ...undated, status: "out_for_delivery" });
    const card = new ParcelsListCard() as unknown as {
      _snapshots: { snapshot: Snapshot | null };
      _filter: string;
      _list(): { boxes: { parcel: Parcel; riders: Parcel[] }[] };
    };
    card._snapshots.snapshot = snapshot([box, lamp]);
    card._filter = "all";
    assert.deepEqual(
      card._list().boxes.map((row) => [row.parcel.id, row.riders.map((rider) => rider.id)]),
      [["box", ["lamp"]]],
    );
    card._snapshots.snapshot = snapshot([lamp]);
    assert.deepEqual(
      card._list().boxes.map((row) => [row.parcel.id, row.riders.length]),
      [["lamp", 0]],
    );
  });

  test("someone else's private parcel never rides along", () => {
    const hidden = order("gift", { restricted: true });
    assert.deepEqual(week([BOX, hidden]), [
      ["box", []],
      ["gift", []],
    ]);
  });
});

describe("mayHoldLine", () => {
  test("names a box's orders as #48 does, the +N of the others last", () => {
    assert.equal(mayHoldLine([]), null);
    assert.equal(mayHoldLine([HAT]), "May hold 1 order");
    assert.equal(mayHoldLine([HAT, order("vase")]), "May hold 2 orders");
    assert.equal(mayHoldLine([CABLE]), "May hold 1 order: Cabo USB-C 2 m");
    assert.equal(
      mayHoldLine([CABLE, CASE, HAT]),
      "May hold 3 orders: Cabo USB-C 2 m; Capa; +1",
    );
    assert.equal(
      mayHoldLine([CABLE, { ...CASE, order_label: "  Capa \n azul " }]),
      "May hold 2 orders: Cabo USB-C 2 m; Capa azul",
    );
    assert.equal(
      mayHoldLine([CABLE, CASE, HAT], { more: true, spoken: true }),
      "May hold 3 more: Cabo USB-C 2 m; Capa; and 1 more",
    );
    assert.equal(mayHoldLine([CABLE, CASE, HAT], { short: true }), "May hold 3 orders");
  });

  test("says where their status matters: out before the box is, not confirmed once it came", () => {
    const out = { ...CABLE, status: "out_for_delivery" } as const;
    const came = { ...CASE, status: "delivered" } as const;
    const expected = { status: "in_transit" } as const;
    assert.equal(
      mayHoldLine([out, CASE], { box: expected }),
      "May hold 2 orders, 1 out for delivery: Cabo USB-C 2 m; Capa",
    );
    assert.equal(
      mayHoldLine([out], { box: expected }),
      "May hold 1 order, out for delivery: Cabo USB-C 2 m",
    );
    assert.equal(mayHoldLine([out, CASE], { box: BOX }), "May hold 2 orders: Cabo USB-C 2 m; Capa");
    const delivered = { status: "delivered" } as const;
    assert.equal(
      mayHoldLine([CABLE, CASE], { box: delivered }),
      "May have held 2 orders, not confirmed: Cabo USB-C 2 m; Capa",
    );
    // Once one is confirmed, it names only the other (#46 review 3).
    assert.equal(
      mayHoldLine([CABLE, came], { box: delivered }),
      "May have held 2 orders, 1 not confirmed: Cabo USB-C 2 m",
    );
    assert.equal(
      mayHoldLine([came, HAT, CABLE], { box: delivered, spoken: true }),
      "May have held 3 orders, 2 not confirmed: Cabo USB-C 2 m; and 1 more",
    );
    assert.equal(mayHoldLine([came], { box: delivered }), "May have held 1 order: Capa");
  });

  test("in short, fits a narrow column with its status (#46 review 3)", () => {
    const out = { ...CABLE, status: "out_for_delivery" } as const;
    const came = { ...CASE, status: "delivered" } as const;
    const short = { short: true } as const;
    assert.equal(
      mayHoldLine([out, CASE, HAT], { ...short, box: { status: "in_transit" } }),
      "May hold 3 · 1 out",
    );
    assert.equal(
      mayHoldLine([out, CASE], { ...short, more: true, box: { status: "in_transit" } }),
      "May hold 2 more · 1 out",
    );
    assert.equal(
      mayHoldLine([CABLE, came], { ...short, box: { status: "delivered" } }),
      "May have held 2 · 1 not confirmed",
    );
    assert.equal(mayHoldLine([came], { ...short, box: { status: "delivered" } }), "May have held 1 order");
  });
});

describe("a box's chip", () => {
  test("says what it may hold instead of items it doesn't know, the +1 kept", () => {
    const html = renderText(
      renderChip(BOX, { ...OPTIONS, riders: [CABLE, CASE, HAT], possibly: "Possibly: Lamp" }),
    );
    // In a narrow column, only how many; a screen reader hears "and 1 more".
    assert.match(
      html,
      /<span class="chip-hold" data-may-hold><span class="may-full"><span class="chip-orders">May hold 3 orders: Cabo USB-C 2 m; Capa;<\/span><span class="chip-more">\+1<\/span><\/span><span class="may-short">May hold 3 orders<\/span><\/span>/,
    );
    assert.doesNotMatch(html, /Items not known yet|Possibly/);
    assert.match(html, /aria-label="[^"]*, May hold 3 orders: Cabo USB-C 2 m; Capa; and 1 more"/);
    assert.match(html, /data-riders="cable case hat"/);
  });

  test("says it under the orders it carries, as more", () => {
    const carrying = {
      ...BOX,
      name: "2 orders: Escova; Pilhas",
      carried_orders: 2,
    };
    const html = renderText(renderChip(carrying, { ...OPTIONS, riders: [CABLE] }));
    assert.match(
      html,
      /<span class="chip-items">2 orders: Escova; Pilhas<\/span> <span class="chip-hold" data-may-hold><span class="may-full"><span class="chip-orders">May hold 1 more: Cabo USB-C 2 m<\/span><\/span><span class="may-short">May hold 1 more<\/span><\/span> <\/span>/,
    );
    assert.match(html, /aria-label="[^"]*, 2 orders: Escova; Pilhas, May hold 1 more: Cabo USB-C 2 m"/);
  });

  test("without riders, is as before", () => {
    const html = renderText(renderChip(BOX, OPTIONS));
    assert.doesNotMatch(html, /May hold|data-riders/);
    assert.match(html, /Items not known yet/);
  });
});

describe("details", () => {
  test("list what a package may hold, and where an order may be", () => {
    const hidden = makeParcel({ id: "box2", restricted: true });
    const lamp = order("lamp", { rides_with: ["box", "box2"] });
    const list = [BOX, hidden, lamp, CABLE, HAT];
    assert.deepEqual(
      ridersOf(list, BOX).map((parcel) => parcel.id),
      ["cable", "hat", "lamp"],
    );
    assert.deepEqual(ridersOf(list, hidden), []);
    assert.deepEqual(
      holdersOf(list, lamp).map((parcel) => parcel.id),
      ["box"],
    );
    assert.deepEqual(holdersOf(list, BOX), []);
  });
});

describe("normalizeParcel", () => {
  test("reads the packages an order rides along with defensively", () => {
    const read = normalizeParcel({ id: "o1", rides_with: ["box", 3, null], order_label: "Capa" });
    assert.deepEqual([read?.rides_with, read?.order_label], [["box"], "Capa"]);
    const broken = normalizeParcel({ id: "o1", rides_with: "box", order_label: 7 });
    assert.deepEqual([broken?.rides_with, broken?.order_label], [[], null]);
  });
});

describe("an order out for delivery riding along (#46 review)", () => {
  // The box is only expected today; Amazon says the order is out for delivery.
  const box = { ...BOX, status: "in_transit", status_time: "2026-07-14T09:00:00Z" } as const;
  const out = order("cable", {
    order_label: "Cabo USB-C 2 m",
    status: "out_for_delivery",
    status_time: "2026-07-15T07:00:00Z",
  });
  const LINE = /May hold 2 orders, 1 out for delivery: Cabo USB-C 2 m; Capa/;

  function render(card: object, parcels: readonly Parcel[]): string {
    const host = card as {
      _snapshots: { snapshot: Snapshot | null };
      _filter: string;
      setConfig(config: unknown): void;
      render(): unknown;
    };
    Object.defineProperty(host, "parentNode", { value: { localName: "hui-card" } });
    host.setConfig({});
    host._snapshots.snapshot = snapshot(parcels);
    host._filter = "all";
    return renderText(host.render());
  }

  test("every card shows the box as coming now: one status for one box (#46 review 3)", () => {
    for (const card of [new ParcelsWeekCard(), new ParcelsTodayCard()]) {
      const html = render(card, [box, out, CASE]);
      assert.match(html, LINE);
      assert.match(html, /--chip-color: var\(--warning-color, #ffa600\)/);
      assert.match(html, /aria-label="Amazon, carrier Correos Express, Out for delivery, /);
    }
  });

  test("an order out for delivery that two boxes may hold makes neither out (#46 review 3)", () => {
    const other = { ...box, id: "box2", tracking_number: "3230000000000022" };
    const shared = { ...out, rides_with: ["box", "box2"] };
    for (const card of [new ParcelsWeekCard(), new ParcelsTodayCard()]) {
      const html = render(card, [box, other, shared, CASE]);
      // The line still says it.
      assert.match(html, /1 out for delivery/);
      assert.doesNotMatch(html, /--chip-color: var\(--warning-color, #ffa600\)/);
    }
  });

  test("the list's box without a date says so", () => {
    const undated = { eta_start: null, eta_end: null } as const;
    const html = render(new ParcelsListCard(), [
      { ...box, ...undated },
      { ...out, ...undated },
      { ...CASE, ...undated, status: "out_for_delivery", status_time: "2026-07-15T07:00:00Z" },
    ]);
    // Both are out.
    assert.match(html, /May hold 2 orders, out for delivery: Cabo USB-C 2 m; Capa/);
  });

  test("once the box is out it says only what it may hold; once it came, not confirmed", () => {
    const outHtml = renderText(
      renderChip({ ...box, status: "out_for_delivery" }, { ...OPTIONS, riders: [out, CASE] }),
    );
    assert.match(outHtml, /<span class="chip-hold" data-may-hold>.*May hold 2 orders: Cabo USB-C 2 m; Capa</);
    assert.doesNotMatch(outHtml, /out for delivery:/);
    // Muted, never read as delivered under the tick.
    const came = renderText(
      renderChip(
        { ...box, status: "delivered", delivered_at: "2026-07-15T10:00:00Z" },
        { ...OPTIONS, riders: [out, CASE] },
      ),
    );
    assert.match(
      came,
      /<span class="chip-hold unconfirmed long" data-may-hold>.*May have held 2 orders, not confirmed: Cabo USB-C 2 m; Capa</,
    );
    assert.match(came, /aria-label="[^"]*Delivered[^"]*, May have held 2 orders, not confirmed: /);
  });
});
