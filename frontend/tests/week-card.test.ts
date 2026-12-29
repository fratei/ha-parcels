import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import { repeat } from "lit/directives/repeat.js";

import { chipSelector } from "../src/chip.ts";
import { FILTER_EVENT, PARCEL_FILTERS, type ParcelFilter } from "../src/filter.ts";
import { ParcelsListCard } from "../src/list-card.ts";
import { normalizeSnapshot } from "../src/normalize.ts";
import type { WeekLayout } from "../src/placement.ts";
import { REVIEW_DONE_EVENT, SHOW_REVIEW_EVENT, type ReviewDone } from "../src/review-state.ts";
import { STRINGS } from "../src/strings.ts";
import type { Concern, MergeSuggestion, Parcel, ReviewItem, Snapshot } from "../src/types.ts";
import { ParcelsWeekCard } from "../src/week-card.ts";
import { makeParcel } from "./helpers.ts";
import { listener, renderText } from "./render.ts";

interface WeekHost {
  _snapshots: { snapshot: Snapshot | null };
  _filter: ParcelFilter;
  _narrow: boolean;
  _weekOffset: number;
  _layout(): WeekLayout | null;
  _renderAttention(snapshot: Snapshot): unknown;
  _renderLater(snapshot: Snapshot, layout: WeekLayout): unknown;
  _renderNotMine(snapshot: Snapshot, layout: WeekLayout): unknown;
  openDetails: (parcel: Parcel, opener: HTMLElement | null) => void;
  _renderStacked(snapshot: Snapshot, layout: WeekLayout, range: string): unknown;
  _showAttention(): void;
  _showReview(): void;
  showActionError(message: string): void;
  render(): unknown;
  _onReviewDone(event: Event): void;
  announce(message: string): void;
  renderRoot: unknown;
  hidden: boolean;
}

/** Wednesday 6 March 2030. */
const TODAY = "2030-03-06";

function expectedOn(id: string, day: string, overrides: Partial<Parcel> = {}): Parcel {
  return makeParcel({ id, merchant: `Shop ${id}`, eta_start: day, eta_end: day, ...overrides });
}

const LATE = [expectedOn("a", "2030-03-04"), expectedOn("b", "2030-03-05")];
const NOT_LATE = [
  expectedOn("c", TODAY),
  expectedOn("d", "2030-03-04", { status: "delivered", delivered_at: "2030-03-04T10:00:00+00:00" }),
  expectedOn("e", "2030-03-04", { status: "cancelled" }),
  expectedOn("f", "2030-03-04", { status: "returned" }),
  expectedOn("g", "2030-03-04", { archived: true }),
];

interface Options {
  admin?: boolean;
  review?: number;
  suggestions?: number;
  filter?: ParcelFilter;
}

function weekCard(parcels: readonly Parcel[], options: Options = {}): WeekHost {
  const card = new ParcelsWeekCard() as unknown as WeekHost;
  const settings = { today: TODAY, time_zone: "Europe/Lisbon", user_is_admin: options.admin ?? true };
  card._snapshots.snapshot = {
    ...normalizeSnapshot({ settings }),
    parcels: [...parcels],
    review: Array.from({ length: options.review ?? 0 }, (_, index) => ({ id: `r${index}` }) as ReviewItem),
    merge_suggestions: Array.from(
      { length: options.suggestions ?? 0 },
      (_, index) => ({ id: `m${index}` }) as MergeSuggestion,
    ),
  };
  card._filter = options.filter ?? "all";
  return card;
}

function attention(card: WeekHost): unknown {
  const snapshot = card._snapshots.snapshot;
  assert.ok(snapshot);
  return card._renderAttention(snapshot);
}

/** The visible text, without tags. */
function plain(value: unknown): string {
  return renderText(value)
    .replace(/<[^>]*>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

const STUCK: Concern = {
  reason: "stuck",
  expected: null,
  since: false,
  days: 5,
  last_news: null,
  window_start: null,
  window_end: null,
  at: null,
};

describe("the week card's attention line", () => {
  test("counts the parcels that need attention and what needs review", () => {
    const card = weekCard([...LATE, ...NOT_LATE], { review: 1 });
    assert.equal(plain(attention(card)), "2 need attention · 1 to review");
    assert.match(renderText(attention(card)), /^<p class="attention">/);
  });

  test("counts what the integration says needs attention, a shipment's packages once", () => {
    const quiet = (id: string, group: string | null): Parcel =>
      makeParcel({ id, merchant: `Shop ${id}`, shipment_group: group, attention: [STUCK] });
    assert.equal(plain(attention(weekCard([quiet("h", null)]))), "1 needs attention");
    const box = [quiet("h", "h"), quiet("i", "h"), quiet("j", null)];
    assert.equal(plain(attention(weekCard([...box, ...LATE]))), "4 need attention");
  });

  test("tells only administrators what needs review", () => {
    assert.equal(plain(attention(weekCard(LATE, { review: 2 }))), "2 need attention · 2 to review");
    assert.equal(plain(attention(weekCard(LATE, { admin: false, review: 2 }))), "2 need attention");
    assert.equal(plain(attention(weekCard(NOT_LATE, { review: 1 }))), "1 to review");
  });

  test("tells everyone else about the possible duplicates theirs to decide", () => {
    assert.equal(plain(attention(weekCard(NOT_LATE, { admin: false, suggestions: 1 }))), "1 to review");
    const both = weekCard(LATE, { admin: false, review: 3, suggestions: 2 });
    assert.equal(plain(attention(both)), "2 need attention · 2 to review");
  });

  test("is left out when nothing needs attention or review", () => {
    assert.equal(renderText(attention(weekCard(NOT_LATE))), "");
    assert.equal(renderText(attention(weekCard(NOT_LATE, { admin: false, review: 3 }))), "");
  });

  test("counts them whatever the chosen filter shows", () => {
    assert.equal(plain(attention(weekCard(LATE, { filter: "recent" }))), "2 need attention");
    assert.equal(plain(attention(weekCard(LATE, { filter: "completed", review: 1 }))), "2 need attention · 1 to review");
  });

  test("follows a new snapshot on the same card", () => {
    const card = weekCard(LATE);
    assert.equal(plain(attention(card)), "2 need attention");
    const snapshot = card._snapshots.snapshot;
    assert.ok(snapshot);
    card._snapshots.snapshot = { ...snapshot, parcels: [LATE[0] as Parcel] };
    assert.equal(plain(attention(card)), "1 needs attention");
  });

  test("its link shows them: Needs attention on every card, back to this week", () => {
    const card = weekCard(LATE);
    assert.equal(listener(attention(card), STRINGS.attentionLabel), card._showAttention);
    const host = globalThis as { window?: unknown };
    const saved = host.window;
    const page = new EventTarget();
    const told: unknown[] = [];
    page.addEventListener(FILTER_EVENT, (event) => told.push((event as CustomEvent<unknown>).detail));
    host.window = page;
    try {
      card._weekOffset = -2;
      card._showAttention();
    } finally {
      host.window = saved;
    }
    assert.equal(card._weekOffset, 0);
    assert.equal(card._filter, "attention");
    assert.deepEqual(told, ["attention"]);
  });

  test("its review link asks the review card to show Needs review, or says to add one", () => {
    const card = weekCard([], { review: 1 });
    assert.equal(listener(attention(card), STRINGS.attentionReviewLabel), card._showReview);
    const errors: string[] = [];
    card.showActionError = (message) => errors.push(message);
    const host = globalThis as { window?: unknown };
    const saved = host.window;
    const page = new EventTarget();
    host.window = page;
    try {
      card._showReview();
      assert.deepEqual(errors, [STRINGS.reviewCardMissing]);
      page.addEventListener(SHOW_REVIEW_EVENT, (event) => event.preventDefault());
      card._showReview();
      assert.equal(errors.length, 1);
    } finally {
      host.window = saved;
    }
  });
});

describe("the week card's line for parcels not for this home", () => {
  function line(card: WeekHost): unknown {
    const snapshot = card._snapshots.snapshot;
    const layout = card._layout();
    assert.ok(snapshot && layout);
    return card._renderNotMine(snapshot, layout);
  }

  const NOT_MINE = expectedOn("x", TODAY, { status: "out_for_delivery", archived: true, not_mine: true });

  test("names them under the week, whatever the filter, and leaves them off its days", () => {
    for (const filter of PARCEL_FILTERS) {
      const card = weekCard([...LATE, NOT_MINE], { filter });
      assert.equal(plain(line(card)), "Not for this home: Shop x");
      const layout = card._layout();
      assert.ok(layout);
      assert.ok(!layout.items.some((item) => item.type === "parcel" && item.parcel.id === "x"));
    }
  });

  test("opens the parcel's details, where Undo brings it back", () => {
    const card = weekCard([NOT_MINE]);
    const opened: string[] = [];
    card.openDetails = (parcel) => {
      opened.push(parcel.id);
    };
    assert.match(renderText(line(card)), /aria-label="Shop x, not for this home"/);
    const open = listener(line(card), "data-not-mine");
    assert.equal(typeof open, "function");
    (open as (event: Event) => void)({ currentTarget: null } as unknown as Event);
    assert.deepEqual(opened, ["x"]);
  });

  /** The parcels a line's names are keyed to, in order: a keyed name leaves with its parcel. */
  function keys(value: unknown): unknown[] {
    const kind = (repeat([], () => "") as unknown as { _$litDirective$: unknown })._$litDirective$;
    const values = (value as { values: readonly unknown[] }).values;
    const names = values.find(
      (item) =>
        typeof item === "object" &&
        item !== null &&
        (item as { _$litDirective$?: unknown })._$litDirective$ === kind,
    ) as { values: [readonly unknown[], (item: unknown, index: number) => unknown] } | undefined;
    assert.ok(names);
    const [items, key] = names.values;
    return items.map((item, index) => key(item, index));
  }

  test("after Undo, focus goes back to the parcel's box, not to another name", () => {
    const y = expectedOn("y", TODAY, { archived: true, not_mine: true });
    const z = expectedOn("z", TODAY, { archived: true, not_mine: true });
    const card = weekCard([y, z]);
    assert.deepEqual(keys(line(card)), ["y", "z"]);

    const focused: string[] = [];
    let close: (() => void) | undefined;
    const dialog = {
      open: (_id: string, onClose: () => void) => {
        close = onClose;
        return Promise.resolve();
      },
    };
    const box = { focus: () => focused.push("box z") };
    const host = globalThis as { CSS?: unknown };
    host.CSS = { escape: (value: string) => value };
    try {
      card.renderRoot = {
        querySelector: (selector: string) =>
          selector === "parcels-details-dialog" ? dialog : selector === chipSelector("z") ? box : null,
      };
      const name = { isConnected: true, focus: () => focused.push("name") };
      card.openDetails(z, name as unknown as HTMLElement);
      // Undo brings z back to the week; its name leaves the line with its button.
      const snapshot = card._snapshots.snapshot;
      assert.ok(snapshot);
      card._snapshots.snapshot = { ...snapshot, parcels: [y, { ...z, archived: false, not_mine: false }] };
      assert.deepEqual(keys(line(card)), ["y"]);
      const layout = card._layout();
      assert.ok(layout?.items.some((item) => item.type === "parcel" && item.parcel.id === "z"));
      name.isConnected = false;
      close?.();
      assert.deepEqual(focused, ["box z"]);
    } finally {
      delete host.CSS;
    }
  });

  test("focus left on a name brought back goes to the parcel's box once it leaves", () => {
    // Escape before the details show the Undo: focus is back on the name when
    // the update takes it off the line.
    const card = weekCard([
      expectedOn("y", TODAY, { archived: true, not_mine: true }),
      expectedOn("z", TODAY),
    ]) as unknown as WeekHost & {
      willUpdate(changed: Map<string, unknown>): void;
      _restoreFocus(): void;
    };
    class Element {
      readonly dataset = { notMine: "z" };
      closest(selector: string): Element | null {
        return selector === "[data-not-mine]" ? this : null;
      }
    }
    const root: { activeElement: Element | null } = { activeElement: new Element() };
    const focused: string[] = [];
    const host = globalThis as { CSS?: unknown; HTMLElement?: unknown; document?: unknown };
    const body = {};
    host.CSS = { escape: (value: string) => value };
    host.HTMLElement = Element;
    host.document = { body, activeElement: body };
    try {
      Object.defineProperty(card, "shadowRoot", { value: root });
      card.renderRoot = {
        querySelector: (selector: string) =>
          selector === chipSelector("z") ? { focus: () => focused.push("box z") } : null,
      };
      card.willUpdate(new Map());
      root.activeElement = null;
      card._restoreFocus();
      assert.deepEqual(focused, ["box z"]);
    } finally {
      delete host.CSS;
      delete host.HTMLElement;
      delete host.document;
    }
  });

  test("names a late one and one without a date in today's week, each other one in its week", () => {
    const late = expectedOn("y", "2030-03-02", { archived: true, not_mine: true });
    const undated = makeParcel({ id: "z", merchant: "Shop z", archived: true, not_mine: true });
    const nextWeek = expectedOn("n", "2030-03-12", { archived: true, not_mine: true });
    const archived = expectedOn("p", TODAY, { archived: true });
    const card = weekCard([late, undated, nextWeek, archived]);
    assert.equal(plain(line(card)), "Not for this home: Shop y · Shop z");
    card._weekOffset = 1;
    assert.equal(plain(line(card)), "Not for this home: Shop n");
    card._weekOffset = -1;
    assert.equal(renderText(line(card)), "");
  });
});

describe("the list card's plain appearance", () => {
  test("marks the card for its frameless look, with each status as an icon", () => {
    const list = new ParcelsListCard() as unknown as WeekHost & {
      setConfig(config: unknown): void;
      getAttribute(name: string): string | null;
    };
    list.setConfig({ appearance: "plain" });
    list._snapshots.snapshot = {
      ...normalizeSnapshot({ settings: { today: TODAY, time_zone: "Europe/Lisbon" } }),
      parcels: [makeParcel({ id: "u", merchant: "Shop u", status: "shipped" })],
    };
    assert.equal(list.getAttribute("appearance"), "plain");
    const html = renderText(list.render());
    assert.match(html, /<ha-icon class="status-icon" icon="mdi:truck-fast" aria-hidden="true">/);
  });
});

describe("the week card's line for parcels needing attention in a later week", () => {
  function later(card: WeekHost): unknown {
    const snapshot = card._snapshots.snapshot;
    const layout = card._layout();
    assert.ok(snapshot && layout);
    return card._renderLater(snapshot, layout);
  }

  const DELAYED: Concern = { ...STUCK, reason: "delayed", days: null };
  const NEXT_WEEK = [
    expectedOn("n", "2030-03-11", { attention: [DELAYED] }),
    expectedOn("m", "2030-03-20", { attention: [DELAYED] }),
    expectedOn("q", "2030-03-12"),
  ];

  test("under Needs attention, counts them and goes to the first such week", () => {
    const card = weekCard([...LATE, ...NEXT_WEEK], { filter: "attention" });
    assert.equal(plain(attention(card)), "4 need attention");
    const line = later(card);
    assert.equal(plain(line), "2 more in later weeks");
    const go = listener(line, STRINGS.attentionLaterLabel);
    assert.equal(typeof go, "function");
    (go as () => void)();
    assert.equal(card._weekOffset, 1);
    assert.equal(plain(later(card)), "1 more in a later week");
    (listener(later(card), STRINGS.attentionLaterLabel) as () => void)();
    assert.equal(card._weekOffset, 2);
    assert.equal(renderText(later(card)), "");
  });

  test("moves focus to the first box needing attention in the week it opens", async () => {
    const card = weekCard([...LATE, ...NEXT_WEEK], { filter: "attention" });
    const focused: string[] = [];
    const button = { focus: () => focused.push("chip-main") };
    const chip = {
      scrollIntoView: () => {},
      querySelector: (selector: string) => (selector === "button.chip-main" ? button : null),
    };
    card.renderRoot = { querySelector: (selector: string) => (selector === ".chip.attention" ? chip : null) };
    // Never connected, it never updates: what waits for its next render runs at once instead.
    Object.defineProperty(card, "updateComplete", { value: Promise.resolve(true) });
    (listener(later(card), STRINGS.attentionLaterLabel) as () => void)();
    await new Promise((resolve) => setTimeout(resolve, 0));
    assert.equal(card._weekOffset, 1);
    assert.deepEqual(focused, ["chip-main"]);
  });

  test("is left out under other filters, and when every one is in the week", () => {
    assert.equal(renderText(later(weekCard([...LATE, ...NEXT_WEEK]))), "");
    assert.equal(renderText(later(weekCard([...LATE, ...NEXT_WEEK], { filter: "active" }))), "");
    assert.equal(renderText(later(weekCard(LATE, { filter: "attention" }))), "");
  });
});

describe("the stacked week on a narrow card", () => {
  function stacked(parcels: readonly Parcel[]): string {
    const card = weekCard(parcels);
    card._narrow = true;
    const snapshot = card._snapshots.snapshot;
    const layout = card._layout();
    assert.ok(snapshot && layout);
    return renderText(card._renderStacked(snapshot, layout, "range"));
  }

  test("lists the late parcels in a Late group before today", () => {
    const text = stacked([...LATE, expectedOn("c", TODAY)]);
    const group = text.indexOf('<li class="day late-group">');
    const today = text.indexOf('aria-current="date"');
    assert.ok(group >= 0 && group < today, text);
    assert.equal(plain(text.slice(group, today)).startsWith(`${STRINGS.lateGroup} `), true);
    for (const id of ["a", "b"]) {
      const chip = `data-parcel-id="${id}"`;
      const at = text.indexOf(chip);
      assert.ok(group < at && at < today, `${id} is in the Late group`);
      assert.equal(text.indexOf(chip, at + 1), -1, `${id} is shown once`);
    }
    assert.ok(text.indexOf('data-parcel-id="c"') > today);
  });

  test("shows today as free when only late parcels are there", () => {
    const text = stacked(LATE);
    const today = text.slice(text.lastIndexOf("<li", text.indexOf('aria-current="date"')));
    assert.match(today, /^<li class="day compact today"/);
    assert.ok(plain(today).includes(STRINGS.noDeliveriesThisDay));
  });

  test("has no Late group when nothing is late", () => {
    assert.equal(stacked(NOT_LATE).includes("late-group"), false);
  });
});

describe("a box over several days in the stacked week (#46 review 3)", () => {
  test("says what it may hold on its orders' day only", () => {
    const box = expectedOn("box", "2030-03-05", {
      eta_end: "2030-03-07",
      merchant: "Amazon",
      carrier: "correos_express",
      carrier_name: "Correos Express",
      tracking_number: "3230000000000011",
    });
    const order = expectedOn("order", TODAY, {
      merchant: "Amazon",
      order_numbers: ["405-1234567-0000001"],
      order_label: "Escova",
      rides_with: ["box"],
    });
    const card = weekCard([box, order]);
    card._narrow = true;
    const snapshot = card._snapshots.snapshot;
    assert.ok(snapshot);
    // The box's question about the order, which "Possibly" would name.
    card._snapshots.snapshot = {
      ...snapshot,
      merge_suggestions: [
        { id: "m1", reason: "box_more", parcel: box, candidates: [{ ...order, items: ["Escova"] }] },
      ] as unknown as MergeSuggestion[],
    };
    const layout = card._layout();
    assert.ok(layout);
    const text = renderText(card._renderStacked(card._snapshots.snapshot, layout, "range"));
    assert.equal(text.match(/data-parcel-id="box"/g)?.length, 3);
    assert.equal(text.match(/data-may-hold/g)?.length, 1);
    const today = text.indexOf('aria-current="date"');
    const line = text.indexOf("data-may-hold");
    assert.ok(today < line && line < text.indexOf('<li class="day', today), "on today");
    // Its other days don't name them as "Possibly" (#49 review 5).
    assert.doesNotMatch(text, /Possibly/);
    const alone = weekCard([box]);
    alone._snapshots.snapshot = {
      ...card._snapshots.snapshot,
      parcels: [box],
    };
    alone._narrow = true;
    const without = alone._layout();
    assert.ok(without);
    assert.match(
      renderText(alone._renderStacked(alone._snapshots.snapshot, without, "range")),
      /Possibly: Escova/,
    );
  });
});

describe("two orders of the same product in the week (#49)", () => {
  test("each says its order's end; another row doesn't", () => {
    const twin = (id: string, number: string): Parcel =>
      expectedOn(id, TODAY, {
        merchant: "Amazon",
        order_numbers: [number],
        items: ["Escova de dentes elétrica Exemplo"],
      });
    const card = weekCard([
      twin("a", "171-0000001-0012345"),
      twin("b", "171-0000002-0067890"),
      expectedOn("c", TODAY, { order_numbers: ["4321"] }),
    ]);
    card._narrow = true;
    const snapshot = card._snapshots.snapshot;
    const layout = card._layout();
    assert.ok(snapshot && layout);
    const text = renderText(card._renderStacked(snapshot, layout, "range"));
    assert.equal(text.match(/data-tag>· Order …12345</g)?.length, 1);
    assert.equal(text.match(/data-tag>· Order …67890</g)?.length, 1);
    assert.equal(text.match(/data-tag/g)?.length, 2);
  });
});

describe("after the last review decision hides the review card", () => {
  const CHIP =
    '.chip[data-parcels~="p2"] button.chip-main, .chip[data-riders~="p2"] button.chip-main';
  const HEADING = "h2.title";
  const MERGED: ReviewDone = { parcels: ["p2"], message: "Merged. Nothing else to review." };

  interface Fake {
    readonly name: string;
    focus(): void;
  }

  interface Page {
    readonly card: WeekHost;
    readonly announced: string[];
    focused(): string | null;
  }

  /**
   * A connected week card that shows `elements`. Focusing one makes it the
   * card's focused element, unless the browser refuses (`refuses`).
   */
  function page(elements: readonly string[], refuses = false): Page {
    const card = weekCard([]);
    const root: { activeElement: Fake | null } = { activeElement: null };
    const shown = new Map<string, Fake>();
    for (const name of elements) {
      const element: Fake = {
        name,
        focus: () => {
          if (!refuses) {
            root.activeElement = element;
          }
        },
      };
      shown.set(name, element);
    }
    card.renderRoot = { querySelector: (selector: string) => shown.get(selector) ?? null };
    card.hidden = false;
    Object.defineProperty(card, "shadowRoot", { value: root });
    Object.defineProperty(card, "isConnected", { value: true });
    const announced: string[] = [];
    card.announce = (message) => announced.push(message);
    return { card, announced, focused: () => root.activeElement?.name ?? null };
  }

  function done(detail: ReviewDone): CustomEvent<ReviewDone> {
    return new CustomEvent(REVIEW_DONE_EVENT, { detail, cancelable: true });
  }

  /** Node has no CSS.escape, which chip selectors use. */
  function withCss(body: () => void): void {
    const host = globalThis as { CSS?: unknown };
    host.CSS = { escape: (value: string) => value };
    try {
      body();
    } finally {
      delete host.CSS;
    }
  }

  test("both cards have a status region and a heading that can take focus", () => {
    const week = renderText(weekCard([]).render());
    assert.match(week, /<h2 class="title" tabindex="-1">Parcels<\/h2>/);
    assert.match(week, /<div class="sr-only" role="status"><\/div> <\/ha-card>/);

    const list = new ParcelsListCard() as unknown as WeekHost;
    list._snapshots.snapshot = normalizeSnapshot({ settings: { today: TODAY, time_zone: "Europe/Lisbon" } });
    const html = renderText(list.render());
    assert.match(html, /<h2 class="title" tabindex="-1">No date yet<\/h2>/);
    assert.match(html, /<div class="sr-only" role="status"><\/div> <\/ha-card>/);
  });

  test("focus goes to the decided parcel's chip, and the card says what happened", () => {
    withCss(() => {
      const { card, announced, focused } = page([CHIP, HEADING]);
      const event = done(MERGED);
      card._onReviewDone(event);
      assert.equal(event.defaultPrevented, true);
      assert.equal(focused(), CHIP);
      assert.deepEqual(announced, [MERGED.message]);
    });
  });

  test("a card without the parcel's chip leaves it to another card", () => {
    withCss(() => {
      const { card, announced, focused } = page([HEADING]);
      const event = done(MERGED);
      card._onReviewDone(event);
      assert.equal(event.defaultPrevented, false);
      assert.equal(focused(), null);
      assert.deepEqual(announced, []);
    });
  });

  test("without parcels, focus goes to the card's heading, else to its Add button", () => {
    const { card, announced, focused } = page([HEADING, "[data-focus-fallback]"]);
    const event = done({ parcels: [], message: "Kept apart. Nothing else to review." });
    card._onReviewDone(event);
    assert.equal(event.defaultPrevented, true);
    assert.equal(focused(), HEADING);
    assert.deepEqual(announced, ["Kept apart. Nothing else to review."]);

    const untitled = page(["[data-focus-fallback]"]);
    const quiet = done({ parcels: [], message: "" });
    untitled.card._onReviewDone(quiet);
    assert.equal(quiet.defaultPrevented, true);
    assert.equal(untitled.focused(), "[data-focus-fallback]");
    assert.deepEqual(untitled.announced, []);
  });

  test("isn't taken by a hidden card, a card without parcels yet, or once another took it", () => {
    const hidden = page([HEADING]);
    hidden.card.hidden = true;
    const first = done({ parcels: [], message: "x" });
    hidden.card._onReviewDone(first);
    assert.equal(first.defaultPrevented, false);
    assert.equal(hidden.focused(), null);

    const loading = page([HEADING]);
    loading.card._snapshots.snapshot = null;
    loading.card._onReviewDone(first);
    assert.equal(first.defaultPrevented, false);
    assert.equal(loading.focused(), null);

    const taken = done({ parcels: [], message: "x" });
    taken.preventDefault();
    const late = page([HEADING]);
    late.card._onReviewDone(taken);
    assert.equal(late.focused(), null);
    assert.deepEqual(late.announced, []);
  });

  test("isn't taken when focus didn't move", () => {
    const { card, announced } = page([HEADING], true);
    const event = done({ parcels: [], message: "x" });
    card._onReviewDone(event);
    assert.equal(event.defaultPrevented, false);
    assert.deepEqual(announced, []);
  });
});

describe("dismissing the card's error message", () => {
  /** Dismisses it while focus is lost or elsewhere on the page; where focus is in the card then. */
  async function dismissed(lost: boolean): Promise<{ focused: string | null; html: string }> {
    const card = weekCard([]);
    const root: { activeElement: { name: string } | null } = { activeElement: null };
    const heading = {
      name: "h2.title",
      focus: () => {
        root.activeElement = heading;
      },
    };
    card.renderRoot = { querySelector: (selector: string) => (selector === "h2.title" ? heading : null) };
    Object.defineProperty(card, "shadowRoot", { value: root });
    // Never connected, it never updates: what waits for its next render runs at once instead.
    Object.defineProperty(card, "updateComplete", { value: Promise.resolve(true) });
    card.showActionError("Couldn't add the parcel");
    const dismiss = listener(card.render(), STRINGS.dismissMessage);
    assert.equal(typeof dismiss, "function");

    const host = globalThis as { document?: unknown };
    const body = { name: "body" };
    // Focus went with the message's button, or the user had moved it on.
    host.document = { body, activeElement: lost ? body : { name: "elsewhere" } };
    try {
      (dismiss as () => void).call(card);
      await new Promise((resolve) => setTimeout(resolve, 0));
    } finally {
      delete host.document;
    }
    return { focused: root.activeElement?.name ?? null, html: renderText(card.render()) };
  }

  test("moves focus that went with it to the card's heading", async () => {
    const { focused, html } = await dismissed(true);
    assert.equal(focused, "h2.title");
    assert.doesNotMatch(html, /Couldn't add the parcel/);
  });

  test("leaves focus that moved on where it is", async () => {
    assert.equal((await dismissed(false)).focused, null);
  });
});

describe("Add tracking number on a card", () => {
  const AWAITING = {
    merchant: "Example Shop",
    status: "shipped" as const,
    awaiting_number: true,
    order_link: "https://shop.example/orders/A100/status",
  };

  /** Clicks the chip's Add tracking number; what the card asked the details dialog to open. */
  function added(card: WeekHost): unknown[][] {
    const opened: unknown[][] = [];
    const details = {
      open: async (...args: unknown[]) => {
        opened.push(args);
      },
    };
    card.renderRoot = {
      querySelector: (selector: string) => (selector === "parcels-details-dialog" ? details : null),
    };
    const add = listener(card.render(), "Add a tracking number to Example Shop");
    assert.equal(typeof add, "function");
    (add as (event: unknown) => void)({ currentTarget: { isConnected: true, focus: () => {} } });
    return opened;
  }

  test("opens the package's details on the number form, on the week and on the list", () => {
    const week = weekCard([expectedOn("n1", TODAY, AWAITING)]);
    const list = new ParcelsListCard() as unknown as WeekHost;
    list._snapshots.snapshot = {
      ...normalizeSnapshot({ settings: { today: TODAY, time_zone: "Europe/Lisbon" } }),
      parcels: [makeParcel({ id: "n2", ...AWAITING })],
    };
    for (const [card, id] of [
      [week, "n1"],
      [list, "n2"],
    ] as const) {
      const opened = added(card);
      assert.equal(opened.length, 1);
      assert.equal(opened[0]?.[0], id);
      assert.deepEqual(opened[0]?.[2], { mode: "number" });
    }
  });
});

describe("the week card's calendar link", () => {
  test("opens from the header, and focus comes back to its button", async () => {
    const card = weekCard([]);
    const html = renderText(card.render());
    assert.match(
      html,
      /<button type="button" class="icon-btn" aria-label="Deliveries in your phone's calendar" title="Deliveries in your phone's calendar" aria-haspopup="dialog" data-calendar-feed> <ha-icon icon="mdi:calendar-export" aria-hidden="true"><\/ha-icon> <\/button>/,
    );
    assert.match(html, /<parcels-feed-dialog><\/parcels-feed-dialog>/);
    let returnFocus: (() => void) | null = null;
    card.renderRoot = {
      querySelector: (selector: string) =>
        selector === "parcels-feed-dialog"
          ? {
              open: async (back: () => void) => {
                returnFocus = back;
              },
            }
          : null,
    };
    const open = listener(card.render(), "data-calendar-feed");
    assert.equal(typeof open, "function");
    let focused = 0;
    (open as (event: unknown) => void).call(card, {
      currentTarget: { isConnected: true, focus: () => (focused += 1) },
    });
    assert.ok(returnFocus);
    (returnFocus as () => void)();
    assert.equal(focused, 1);
  });
});
