import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import type { TemplateResult } from "lit";

import { suggestionToForm, type FormProblem, type SuggestionForm } from "../src/forms.ts";
import { normalizeSnapshot } from "../src/normalize.ts";
import { ParcelsReviewCard } from "../src/review-card.ts";
import { REVIEW_DONE_EVENT, SHOW_REVIEW_EVENT, type ReviewDone } from "../src/review-state.ts";
import { STRINGS } from "../src/strings.ts";
import type {
  FilteredItem,
  MergeSuggestion,
  ReviewItem,
  Snapshot,
  Suggestion,
} from "../src/types.ts";
import { listener, renderText } from "./render.ts";

interface EditFormHost {
  _editForm: SuggestionForm;
  _editProblem: FormProblem | null;
  _renderEditForm(item: ReviewItem, busy: boolean): TemplateResult;
}

const SUGGESTION: Suggestion = {
  kind: "shipped",
  merchant: "Example Shop",
  carrier: "dhl",
  tracking_numbers: ["TEST0001", "TEST0002"],
  order_numbers: ["ORDER-1"],
  reference: null,
  eta_start: null,
  eta_end: null,
  window_start: null,
  window_end: null,
  pickup_point: null,
  pickup_code: null,
  items: [],
  amazon_shipment_id: null,
};

const ITEM = {
  id: "review-1",
  created: "2030-03-04T09:00:00+00:00",
  received: null,
  sender: "shop@example.com",
  sender_domain: "example.com",
  sender_org: "example.com",
  subject: "Your order",
  mailbox_owner: null,
  reason: "unknown_sender",
  authenticated: true,
  trusted_sender: false,
  known_sender: false,
  free_mail: false,
  checks: null,
  fill: false,
  errors: [],
  notes: [],
  source: "parser",
  suggestion: SUGGESTION,
} satisfies ReviewItem;

function editForm(problem: FormProblem | null = null): string {
  const card = new ParcelsReviewCard() as unknown as EditFormHost;
  card._editForm = suggestionToForm(SUGGESTION);
  card._editProblem = problem;
  return renderText(card._renderEditForm(ITEM, false));
}

describe("review Edit form", () => {
  // Enter in a single-line input submits the form, which accepted the e-mail.
  for (const [name, hint] of [
    ["tracking_numbers", "edit-hint-tracking"],
    ["order_numbers", "edit-hint-orders"],
  ]) {
    test(`${name} takes one value per line, so Enter adds a line`, () => {
      const html = editForm();
      assert.doesNotMatch(html, new RegExp(`<input[^>]*name="${name}"`));
      assert.match(html, new RegExp(`<textarea[^>]*name="${name}"[^>]*aria-describedby="${hint}"`));
      assert.match(html, new RegExp(`id="${hint}">Separate with commas or new lines.<`));
    });
  }

  test("other fields stay single-line", () => {
    const html = editForm();
    assert.match(html, /<input type="text" name="merchant"/);
    assert.match(html, /<input type="text" name="reference"/);
    assert.match(html, /<textarea[^>]*name="items"/);
  });

  test("a wrong date points to its error", () => {
    const html = editForm({ field: "eta_end", message: "Wrong date" });
    assert.match(html, /<input type="date" name="eta_end"[^>]*aria-invalid="true" aria-describedby="edit-error"/);
    assert.match(html, /<input type="date" name="eta_start"[^>]*aria-invalid="false" \/>/);
    assert.match(html, /id="edit-error" role="alert"> <span class="grow">Wrong date</);
  });
});

describe("the week card's link to Needs review", () => {
  interface ShowReviewHost {
    _tab: string;
    _snapshots: { snapshot: Snapshot | null };
    _onShowReview(event: Event): void;
  }

  function reviewCard(admin: boolean): ShowReviewHost {
    const card = new ParcelsReviewCard() as unknown as ShowReviewHost;
    card._snapshots.snapshot = normalizeSnapshot({ settings: { user_is_admin: admin } });
    card._tab = "filtered";
    return card;
  }

  const request = (): Event => new CustomEvent(SHOW_REVIEW_EVENT, { cancelable: true });

  test("opens Needs review on an administrator's card, which takes the request", () => {
    const card = reviewCard(true);
    const event = request();
    card._onShowReview(event);
    assert.equal(card._tab, "review");
    assert.equal(event.defaultPrevented, true);
  });

  test("is left to another card when this one is hidden or another took it", () => {
    const hidden = reviewCard(false);
    const event = request();
    hidden._onShowReview(event);
    assert.equal(hidden._tab, "filtered");
    assert.equal(event.defaultPrevented, false);

    const first = reviewCard(true);
    const second = reviewCard(true);
    first._onShowReview(event);
    second._onShowReview(event);
    assert.equal(first._tab, "review");
    assert.equal(second._tab, "filtered");
  });
});

describe("the card of a user who isn't an administrator", () => {
  interface CardHost {
    _tab: string;
    _snapshots: { snapshot: Snapshot | null };
    render(): unknown;
    getCardSize(): number;
    showActionError(message: string): void;
    _onShowReview(event: Event): void;
  }

  const SAME_ORDER = {
    id: "m1",
    reason: "same_order",
    merchant: "Example Shop",
    day: null,
    parcel: { id: "p1", merchant: "Example Shop", tracking_number: "TEST0001", status: "out_for_delivery" },
    candidates: [{ id: "p2", merchant: "Example Shop", status: "shipped", private: true }],
  };

  function card(admin: boolean, suggestions: unknown[] = []): CardHost {
    const host = new ParcelsReviewCard() as unknown as CardHost;
    host._snapshots.snapshot = normalizeSnapshot({
      settings: { user_is_admin: admin },
      merge_suggestions: suggestions,
    });
    return host;
  }

  test("shows Needs review alone, with the suggestions theirs to decide", () => {
    const html = renderText(card(false, [SAME_ORDER]).render());
    assert.doesNotMatch(html, /role="tablist"/);
    assert.doesNotMatch(html, /panel-filtered/);
    assert.match(
      html,
      /<div class="panel" role="region" id="panel-review" aria-label="Needs review" tabindex="0">/,
    );
    assert.match(html, /data-item-id="m1"/);
    assert.match(html, /> Merge </);
    assert.match(html, /> Keep apart </);
  });

  test("asks for another order of a box, with Done, once one was merged into it (#45)", () => {
    const more = {
      ...SAME_ORDER,
      id: "m2",
      reason: "box_more",
      candidates: [{ id: "p2", merchant: "Example Shop", status: "shipped" }],
    };
    const html = renderText(card(true, [more]).render());
    assert.match(html, /Merge another order into this box\?/);
    assert.match(html, /Reason: same shop, expected the same day/);
    assert.match(html, /> Merge </);
    assert.match(html, /> Done </);
    assert.doesNotMatch(html, /> Keep apart </);
  });

  test("names a package whose carrier's e-mails name the shop by its carrier and number (#54)", () => {
    const question = {
      id: "m5",
      reason: "same_merchant",
      merchant: "Loja Dupla Exemplo",
      day: null,
      parcel: {
        id: "p1",
        merchant: "Loja Dupla Exemplo",
        carrier: "ctt",
        carrier_name: "CTT",
        tracking_number: "RR000000727PT",
        status: "in_transit",
      },
      candidates: [{ id: "p2", merchant: "Loja Dupla Exemplo", status: "shipped", order_numbers: ["#7504"] }],
    };
    const html = renderText(card(true, [question]).render());
    assert.match(html, /Same parcel as CTT …727PT\?/);
    assert.match(html, /aria-label="Merge Order #7504 into CTT …727PT"/);
    assert.match(html, /aria-label="Keep apart: CTT …727PT and these parcels"/);
  });

  test("lists the latest day first, a package's own for a question without a box's day (#54)", () => {
    const question = (id: string, reason: string, day: string | null, parcel: object) => ({
      ...SAME_ORDER,
      id,
      reason,
      day,
      parcel: { ...SAME_ORDER.parcel, ...parcel },
    });
    const html = renderText(
      card(true, [
        question("m1", "same_merchant", null, { status: "in_transit" }),
        question("m2", "same_merchant_day", "2030-03-06", {}),
        question("m3", "same_merchant", null, {
          status: "in_transit",
          eta_start: "2030-03-05",
          eta_end: "2030-03-07",
        }),
        question("m4", "same_merchant", null, {
          status: "delivered",
          delivered_at: "2030-03-04T10:00:00+00:00",
        }),
      ]).render(),
    );
    const shown = [...html.matchAll(/data-item-id="(m\d)"/g)].map((match) => match[1]);
    assert.deepEqual(shown, ["m2", "m3", "m4", "m1"]);
  });

  test("keeps a box's \"+1\" when its orders' names are cut (#51)", () => {
    const box = {
      ...SAME_ORDER,
      id: "m4",
      reason: "box_more",
      parcel: {
        ...SAME_ORDER.parcel,
        name: "3 orders: Escova de dentes elétrica Exemplo; Capa para telemóvel Exemplo, azul; +1",
        carried_orders: 3,
      },
    };
    const html = renderText(card(true, [box]).render());
    assert.match(
      html,
      /<span class="meta block items-line orders"><span class="items-name">[^<]*;<\/span><span class="items-more">\+1<\/span><\/span>/,
    );
  });

  test("tells how to settle a shop's news that its order came (#39)", () => {
    const host = card(true);
    host._snapshots.snapshot = normalizeSnapshot({
      settings: { user_is_admin: true },
      review: [
        {
          id: "r1",
          message: "m1",
          reason: "order_news",
          source: "parser",
          sender: "orders@exemplo-print.example",
          sender_domain: "exemplo-print.example",
          subject: "Your order EX1001 has been delivered",
          authenticated: true,
          suggestion: { kind: "delivered", order_numbers: ["EX1001"] },
        },
      ],
    });
    const html = renderText(host.render());
    assert.match(html, /data-order-news>Select Edit and add the tracking number of the package that came\./);
  });

  test("keeps a box's question on Merge until its next question takes its place (#45)", () => {
    interface BoxHost extends CardHost {
      _hass: unknown;
      _hidden: ReadonlyMap<string, unknown>;
      _boxFollowUp: { boxId: string; suggestionId: string } | null;
      _renderMergeSuggestion(suggestion: MergeSuggestion, index: number): unknown;
    }
    function merge(candidates: unknown[]): BoxHost {
      const box = { ...SAME_ORDER, id: "m3", reason: "same_merchant_day", candidates };
      const host = card(true, [box]) as unknown as BoxHost;
      host._hass = { callWS: () => new Promise(() => {}) };
      const suggestion = host._snapshots.snapshot?.merge_suggestions[0];
      assert.ok(suggestion);
      (listener(host._renderMergeSuggestion(suggestion, 0), "Merge Example Shop") as () => void)();
      return host;
    }
    const order = (id: string) => ({ id, merchant: "Example Shop", status: "shipped" });

    const asksAgain = merge([order("p2"), order("p3")]);
    assert.equal(asksAgain._hidden.has("m3"), false);
    assert.deepEqual(asksAgain._boxFollowUp, { boxId: "p1", suggestionId: "m3" });

    const last = merge([order("p2")]);
    assert.equal(last._hidden.has("m3"), true);
    assert.equal(last._boxFollowUp, null);
  });

  test("keeps focus on an item whose Accept was refused, on its Edit (#39 round 2)", async () => {
    interface RefusedHost extends CardHost {
      _hass: unknown;
      _itemErrors: ReadonlyMap<string, string>;
      _focusInItem(itemId: string, selector: string): void;
      _command(itemId: string, command: string, data: Record<string, unknown>): Promise<void>;
    }
    const news = (id: string) => ({
      id,
      message: `m-${id}`,
      reason: "order_news",
      source: "parser",
      sender: "orders@exemplo-print.example",
      sender_domain: "exemplo-print.example",
      subject: "Your order EX1001 has been delivered",
      authenticated: true,
      suggestion: { kind: "delivered", order_numbers: ["EX1001"] },
    });
    const host = card(true) as unknown as RefusedHost;
    host._snapshots.snapshot = normalizeSnapshot({
      settings: { user_is_admin: true },
      review: [news("r1"), news("r2")],
    });
    const refusal =
      "2 packages of this order are on their way. Select Edit and add the tracking number of the one that came";
    host._hass = {
      callWS: async () => {
        throw { code: "service_validation_error", message: refusal };
      },
    };
    const element = (itemId: string, item: boolean) => ({
      closest: () => ({ dataset: { itemId } }),
      matches: (selector: string) => item && selector === "[data-item-id]",
    });
    const root = { activeElement: element("r1", false) };
    Object.defineProperty(host, "shadowRoot", { value: root });
    const focused: Array<[string, string]> = [];
    host._focusInItem = (itemId, selector) => {
      focused.push([itemId, selector]);
    };

    const refused = host._command("r1", "review/accept", { review_id: "r1" });
    // The item hides at once, and focus goes to the one now in its place.
    root.activeElement = element("r2", true);
    await refused;

    assert.equal(host._itemErrors.get("r1"), `That didn't work: ${refusal}.`);
    assert.deepEqual(focused, [["r1", "[data-edit]"]]);
  });

  test("says that merging a private parcel makes the other private (#38)", () => {
    const html = renderText(card(false, [SAME_ORDER]).render());
    assert.match(html, /data-makes-private>Merging makes it private: only its owners will see it\./);
  });

  test("is hidden while none is theirs to decide", () => {
    const host = card(false);
    assert.equal(renderText(host.render()), "");
    assert.equal(host.getCardSize(), 0);
  });

  test("stays while it says why their decision failed", () => {
    const host = card(false);
    host.showActionError("Couldn't merge");
    assert.match(renderText(host.render()), /Couldn't merge/);
    assert.ok(host.getCardSize() > 0);
  });

  test("takes the week card's request when it has their suggestions", () => {
    const event = new CustomEvent(SHOW_REVIEW_EVENT, { cancelable: true });
    card(false)._onShowReview(event);
    assert.equal(event.defaultPrevented, false);
    card(false, [SAME_ORDER])._onShowReview(event);
    assert.equal(event.defaultPrevented, true);
  });

  test("an administrator's card keeps both lists", () => {
    const html = renderText(card(true, [SAME_ORDER]).render());
    assert.match(html, /role="tablist"/);
    assert.match(html, /role="tabpanel" id="panel-review" aria-labelledby="tab-review"/);
    assert.match(html, /role="tabpanel" id="panel-filtered"/);
  });

  describe("after their last decision", () => {
    interface HandOffHost extends CardHost {
      _hass: unknown;
      _status: { icon: string; text: string; tab: string } | null;
      _handingOff: boolean;
      _staying: boolean;
      _decision: { suggestionId: string; done: Promise<ReviewDone | null> } | null;
      hidden: boolean;
      renderRoot: unknown;
      willUpdate(changed: Map<string, unknown>): void;
      _renderMergeSuggestion(suggestion: MergeSuggestion, index: number): unknown;
      _settleDecision(): void;
      _startsHandOff(): boolean;
      _handOff(): Promise<void>;
    }

    const MERGED: ReviewDone = { parcels: ["p2"], message: STRINGS.reviewDoneMerged };
    const KEPT: ReviewDone = { parcels: ["p1"], message: STRINGS.reviewDoneKeptApart };

    function decided(done: ReviewDone | null): HandOffHost["_decision"] {
      return { suggestionId: "m1", done: Promise.resolve(done) };
    }

    /** A connected card; focus is in it unless `focused` is false. */
    function connected(suggestions: unknown[] = [], focused = true, admin = false): HandOffHost {
      const host = card(admin, suggestions) as unknown as HandOffHost;
      Object.defineProperty(host, "isConnected", { value: true });
      Object.defineProperty(host, "shadowRoot", {
        value: { activeElement: focused ? { name: "panel-review" } : null },
      });
      return host;
    }

    /** Runs `body` on a page whose other cards take focus when `take` says so; what they were asked. */
    async function onPage(
      take: (done: ReviewDone) => boolean,
      body: () => Promise<void>,
    ): Promise<ReviewDone[]> {
      const host = globalThis as { window?: unknown };
      const saved = host.window;
      const page = new EventTarget();
      const asked: ReviewDone[] = [];
      page.addEventListener(REVIEW_DONE_EVENT, (event) => {
        const done = (event as CustomEvent<ReviewDone>).detail;
        asked.push(done);
        if (take(done)) {
          event.preventDefault();
        }
      });
      host.window = page;
      try {
        await body();
      } finally {
        host.window = saved;
      }
      return asked;
    }

    /** Runs `body` with focus lost (on the page's body), or on an element outside the card. */
    async function withDocument<T>(lost: boolean, body: () => T | Promise<T>): Promise<T> {
      const host = globalThis as { document?: unknown };
      const pageBody = { name: "body" };
      host.document = { body: pageBody, activeElement: lost ? pageBody : { name: "elsewhere" } };
      try {
        return await body();
      } finally {
        delete host.document;
      }
    }

    /** Lets what was queued so far run, e.g. what waits for the next render. */
    function settled(): Promise<void> {
      return new Promise((resolve) => setTimeout(resolve, 0));
    }

    interface Rendered {
      readonly host: HandOffHost;
      readonly root: { activeElement: { name: string } | null };
      focused(): string | null;
    }

    /** A connected card, rendered at once, whose panel can take focus; nothing in it has focus. */
    function rendered(): Rendered {
      const host = card(false) as unknown as HandOffHost;
      const root: Rendered["root"] = { activeElement: null };
      const panel = {
        name: "panel-review",
        focus: () => {
          root.activeElement = panel;
        },
      };
      host.renderRoot = {
        querySelector: (selector: string) => (selector === "#panel-review" ? panel : null),
      };
      Object.defineProperty(host, "isConnected", { value: true });
      Object.defineProperty(host, "shadowRoot", { value: root });
      // Not really connected, it never updates: what waits for its next render runs at once instead.
      Object.defineProperty(host, "updateComplete", { value: Promise.resolve(true) });
      return { host, root, focused: () => root.activeElement?.name ?? null };
    }

    test("stays while it says what their decision did, and while it hands focus on", () => {
      const said = card(false) as unknown as HandOffHost;
      said._status = { icon: "mdi:check", text: STRINGS.reviewDoneMerged, tab: "review" };
      assert.match(renderText(said.render()), /Merged\. Nothing else to review\./);
      assert.ok(said.getCardSize() > 0);

      const handing = card(false) as unknown as HandOffHost;
      handing._handingOff = true;
      assert.notEqual(renderText(handing.render()), "");
      assert.ok(handing.getCardSize() > 0);
    });

    test("Merge and Keep apart record where focus goes and what to say", async () => {
      async function decide(
        reply: () => Promise<unknown>,
        marker: string,
      ): Promise<ReviewDone | null | undefined> {
        const host = card(false, [SAME_ORDER]) as unknown as HandOffHost;
        host._hass = { callWS: reply };
        const suggestion = host._snapshots.snapshot?.merge_suggestions[0];
        assert.ok(suggestion);
        const click = listener(host._renderMergeSuggestion(suggestion, 0), marker);
        assert.equal(typeof click, "function");
        (click as () => void)();
        assert.equal(host._decision?.suggestionId, "m1");
        return host._decision?.done;
      }

      // The merged parcel is the one the reply names; without it, either one.
      assert.deepEqual(await decide(async () => ({ parcel_id: "p2" }), "Merge Example Shop"), MERGED);
      assert.deepEqual(await decide(async () => ({}), "Merge Example Shop"), {
        parcels: ["p2", "p1"],
        message: STRINGS.reviewDoneMerged,
      });
      assert.deepEqual(await decide(async () => null, "and these parcels"), KEPT);
      const failed = await decide(async () => {
        throw new Error("Offline");
      }, "Merge Example Shop");
      assert.equal(failed, null);
    });

    test("a new decision clears what the last one said, so the card can hide after it", () => {
      const host = card(false, [SAME_ORDER]) as unknown as HandOffHost;
      host._hass = { callWS: async () => ({ parcel_id: "p2" }) };
      host._status = { icon: "mdi:check", text: STRINGS.reviewDoneKeptApart, tab: "review" };
      const suggestion = host._snapshots.snapshot?.merge_suggestions[0];
      assert.ok(suggestion);
      (listener(host._renderMergeSuggestion(suggestion, 0), "Merge Example Shop") as () => void)();
      assert.equal(host._status, null);
    });

    test("forgets a decision once its suggestion is gone while others are left", () => {
      const others = card(false, [{ ...SAME_ORDER, id: "m2" }]) as unknown as HandOffHost;
      others._decision = decided(MERGED);
      others._settleDecision();
      assert.equal(others._decision, null);

      const last = card(false) as unknown as HandOffHost;
      last._decision = decided(MERGED);
      last._settleDecision();
      assert.notEqual(last._decision, null);

      const listed = card(false, [SAME_ORDER]) as unknown as HandOffHost;
      listed._decision = decided(MERGED);
      listed._settleDecision();
      assert.notEqual(listed._decision, null);
    });

    test("starts handing focus on when its last suggestion goes while it has focus", () => {
      assert.equal(connected()._startsHandOff(), true);
      assert.equal(connected([SAME_ORDER])._startsHandOff(), false);
      assert.equal(connected([], true, true)._startsHandOff(), false);
      const hidden = connected();
      hidden.hidden = true;
      assert.equal(hidden._startsHandOff(), false);
      const handing = connected();
      handing._handingOff = true;
      assert.equal(handing._startsHandOff(), false);
      const staying = connected();
      staying._staying = true;
      assert.equal(staying._startsHandOff(), false);
      const failed = connected();
      failed.showActionError("Couldn't merge");
      assert.equal(failed._startsHandOff(), false);
      // Focus elsewhere, and no decision here.
      assert.equal(connected([], false)._startsHandOff(), false);
    });

    test("also after a decision that lost focus, not one that left it elsewhere", async () => {
      const lost = connected([], false);
      lost._decision = decided(MERGED);
      assert.equal(await withDocument(true, () => lost._startsHandOff()), true);
      const elsewhere = connected([], false);
      elsewhere._decision = decided(MERGED);
      assert.equal(await withDocument(false, () => elsewhere._startsHandOff()), false);
    });

    test("focus goes to the card that shows the decided parcel, and the card hides", async () => {
      const host = connected();
      host._handingOff = true;
      host._decision = decided(MERGED);
      const asked = await onPage(() => true, () => host._handOff());
      assert.deepEqual(asked, [MERGED]);
      assert.equal(host._handingOff, false);
      assert.equal(host._decision, null);
      assert.equal(host._status, null);
      assert.equal(host._staying, false);
      assert.equal(renderText(host.render()), "");
    });

    test("when no card takes focus, it stays and says what happened", async () => {
      const host = connected();
      host._handingOff = true;
      host._decision = decided(KEPT);
      const asked = await onPage(() => false, () => host._handOff());
      assert.deepEqual(asked, [KEPT, { parcels: [], message: STRINGS.reviewDoneKeptApart }]);
      assert.equal(host._handingOff, false);
      assert.deepEqual(host._status, {
        icon: "mdi:check",
        text: STRINGS.reviewDoneKeptApart,
        tab: "review",
      });
      assert.match(renderText(host.render()), /Kept apart\. Nothing else to review\./);
    });

    test("without a decision here, another card says only that nothing is left, or it stays", async () => {
      const host = connected();
      host._handingOff = true;
      const asked = await onPage(() => true, () => host._handOff());
      assert.deepEqual(asked, [{ parcels: [], message: STRINGS.reviewDoneNothing }]);
      assert.equal(host._handingOff, false);
      assert.equal(host._staying, false);

      const alone = connected();
      alone._handingOff = true;
      await onPage(() => false, () => alone._handOff());
      assert.equal(alone._handingOff, false);
      assert.equal(alone._staying, true);
      assert.equal(alone._status, null);
      assert.match(renderText(alone.render()), /<p class="empty">Nothing to review\.<\/p>/);
    });

    test("when no card takes focus, it keeps focus and stays, also once its message is dismissed", async () => {
      // The decided suggestion's buttons are gone, and focus with them.
      const { host, root, focused } = rendered();
      host._handingOff = true;
      host._decision = decided(MERGED);
      await withDocument(true, async () => {
        await onPage(() => false, () => host._handOff());
        await settled();
        assert.equal(focused(), "panel-review");
        assert.equal(host._staying, true);

        const dismiss = listener(host.render(), STRINGS.dismissMessage);
        assert.equal(typeof dismiss, "function");
        root.activeElement = { name: "dismiss" };
        (dismiss as () => void).call(host);
        // Rendered without the message, its button is gone.
        root.activeElement = null;
        await settled();
      });
      assert.equal(host._status, null);
      assert.equal(focused(), "panel-review");
      assert.equal(host._startsHandOff(), false);
      assert.match(renderText(host.render()), /<p class="empty">Nothing to review\.<\/p>/);
      assert.ok(host.getCardSize() > 0);
    });

    test("stays until there's something to decide again", () => {
      // Node has no HTMLElement, which willUpdate checks the focused element with.
      const host = globalThis as { HTMLElement?: unknown };
      host.HTMLElement = class {};
      try {
        const still = connected();
        still._staying = true;
        still.willUpdate(new Map());
        assert.equal(still._staying, true);

        const again = connected([SAME_ORDER]);
        again._staying = true;
        again.willUpdate(new Map());
        assert.equal(again._staying, false);
      } finally {
        delete host.HTMLElement;
      }
    });

    test("keeps focus when there's something to decide again, and leaves focus that moved on", async () => {
      const back = connected([SAME_ORDER]);
      back._handingOff = true;
      back._decision = decided(MERGED);
      assert.deepEqual(await onPage(() => true, () => back._handOff()), []);
      assert.equal(back._handingOff, false);
      assert.equal(back._status, null);

      const moved = connected([], false);
      moved._handingOff = true;
      moved._decision = decided(MERGED);
      const asked = await withDocument(false, () => onPage(() => true, () => moved._handOff()));
      assert.deepEqual(asked, []);
      assert.equal(moved._handingOff, false);
      assert.equal(moved._status, null);

      const removed = card(false) as unknown as HandOffHost;
      removed._handingOff = true;
      assert.deepEqual(await onPage(() => true, () => removed._handOff()), []);
      assert.equal(removed._handingOff, false);
    });
  });
});

describe("review actions", () => {
  interface ActionsHost {
    _confirmIgnore: string | null;
    _snapshots: { snapshot: Snapshot | null };
    _renderReviewActions(item: ReviewItem, busy: boolean): TemplateResult;
    _renderFilteredList(items: readonly FilteredItem[]): TemplateResult;
  }

  function actions(item: ReviewItem, confirmIgnore: string | null = null): string {
    const card = new ParcelsReviewCard() as unknown as ActionsHost;
    card._confirmIgnore = confirmIgnore;
    return renderText(card._renderReviewActions(item, false));
  }

  const MAILING: ReviewItem = {
    ...ITEM,
    sender: "news@mailing.example.com",
    sender_domain: "mailing.example.com",
    sender_org: "example.com",
  };

  test("a sender Parcels already reads can only lose this e-mail", () => {
    const html = actions({ ...MAILING, known_sender: true });
    assert.doesNotMatch(html, /Trust this sender|Ignore this sender|data-ignore/);
    // Shown as text, for phones and keyboards, and read with the button.
    assert.match(html, /aria-describedby="dismiss-hint-review-1"[^>]*> Dismiss </);
    assert.match(
      html,
      /<p class="hint" id="dismiss-hint-review-1">Remove only this e-mail. Parcels keeps reading the other e-mails from example.com.<\/p>/,
    );
    assert.doesNotMatch(html, /title="Remove only/);
  });

  test("a free mail sender is neither trusted nor ignored", () => {
    const html = actions({
      ...ITEM,
      sender: "someone@gmail.com",
      sender_domain: "gmail.com",
      sender_org: "gmail.com",
      free_mail: true,
    });
    assert.doesNotMatch(html, /Trust this sender|Ignore this sender|data-ignore|data-trust/);
    assert.match(html, /aria-describedby="dismiss-hint-review-1"[^>]*> Dismiss </);
    assert.match(
      html,
      /id="dismiss-hint-review-1">Remove only this e-mail. Anyone can send e-mail from gmail.com, so Parcels can't trust or ignore it.<\/p>/,
    );
  });

  test("another sender's Dismiss has no hint", () => {
    const html = actions(MAILING);
    assert.doesNotMatch(html, /dismiss-hint|aria-describedby/);
    assert.match(html, /data-trust/);
  });

  test("ignoring another sender asks first and says what it stops", () => {
    const asked = actions(MAILING);
    assert.match(asked, /data-ignore title="Skip e-mails from example.com from now on" aria-disabled="false" aria-expanded="false"/);
    assert.doesNotMatch(asked, /Ignore every e-mail/);

    const html = actions(MAILING, MAILING.id);
    assert.match(html, /data-ignore [^>]*aria-expanded="true"/);
    assert.match(html, /Ignore every e-mail from example.com\? Parcels stops reading its e-mails, including news/);
    assert.match(html, /class="btn danger primary" aria-disabled="false"> Ignore example.com </);
    assert.match(html, /data-ignore-cancel> Cancel </);
  });

  test("a suggestion without a number offers Edit first, not Accept", () => {
    assert.match(actions(ITEM), /class="btn primary" aria-disabled="false"> Accept </);
    assert.match(actions(ITEM), /class="btn" data-edit/);

    for (const suggestion of [
      { ...SUGGESTION, tracking_numbers: [], order_numbers: [] },
      { ...SUGGESTION, carrier: "not-a-carrier" },
    ]) {
      const html = actions({ ...ITEM, suggestion });
      assert.doesNotMatch(html, /> Accept </);
      assert.match(html, /class="btn primary" data-edit/);
    }
    const amazon = { ...SUGGESTION, tracking_numbers: [], order_numbers: [], amazon_shipment_id: "TESTSHIPMENT1" };
    assert.match(actions({ ...ITEM, suggestion: amazon }), /> Accept </);
  });

  test("a payment request the carrier never sends online warns of a scam, with Dismiss first", () => {
    const gls: ReviewItem = {
      ...ITEM,
      sender: "noreply@gls-portugal.pt",
      sender_domain: "gls-portugal.pt",
      sender_org: "gls-portugal.pt",
      reason: "payment_request",
      known_sender: true,
      suggestion: {
        ...SUGGESTION,
        kind: "unknown",
        merchant: null,
        carrier: "gls",
        tracking_numbers: ["620853017469"],
        order_numbers: [],
      },
    };
    const card = new ParcelsReviewCard() as unknown as {
      _renderReviewItem(item: ReviewItem, index: number): TemplateResult;
    };
    const html = renderText(card._renderReviewItem(gls, 0));
    assert.match(html, /Reason: A payment request from a carrier that never asks for payment online/);
    assert.match(
      html,
      /data-payment-request>.*<strong class="block">This may be a scam<\/strong> GLS says it never asks for payment online\. Don't pay through this e-mail: check with GLS on its own site or app\./,
    );
    assert.doesNotMatch(html, /Held at customs/);
    const buttons = actions(gls);
    assert.match(buttons, /class="btn" aria-disabled="false"> Accept </);
    assert.match(buttons, /class="btn primary" aria-describedby="dismiss-hint-review-1"[^>]*> Dismiss </);
    assert.doesNotMatch(renderText(card._renderReviewItem(ITEM, 0)), /data-payment-request/);
  });

  test("an administrator can test an e-mail under review, a filtered one or an .eml file", () => {
    const card = new ParcelsReviewCard() as unknown as ActionsHost & {
      _renderFilteredItem(item: FilteredItem, index: number): TemplateResult;
      render(): TemplateResult;
    };
    const filtered: FilteredItem = {
      id: "filtered-1",
      created: "2030-03-04T09:00:00+00:00",
      received: null,
      sender: "news@example.com",
      sender_domain: "example.com",
      subject: "Our news",
      removed: false,
    };
    const tools = (): string =>
      renderText([card._renderReviewActions(ITEM, false), card._renderFilteredItem(filtered, 0)]);
    assert.doesNotMatch(tools(), /data-test-email/);

    card._snapshots.snapshot = normalizeSnapshot({ settings: { user_is_admin: true } });
    assert.equal(tools().match(/data-test-email aria-haspopup="dialog"> Test this e-mail </g)?.length, 2);
    const html = renderText(card.render());
    assert.match(html, /data-test-file aria-describedby="test-file-hint" aria-haspopup="dialog">/);
    assert.match(html, /<input type="file" accept="\.eml,message\/rfc822" hidden data-eml-file \/>/);
    assert.match(html, /<parcels-test-email-dialog><\/parcels-test-email-dialog>/);
  });

  test("ignored senders can be read again from Filtered", () => {
    const card = new ParcelsReviewCard() as unknown as ActionsHost;
    card._snapshots.snapshot = normalizeSnapshot({
      settings: { user_is_admin: true },
      ignored_senders: [{ domain: "example.net", updated: "2030-03-04T09:00:00+00:00" }],
    });
    const html = renderText(card._renderFilteredList([]));
    assert.match(html, /No filtered e-mails\./);
    assert.match(html, /<h3 class="section-label" id="ignored-senders-title">Ignored senders<\/h3>/);
    assert.match(html, /data-item-id="ignored-sender:example.net"/);
    assert.match(html, /aria-label="Stop ignoring example.net" aria-disabled="false"> Stop ignoring </);

    card._snapshots.snapshot = normalizeSnapshot({ settings: { user_is_admin: true } });
    assert.doesNotMatch(renderText(card._renderFilteredList([])), /Ignored senders/);
  });
});
