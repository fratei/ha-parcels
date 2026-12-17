import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import { localeOptions } from "../src/format.ts";
import {
  ParcelsStatsDialog,
  daysText,
  normalizeStatistics,
  onTimeText,
  rowName,
  sortRows,
  type Figures,
  type StatisticsRow,
} from "../src/stats-dialog.ts";
import { STRINGS } from "../src/strings.ts";
import { flush } from "./helpers.ts";
import { listener, renderText } from "./render.ts";

const NONE: Figures = {
  delivered: 0,
  inferred: 0,
  timed: 0,
  typical_days: null,
  slowest_days: null,
  promised: 0,
  on_time: 0,
  early: 0,
  late: 0,
  on_time_percent: null,
  missed: 0,
  pickups: 0,
};

function row(key: string, name: string | null, figures: Partial<Figures>): StatisticsRow {
  return { key, name, ...NONE, ...figures };
}

const DPD = row("dpd", "DPD", { delivered: 30, typical_days: 2, slowest_days: 5, promised: 25, on_time: 20, early: 4, late: 5, on_time_percent: 80, timed: 30 });
const CTT = row("ctt", "CTT", { delivered: 4, typical_days: 3, promised: 3, on_time: 3, timed: 4 });
const UNKNOWN = row("unknown", null, { delivered: 1 });

const ANSWER = {
  from: "2026-10",
  to: "2026-12",
  months: 3,
  private_not_counted: 2,
  total: { ...NONE, delivered: 35 },
  carriers: [
    { carrier: "dpd", ...DPD },
    { carrier: "ctt", ...CTT },
    { carrier: "unknown", ...UNKNOWN },
  ],
  shops: [{ shop: "lojaexemplo", name: "Loja Exemplo", ...NONE, delivered: 35 }],
};

describe("the statistics", () => {
  test("read Home Assistant's answer, anything unexpected as nothing", () => {
    const stats = normalizeStatistics(ANSWER);
    assert.equal(stats?.carriers.length, 3);
    assert.deepEqual(stats?.carriers[0], DPD);
    assert.equal(stats?.private_not_counted, 2);
    assert.equal(normalizeStatistics({ from: 3 }), null);
    assert.equal(normalizeStatistics(null), null);
    const odd = normalizeStatistics({
      from: "2026-10",
      to: "2026-12",
      total: { delivered: -1, typical_days: "2" },
      carriers: [{ carrier: "" }, "x", { carrier: "dpd", delivered: 2.5 }],
    });
    assert.deepEqual(odd?.total, NONE);
    assert.deepEqual(
      odd?.carriers.map((item) => [item.key, item.delivered]),
      [["dpd", 0]],
    );
  });

  test("show days, approximate where they're slowest, and over 30", () => {
    assert.equal(daysText(null), "—");
    assert.equal(daysText(1), "1 day");
    assert.equal(daysText(4), "4 days");
    assert.equal(daysText(31), STRINGS.statsDaysMore);
  });

  test("count on time always, and its percentage only when Home Assistant gives one", () => {
    assert.equal(onTimeText(NONE), "—");
    assert.equal(onTimeText(CTT), "3 of 3");
    assert.equal(onTimeText(DPD), "20 of 25 · 80%");
  });

  test("name an unknown carrier or shop", () => {
    assert.equal(rowName(UNKNOWN, "carriers"), STRINGS.statsUnknownCarrier);
    assert.equal(rowName(row("unknown", null, {}), "shops"), STRINGS.statsUnknownShop);
    assert.equal(rowName(DPD, "carriers"), "DPD");
  });

  test("sort by any column, rows without a value last", () => {
    const rows = [CTT, UNKNOWN, DPD];
    const keys = (key: Parameters<typeof sortRows>[1]["key"], descending: boolean): string[] =>
      sortRows(rows, { key, descending }, "carriers").map((item) => item.key);
    assert.deepEqual(keys("delivered", true), ["dpd", "ctt", "unknown"]);
    assert.deepEqual(keys("delivered", false), ["unknown", "ctt", "dpd"]);
    assert.deepEqual(keys("typical", false), ["dpd", "ctt", "unknown"]);
    assert.deepEqual(keys("on_time", true), ["ctt", "dpd", "unknown"]);
    assert.deepEqual(keys("name", false), ["ctt", "dpd", "unknown"]);
  });
});

interface StatsHost {
  hass: unknown;
  renderRoot: unknown;
  locale: unknown;
  _stats: unknown;
  _months: number;
  open(returnFocus: null): Promise<void>;
  renderContent(): unknown;
}

describe("the statistics dialog", () => {
  async function opened(): Promise<{ host: StatsHost; sent: Record<string, unknown>[]; answers: ((value: unknown) => void)[] }> {
    const host = new ParcelsStatsDialog() as unknown as StatsHost;
    const sent: Record<string, unknown>[] = [];
    const answers: ((value: unknown) => void)[] = [];
    host.hass = {
      callWS: (message: Record<string, unknown>) =>
        new Promise((resolve) => {
          sent.push(message);
          answers.push(resolve);
        }),
    };
    host.locale = localeOptions({ language: "en-GB" });
    const element = { open: false, showModal: () => (element.open = true) };
    host.renderRoot = {
      querySelector: (selector: string) => (selector === "dialog" ? element : { focus() {} }),
    };
    Object.defineProperty(host, "isConnected", { value: true });
    Object.defineProperty(host, "updateComplete", { value: Promise.resolve(true) });
    void host.open(null);
    await flush();
    return { host, sent, answers };
  }

  test("shows a period's figures by carrier, sortable, with the private ones counted apart", async () => {
    const { host, sent, answers } = await opened();
    assert.deepEqual(sent, [{ type: "parcels/statistics", months: 3 }]);
    assert.match(renderText(host.renderContent()), new RegExp(STRINGS.statsLoading));
    answers[0]?.(ANSWER);
    await flush();

    const text = renderText(host.renderContent());
    assert.match(text, /35 parcels delivered, Oct 2026 to Dec 2026\. 2 private parcels not counted\./);
    assert.match(text, /<th scope="row">DPD<\/th> <td>30<\/td><td>2 days<\/td><td>about 5 days<\/td><td>20 of 25 · 80%<\/td>/);
    assert.match(text, /<th scope="row">CTT<\/th> <td>4<\/td><td>3 days<\/td><td>—<\/td><td>3 of 3<\/td>/);
    assert.match(text, new RegExp(`<th scope="row">${STRINGS.statsUnknownCarrier}</th>`));
    assert.match(text, /aria-sort="descending"> <button type="button" data-sort="delivered"/);

    const sort = listener(host.renderContent(), "data-sort=typical");
    (sort as () => void).call(host);
    assert.match(renderText(host.renderContent()), /aria-sort="descending"> <button type="button" data-sort="typical"/);

    const shops = listener(host.renderContent(), "data-group=shops");
    (shops as () => void).call(host);
    assert.match(renderText(host.renderContent()), /<th scope="row">Loja Exemplo<\/th>/);
  });

  test("says when the table scrolls sideways, and lets the keyboard scroll it", async () => {
    const { host, answers } = await opened();
    answers[0]?.(ANSWER);
    await flush();
    const wrap = { scrollWidth: 720, clientWidth: 512 };
    const dialog = { open: true };
    host.renderRoot = {
      querySelector: (selector: string) => (selector === ".table-wrap" ? wrap : dialog),
    };
    (host as unknown as { _measure(): void })._measure();

    const text = renderText(host.renderContent());
    assert.match(text, new RegExp(STRINGS.statsScrollHint));
    assert.match(text, /class="table-wrap" role="region" aria-label="Delivery statistics" tabindex="0"/);

    wrap.scrollWidth = 512;
    (host as unknown as { _measure(): void })._measure();
    assert.doesNotMatch(renderText(host.renderContent()), new RegExp(STRINGS.statsScrollHint));
  });

  test("asks for another period, and only its answer counts", async () => {
    const { host, sent, answers } = await opened();
    const twelve = listener(host.renderContent(), "data-months=12");
    (twelve as () => void).call(host);
    await flush();
    assert.deepEqual(sent.map((message) => message.months), [3, 12]);
    answers[1]?.({ ...ANSWER, months: 12, from: "2026-01" });
    answers[0]?.(ANSWER);
    await flush();
    assert.equal((host._stats as { months: number } | null)?.months, 12);
  });
});
