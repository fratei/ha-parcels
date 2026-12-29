import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import { todayCardConfig } from "../src/config.ts";
import { normalizeSnapshot } from "../src/normalize.ts";
import { STRINGS } from "../src/strings.ts";
import { ParcelsTodayCard, VISIBILITY_EVENT } from "../src/today-card.ts";
import { isEmptyView, todayView } from "../src/today.ts";
import type { CustomerReturn, Parcel, Snapshot } from "../src/types.ts";
import { makeParcel, makeReturn } from "./helpers.ts";
import { renderText } from "./render.ts";

/** Wednesday 6 March 2030, in Lisbon. */
const TODAY = "2030-03-06";
const TOMORROW = "2030-03-07";
const ALEX = "person.alex";
const SAM = "person.sam";

function on(id: string, day: string, overrides: Partial<Parcel> = {}): Parcel {
  return makeParcel({
    id,
    merchant: `Shop ${id}`,
    eta_start: day,
    eta_end: day,
    ...overrides,
  });
}

function snapshot(parcels: readonly Parcel[], returns: readonly CustomerReturn[] = []): Snapshot {
  return {
    ...normalizeSnapshot({
      settings: {
        today: TODAY,
        time_zone: "Europe/Lisbon",
        user_is_admin: true,
      },
    }),
    parcels: [...parcels],
    returns: [...returns],
  };
}

describe("todayView", () => {
  test("today's parcels: late ones first, then timed ones, then by name", () => {
    const view = todayView(
      snapshot([
        on("expected", TODAY, { window_start: "13:00", window_end: "14:00" }),
        on("late", "2030-03-04"),
        makeParcel({
          id: "out",
          merchant: "Out",
          status: "out_for_delivery",
          status_time: "2030-03-06T07:00:00+00:00",
        }),
        makeParcel({
          id: "done",
          merchant: "Done",
          status: "delivered",
          delivered_at: "2030-03-06T10:00:00+00:00",
        }),
        makeParcel({
          id: "ready",
          merchant: "Ready",
          status: "ready_for_pickup",
          status_time: "2030-03-05T09:00:00+00:00",
        }),
        on("range", "2030-03-05", { eta_end: TOMORROW }),
        on("by-today", "2030-03-04", { eta_end: TODAY }),
        on("archived", TODAY, { archived: true }),
        on("cancelled", TODAY, { status: "cancelled" }),
        on("yesterday", "2030-03-05", {
          status: "delivered",
          delivered_at: "2030-03-05T10:00:00+00:00",
        }),
      ]),
      null,
    );
    assert.deepEqual(
      view.boxes.map((box) => [box.parcel.id, box.placement.kind]),
      [
        ["late", "late"],
        ["expected", "eta"],
        ["done", "delivered"],
        ["out", "eta"],
        ["ready", "pickup"],
        ["by-today", "eta"],
      ],
    );
    // Expected from yesterday to tomorrow, it's expected by tomorrow, as the sensors count it.
    assert.deepEqual(
      [view.next?.parcel.id, view.next?.from, view.next?.day],
      ["range", "2030-03-05", TOMORROW],
    );
  });

  test("the next delivery: the soonest by the day it's expected by, timed ones first", () => {
    const view = todayView(
      snapshot([
        on("friday", "2030-03-08"),
        on("also", TOMORROW, { merchant: "Also" }),
        on("timed", TOMORROW, { window_start: "09:00", window_end: "12:00" }),
        on("week", "2030-03-07", {
          eta_start: "2030-03-07",
          eta_end: "2030-03-11",
        }),
      ]),
      null,
    );
    assert.equal(view.boxes.length, 0);
    assert.equal(view.next?.parcel.id, "timed");
    assert.equal(view.next?.day, TOMORROW);
    assert.equal(view.next?.more, 1);
    const untimed = todayView(
      snapshot([
        on("zed", TOMORROW, { merchant: "Zed" }),
        on("also", TOMORROW, { merchant: "Also" }),
      ]),
      null,
    );
    assert.equal(untimed.next?.parcel.id, "also");
    const ranged = todayView(snapshot([on("week", "2030-03-08", { eta_end: "2030-03-11" })]), null);
    assert.deepEqual(
      [ranged.next?.from, ranged.next?.day, ranged.next?.windowStart],
      ["2030-03-08", "2030-03-11", null],
    );
  });

  test("a next attempt after a missed delivery, unless a later day came", () => {
    const missed = makeParcel({
      id: "missed",
      status: "attempted",
      status_time: "2030-03-05T15:00:00+00:00",
      eta_start: "2030-03-05",
      eta_end: "2030-03-05",
      next_attempt: TOMORROW,
    });
    // Missed yesterday, it's late today; its next attempt is tomorrow.
    const view = todayView(snapshot([missed]), null);
    assert.deepEqual(
      view.boxes.map((box) => box.placement.kind),
      ["late"],
    );
    const later = todayView(
      snapshot([
        {
          ...missed,
          status_time: "2030-03-04T15:00:00+00:00",
          eta_start: "2030-03-04",
          eta_end: "2030-03-04",
        },
      ]),
      null,
    );
    assert.equal(later.boxes.length, 1);
    const ahead = todayView(
      snapshot([
        {
          ...missed,
          status_time: "2030-03-06T08:00:00+00:00",
          eta_start: "2030-03-06",
          eta_end: "2030-03-06",
        },
      ]),
      null,
    );
    assert.equal(ahead.boxes[0]?.parcel.id, "missed");
    assert.equal(ahead.next, null);
  });

  test("a missed delivery waiting at a point is no next delivery", () => {
    const waiting = makeParcel({
      id: "waiting",
      status: "attempted",
      waiting: true,
      status_time: "2030-03-05T15:00:00+00:00",
      eta_start: TOMORROW,
      eta_end: TOMORROW,
    });
    const view = todayView(snapshot([waiting]), null);
    assert.equal(view.next, null);
    assert.deepEqual(
      view.boxes.map((box) => box.placement.kind),
      ["pickup"],
    );
  });

  test("one person's parcels, and those of no one in particular", () => {
    const parcels = [
      on("alex", TODAY, { owners: [ALEX] }),
      on("sam", TODAY, { owners: [SAM] }),
      on("shared", TODAY),
      on("both", TOMORROW, { owners: [ALEX, SAM] }),
    ];
    const returns = [
      makeReturn({ id: "r-alex", day: TODAY, owners: [ALEX] }),
      makeReturn({ id: "r-sam", day: TODAY, owners: [SAM] }),
      makeReturn({ id: "r-later", day: TOMORROW }),
    ];
    const alex = todayView(snapshot(parcels, returns), ALEX);
    assert.deepEqual(
      alex.boxes.map((box) => box.parcel.id),
      ["alex", "shared"],
    );
    assert.deepEqual(
      alex.returns.map((ret) => ret.id),
      ["r-alex"],
    );
    assert.equal(alex.next?.parcel.id, "both");
    const everyone = todayView(snapshot(parcels, returns), null);
    assert.equal(everyone.boxes.length, 3);
    assert.equal(everyone.returns.length, 2);
  });

  test("a parcel for someone is theirs too, as triggers count it", () => {
    const parcels = [on("for-sam", TODAY, { owners: [ALEX], recipient: SAM })];
    assert.deepEqual(
      todayView(snapshot(parcels), SAM).boxes.map((box) => box.parcel.id),
      ["for-sam"],
    );
    assert.deepEqual(
      todayView(snapshot(parcels), ALEX).boxes.map((box) => box.parcel.id),
      ["for-sam"],
    );
  });

  test("a private parcel for someone stays its owners', as a gift", () => {
    const parcels = [on("gift", TODAY, { owners: [ALEX], recipient: SAM, private: true })];
    assert.deepEqual(todayView(snapshot(parcels), SAM).boxes, []);
    assert.deepEqual(
      todayView(snapshot(parcels), ALEX).boxes.map((box) => box.parcel.id),
      ["gift"],
    );
  });

  test("an estimate is no delivery day", () => {
    const estimated = makeParcel({
      id: "est",
      estimate: { start: TOMORROW, end: TOMORROW } as never,
    });
    const view = todayView(snapshot([estimated]), null);
    assert.ok(isEmptyView(view));
  });
});

interface TodayHost {
  _snapshots: { snapshot: Snapshot | null; error: string | null };
  _config: ReturnType<typeof todayCardConfig>;
  preview: boolean;
  editMode: boolean;
  hidden: boolean;
  render(): unknown;
  getCardSize(): number;
  setConfig(config: unknown): void;
  getAttribute(name: string): string | null;
  hasAttribute(name: string): boolean;
  _syncHidden(): void;
  _shouldHide(): boolean;
  dispatchEvent(event: Event): boolean;
  getGridOptions(): Record<string, unknown>;
}

/** A card, by default in a dashboard's slot: Home Assistant's hui-card. */
function card(
  parcels: readonly Parcel[] | null,
  config: Record<string, unknown> = {},
  parent: unknown = { localName: "hui-card" },
): TodayHost {
  const host = new ParcelsTodayCard() as unknown as TodayHost;
  Object.defineProperty(host, "parentNode", { value: parent });
  host.setConfig(config);
  host._snapshots.snapshot = parcels ? snapshot(parcels) : null;
  return host;
}

describe("parcels-today-card", () => {
  test("its options: a title, a person, whether it hides and how it looks", () => {
    assert.deepEqual(todayCardConfig({ type: "custom:parcels-today-card" }), {
      type: "custom:parcels-today-card",
      title: undefined,
      person: null,
      hide_when_empty: true,
      appearance: "card",
    });
    assert.equal(todayCardConfig({ person: SAM, hide_when_empty: false }).person, SAM);
    assert.equal(todayCardConfig({ appearance: "plain" }).appearance, "plain");
    assert.throws(() => todayCardConfig({ person: "sam" }), {
      message: STRINGS.configPerson,
    });
    assert.throws(() => todayCardConfig({ hide_when_empty: "yes" }), {
      message: STRINGS.configHideWhenEmpty,
    });
    assert.throws(() => todayCardConfig({ appearance: "flat" }), {
      message: STRINGS.configAppearance,
    });
  });

  test("tells two orders of the same product apart by their order's end (#49)", () => {
    const twin = (id: string, number: string): Parcel =>
      on(id, TODAY, {
        merchant: "Amazon",
        order_numbers: [number],
        items: ["Escova de dentes elétrica Exemplo"],
      });
    const text = renderText(
      card([twin("a", "171-0000001-0012345"), twin("b", "171-0000002-0067890")]).render(),
    );
    assert.match(text, /data-tag>· Order …12345</);
    assert.match(text, /data-tag>· Order …67890</);
  });

  test("plain: marked for its frameless look, with each status as an icon", () => {
    const parcels = [
      on("out", TODAY, { status: "out_for_delivery" }),
      on("done", TODAY, { status: "delivered", status_time: "2030-03-06T09:00:00+00:00" }),
    ];
    const host = card(parcels, { appearance: "plain" });
    assert.equal(host.getAttribute("appearance"), "plain");
    const plain = renderText(host.render());
    assert.match(plain, /<ha-icon class="status-icon" icon="mdi:truck-delivery" aria-hidden="true">/);
    assert.match(plain, /<ha-icon class="status-icon" icon="mdi:package-check" aria-hidden="true">/);
    assert.doesNotMatch(plain, /class="check"/);

    host.setConfig({});
    assert.equal(host.hasAttribute("appearance"), false);
    const framed = renderText(host.render());
    assert.doesNotMatch(framed, /status-icon/);
    assert.match(framed, /<span class="check">✓<\/span>/);
  });

  test("shows today's boxes and the next delivery, whose title opens it", () => {
    const html = renderText(
      card([
        on("a", TODAY),
        on("b", TOMORROW, { window_start: "09:00", window_end: "12:00" }),
      ]).render(),
    );
    assert.match(html, /<h2 class="title" tabindex="-1">Today<\/h2>/);
    assert.match(html, /data-parcel-id="a"/);
    assert.doesNotMatch(html, /data-parcel-id="b"/);
    assert.match(html, /<span class="next-label">Next<\/span>/);
    assert.match(html, /data-next="b"[^>]*> Shop b <\/button>/);
    assert.match(html, /<span class="next-when">· Tomorrow 9:00 AM–12:00 PM<\/span>/);
  });

  test("says when there's nothing today, and someone else's private parcel isn't a link", () => {
    const html = renderText(
      card([on("p", "2030-03-09", { restricted: true, merchant: null })], {
        title: "",
      }).render(),
    );
    assert.match(html, /<p class="empty">Nothing today<\/p>/);
    assert.match(html, /<span class="next-title">Private parcel<\/span>/);
    assert.doesNotMatch(html, /class="title"/);
  });

  test("hides while there's nothing, and tells Home Assistant once", () => {
    const host = card([]);
    const events: Event[] = [];
    host.dispatchEvent = (event: Event) => {
      events.push(event);
      return true;
    };
    host._syncHidden();
    assert.equal(host.hidden, true);
    assert.equal(renderText(host.render()), "");
    assert.equal(host.getCardSize(), 0);
    host._syncHidden();
    assert.equal(events.length, 1);
    assert.equal(events[0]?.type, VISIBILITY_EVENT);
    assert.deepEqual((events[0] as CustomEvent).detail, { value: false });

    host._snapshots.snapshot = snapshot([on("a", TODAY)]);
    host._syncHidden();
    assert.equal(host.hidden, false);
    assert.equal(events.length, 2);
  });

  test("hidden while loading, shown when loading failed or the option is off", () => {
    const loading = card(null);
    assert.equal(loading._shouldHide(), true);
    loading._snapshots.error = "offline";
    assert.equal(loading._shouldHide(), false);
    assert.equal(card([], { hide_when_empty: false })._shouldHide(), false);
  });

  test("never hidden while editing, where it says when it hides", () => {
    for (const flag of ["preview", "editMode"] as const) {
      const host = card([]);
      host[flag] = true;
      assert.equal(host._shouldHide(), false);
      assert.match(
        renderText(host.render()),
        new RegExp(STRINGS.todayHiddenNote.replace(".", "\\.")),
      );
    }
  });

  test("hides only in a dashboard's slot: the card picker shows it with its note", () => {
    const note = new RegExp(STRINGS.todayHiddenNote.replace(".", "\\."));
    // Behind the slot's shadow root, it's in the slot too.
    assert.equal(card([], {}, { host: { localName: "hui-card" } })._shouldHide(), true);
    for (const parent of [null, { localName: "div" }, { host: { localName: "hui-card-picker" } }]) {
      const host = card([], {}, parent);
      assert.equal(host._shouldHide(), false);
      assert.match(renderText(host.render()), note);
    }
    assert.doesNotMatch(renderText(card([], { hide_when_empty: false }, null).render()), note);
  });

  test("takes the section's whole width", () => {
    assert.equal(card([]).getGridOptions().columns, 12);
  });
});
