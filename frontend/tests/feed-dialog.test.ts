import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import { ParcelsFeedDialog, feedAddress, normalizeFeed } from "../src/feed-dialog.ts";
import { STRINGS } from "../src/strings.ts";
import { flush } from "./helpers.ts";
import { listener, renderText } from "./render.ts";

const PATH = "/api/parcels/calendar/abc123";
const FEED = {
  path: PATH,
  url: `https://home.example.com${PATH}`,
  created: "2030-03-06T10:00:00+00:00",
  item_names: false,
};
const NONE = { path: null, url: null, created: null, item_names: false };

interface FeedHost {
  hass: unknown;
  renderRoot: unknown;
  _open: boolean;
  _onKeyDown(event: unknown): void;
  _busy: boolean;
  _error: string | null;
  _asking: string | null;
  _status: string;
  open(returnFocus: null): Promise<void>;
  renderContent(): unknown;
}

interface Opened {
  host: FeedHost;
  /** The commands sent to Home Assistant. */
  sent: string[];
  /** Where focus went, by selector. */
  focused: string[];
}

/** The dialog as the week card opens it, Home Assistant answering with `answers` in turn. */
async function opened(...answers: unknown[]): Promise<Opened> {
  const host = new ParcelsFeedDialog() as unknown as FeedHost;
  const sent: string[] = [];
  const focused: string[] = [];
  host.hass = {
    callWS: async (message: { type: string }) => {
      sent.push(message.type);
      const answer = answers.shift();
      if (answer instanceof Error) {
        throw answer;
      }
      return answer;
    },
  };
  const element = { open: false, showModal: () => (element.open = true) };
  host.renderRoot = {
    querySelector: (selector: string) =>
      selector === "dialog" ? element : { focus: () => focused.push(selector) },
  };
  Object.defineProperty(host, "isConnected", { value: true });
  // Never really connected, it never updates: what waits for its next render runs at once instead.
  Object.defineProperty(host, "updateComplete", { value: Promise.resolve(true) });
  await host.open(null);
  await flush();
  return { host, sent, focused };
}

/** The value bound to `.${name}=` on the element whose opening tag has `marker`. */
function bound(value: unknown, marker: string, name: string): unknown {
  if (Array.isArray(value)) {
    for (const part of value) {
      const found = bound(part, marker, name);
      if (found !== undefined) {
        return found;
      }
    }
    return undefined;
  }
  if (typeof value !== "object" || value === null || !("strings" in value)) {
    return undefined;
  }
  const { strings, values } = value as { strings: readonly string[]; values: readonly unknown[] };
  let out = "";
  for (const [index, part] of values.entries()) {
    out += strings[index] ?? "";
    const tag = out.slice(out.lastIndexOf("<"));
    if (tag.includes(marker) && tag.endsWith(`.${name}=`)) {
      return part;
    }
    if (typeof part === "string" || typeof part === "number") {
      out += String(part);
    }
    const found = bound(part, marker, name);
    if (found !== undefined) {
      return found;
    }
  }
  return undefined;
}

/** The link the dialog shows. */
function shown(host: FeedHost): unknown {
  return bound(host.renderContent(), 'id="feed-link"', "value");
}

function click(host: FeedHost, marker: string): void {
  const handler = listener(host.renderContent(), marker);
  assert.equal(typeof handler, "function", marker);
  (handler as () => void).call(host);
}

describe("the calendar link", () => {
  test("reads Home Assistant's answer, anything unexpected as no link", () => {
    assert.deepEqual(normalizeFeed(FEED), FEED);
    for (const value of [null, "x", {}, { path: "" }, { url: FEED.url }]) {
      assert.deepEqual(normalizeFeed(value), NONE);
    }
    assert.deepEqual(normalizeFeed({ path: PATH, url: 3 }), {
      path: PATH,
      url: null,
      created: null,
      item_names: false,
    });
    // Whether item names are included is told with a link or without.
    assert.equal(normalizeFeed({ ...FEED, item_names: true }).item_names, true);
    assert.deepEqual(normalizeFeed({ ...NONE, item_names: true }), { ...NONE, item_names: true });
    assert.equal(normalizeFeed({ ...FEED, item_names: "yes" }).item_names, false);
  });

  test("is Home Assistant's own address, else the one this browser uses", () => {
    assert.equal(feedAddress(FEED, "http://192.168.1.2:8123"), FEED.url);
    assert.equal(
      feedAddress({ ...FEED, url: null }, "http://192.168.1.2:8123/"),
      `http://192.168.1.2:8123${PATH}`,
    );
    assert.equal(feedAddress(NONE, "http://192.168.1.2:8123"), null);
  });
});

describe("parcels-feed-dialog", () => {
  test("opens on the user's link, to copy, with how to add it to a calendar", async () => {
    const { host, sent, focused } = await opened(FEED);
    assert.deepEqual(sent, ["parcels/calendar_feed"]);
    assert.deepEqual(focused.slice(-1), ["dialog [data-autofocus]"]);
    const html = renderText(host.renderContent());
    assert.match(
      html,
      /<h2 id="dialog-title" class="dialog-title">Deliveries in your calendar<\/h2>/,
    );
    assert.equal(shown(host), FEED.url);
    assert.match(
      html,
      /<button type="button" class="btn primary" data-copy data-autofocus>.*Copy link <\/button>/,
    );
    assert.match(
      html,
      /<li>iPhone and iPad: in Settings, Apps › Calendar › Calendar Accounts › Add Account/,
    );
    assert.match(html, /<li>Google Calendar: on a computer/);
    assert.match(html, /<li>Outlook: Add calendar › Subscribe from web/);
    assert.doesNotMatch(html, /<a\b/);
    assert.match(html, /Anyone with the link can see these deliveries without signing in/);
    assert.doesNotMatch(html, /Home Assistant doesn't know its own address/);
    assert.match(html, /data-ask="delete".*Stop sharing.*data-ask="reset".*New link/);
  });

  test("offers to make a link when there's none", async () => {
    const { host, sent, focused } = await opened(NONE, FEED);
    const before = renderText(host.renderContent());
    assert.doesNotMatch(before, /data-copy|Stop sharing/);
    assert.match(
      before,
      /data-create data-autofocus aria-disabled="false"> Make a link <\/button>/,
    );
    click(host, "data-create");
    await flush();
    assert.deepEqual(sent, ["parcels/calendar_feed", "parcels/calendar_feed/create"]);
    assert.deepEqual(focused.slice(-1), ["dialog [data-copy]"]);
    assert.equal(shown(host), FEED.url);
  });

  test("asks before a new link, and Cancel goes back to its button", async () => {
    const renewed = {
      path: "/api/parcels/calendar/new",
      url: "https://home.example.com/api/parcels/calendar/new",
      created: "2030-03-07T10:00:00+00:00",
    };
    const { host, sent, focused } = await opened(FEED, renewed);
    click(host, 'data-ask="reset"');
    await flush();
    assert.equal(host._asking, "reset");
    assert.deepEqual(focused.slice(-1), ["dialog [data-ask-cancel]"]);
    assert.match(
      renderText(host.renderContent()),
      new RegExp(STRINGS.feedResetAsk.slice(0, 40).replace("?", "\\?")),
    );
    click(host, "data-ask-cancel");
    await flush();
    assert.equal(host._asking, null);
    assert.deepEqual(focused.slice(-1), ['dialog [data-ask="reset"]']);
    assert.deepEqual(sent, ["parcels/calendar_feed"]);

    click(host, 'data-ask="reset"');
    click(host, "data-ask-confirm");
    await flush();
    assert.deepEqual(sent, ["parcels/calendar_feed", "parcels/calendar_feed/reset"]);
    assert.equal(host._asking, null);
    assert.equal(host._status, STRINGS.feedResetDone);
    assert.equal(shown(host), "https://home.example.com/api/parcels/calendar/new");
  });

  test("Escape cancels only the question, back on its button", async () => {
    const { host, sent, focused } = await opened(FEED);
    let prevented = 0;
    const escape = {
      key: "Escape",
      preventDefault: () => (prevented += 1),
      stopPropagation: () => {},
      currentTarget: null,
    };
    click(host, 'data-ask="delete"');
    await flush();
    host._onKeyDown(escape);
    await flush();
    assert.equal(prevented, 1);
    assert.equal(host._asking, null);
    assert.equal(host._open, true);
    assert.deepEqual(focused.slice(-1), ['dialog [data-ask="delete"]']);
    // Without a question, Escape is the dialog's own, which closes it.
    host._onKeyDown(escape);
    assert.equal(prevented, 1);
    assert.deepEqual(sent, ["parcels/calendar_feed"]);
  });

  test("stops sharing once confirmed, then offers a new link", async () => {
    const { host, sent, focused } = await opened(FEED, NONE);
    click(host, 'data-ask="delete"');
    const asking = renderText(host.renderContent());
    assert.match(
      asking,
      /role="group" aria-labelledby="feed-ask"> <span class="grow" id="feed-ask">Stop sharing\?/,
    );
    assert.match(asking, /class="btn danger primary" data-ask-confirm/);
    click(host, "data-ask-confirm");
    await flush();
    assert.deepEqual(sent, ["parcels/calendar_feed", "parcels/calendar_feed/delete"]);
    assert.deepEqual(focused.slice(-1), ["dialog [data-create]"]);
    const html = renderText(host.renderContent());
    assert.match(html, /role="status">Sharing stopped\. The link no longer works\.<\/p>/);
    assert.match(html, /Make a link/);
  });

  test("without Home Assistant's own address, shows this browser's and says so", async () => {
    const { host } = await opened({ ...FEED, url: null });
    // No browser here: the path alone.
    assert.equal(shown(host), PATH);
    assert.match(
      renderText(host.renderContent()),
      /<div class="alert warning">.*Home Assistant doesn't know its own address, so this is the one this browser uses\./,
    );
  });

  test("says whether item names are included before a link is made, and with one", async () => {
    const without = await opened(NONE);
    const off = renderText(without.host.renderContent());
    assert.match(off, /<p class="hint" data-item-names>Item names aren't included\.<\/p>/);
    assert.ok(off.indexOf("data-item-names") < off.indexOf("Make a link"));

    for (const answer of [
      { ...NONE, item_names: true },
      { ...FEED, item_names: true },
    ]) {
      const { host } = await opened(answer);
      assert.match(
        renderText(host.renderContent()),
        /<div class="alert" data-item-names>.*Item names are included, as "Show item names on the lock screen and in calendars" is on in the Parcels options\./,
      );
    }
  });

  test("shows why it couldn't load the link", async () => {
    const { host } = await opened(new Error("Parcels isn't loaded"));
    const html = renderText(host.renderContent());
    assert.match(html, /<div class="alert error" role="alert">.*Parcels isn't loaded/);
    assert.doesNotMatch(html, /Loading your link|Make a link|data-item-names/);
  });
});
