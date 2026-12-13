import assert from "node:assert/strict";
import { describe, test } from "node:test";

import type { LocaleOptions } from "../src/format.ts";
import {
  amountText,
  canShare,
  customsText,
  notReceivedText,
  payThroughText,
  shareText,
  spelledOut,
} from "../src/share.ts";
import { makeParcel } from "./helpers.ts";

const GB: LocaleOptions = {
  language: "en-GB",
  hour12: false,
  timeZone: "Europe/Lisbon",
};

const READY = makeParcel({
  merchant: "Zalando",
  carrier: "inpost",
  carrier_name: "InPost",
  tracking_number: "TESTTRACK000",
  status: "ready_for_pickup",
  pickup_point: "Cacifo InPost LIS01M, Rua Exemplo 1, 1000-001 Lisboa",
  collect_by: "2026-12-09",
  collect_by_typical: true,
  has_code: true,
});

describe("sharing a parcel", () => {
  test("says its shop, carrier, news, point and last day; the number when chosen", () => {
    assert.equal(
      shareText(READY, { number: true, code: null }, GB),
      [
        "Zalando · InPost",
        "Ready for pickup",
        "At Cacifo InPost LIS01M, Rua Exemplo 1, 1000-001 Lisboa",
        "Collect by Wed, 9 Dec 2026 (typical)",
        "Tracking number: TESTTRACK000",
      ].join("\n"),
    );
    assert.doesNotMatch(
      shareText(READY, { number: false, code: null }, GB),
      /TESTTRACK000/,
    );
  });

  test("a missed delivery waiting at a point is shared as waiting there", () => {
    const waiting = { ...READY, carrier: "ctt", carrier_name: "CTT", status: "attempted" as const, waiting: true };
    assert.equal(
      shareText(waiting, { number: false, code: null }, GB).split("\n")[1],
      "Waiting for pickup · after a missed delivery",
    );
  });

  test("a missed delivery to collect from a later day says from which day", () => {
    const later = {
      ...READY,
      carrier: "ctt",
      carrier_name: "CTT",
      status: "attempted" as const,
      waiting: true,
      pickup_point: "Loja CTT Avenidas Novas",
      available_from: "2026-12-16",
      collect_by: "2026-12-28",
      collect_by_typical: false,
    };
    assert.deepEqual(shareText(later, { number: false, code: null }, GB, "2026-12-13").split("\n").slice(2), [
      "At Loja CTT Avenidas Novas",
      "Collect from Wed, 16 Dec 2026",
      "Collect by Mon, 28 Dec 2026",
    ]);
    for (const today of ["2026-12-16", "2026-12-17", ""]) {
      assert.doesNotMatch(shareText(later, { number: false, code: null }, GB, today), /Collect from/);
    }
  });

  test("gives the code only when it's chosen", () => {
    assert.doesNotMatch(
      shareText(READY, { number: false, code: null }, GB),
      /PIN/,
    );
    assert.match(
      shareText(READY, { number: false, code: "482913" }, GB),
      /\nPIN or pickup code: 482913$/,
    );
  });

  test("of a parcel on its way says when it's expected", () => {
    const coming = makeParcel({
      merchant: "IKEA",
      eta_start: "2026-12-09",
      eta_end: "2026-12-09",
      window_start: "13:00",
      window_end: "17:00",
    });
    assert.equal(
      shareText(coming, { number: true, code: null }, GB),
      "IKEA\nExpected Wed, 9 Dec 2026 · 13:00–17:00",
    );
  });

  test("only of a parcel the viewer may see, and a private one only by its owners", () => {
    assert.ok(canShare(READY));
    assert.ok(!canShare({ ...READY, restricted: true }));
    assert.ok(canShare({ ...READY, private: true, owners: ["person.alex"] }));
    assert.ok(!canShare({ ...READY, private: true, owners: [] }));
  });
});

describe("what customs hold a parcel for", () => {
  const HELD = makeParcel({ carrier: "ups", carrier_name: "UPS" });

  test("says what to pay and by when", () => {
    const due = {
      payment: true,
      amount: "6.75",
      currency: "EUR",
      pay_by: "2026-12-07",
      pay_by_typical: false,
    };
    assert.equal(customsText(due, GB), "Pay €6.75 by Mon, 7 Dec 2026");
    assert.equal(
      customsText({ ...due, pay_by_typical: true }, GB),
      "Pay €6.75 by Mon, 7 Dec 2026 (typical)",
    );
    assert.equal(customsText({ ...due, pay_by: null }, GB), "Pay €6.75");
    assert.equal(
      customsText({ ...due, amount: null, currency: null }, GB),
      "Pay by Mon, 7 Dec 2026",
    );
    assert.equal(
      customsText({ ...due, amount: null, currency: null, pay_by: null }, GB),
      "Payment needed",
    );
    assert.equal(
      customsText({ ...due, payment: false }, GB),
      "Held at customs",
    );
  });

  test("names an amount in any currency, and nothing without one", () => {
    assert.equal(amountText("6.75", "XQZ", GB), "XQZ\u00a06.75");
    assert.equal(amountText("6.75", null, GB), "6.75");
    assert.equal(amountText(null, "EUR", GB), null);
  });

  test("says where to pay without a payment page", () => {
    assert.equal(
      payThroughText(HELD),
      "Pay through UPS's official site or app.",
    );
    assert.equal(
      payThroughText(makeParcel()),
      "Pay through the carrier's official site or app.",
    );
  });
});

test("a hold its notice says was paid says so", () => {
  const paid = {
    payment: false,
    amount: null,
    currency: null,
    pay_by: null,
    pay_by_typical: false,
    settled: true,
  };
  assert.equal(customsText(paid, GB), "Customs paid");
  assert.equal(
    customsText({ ...paid, nothing_due: true }, GB),
    "No customs to pay",
  );
});

test("a code is read one character at a time", () => {
  assert.equal(spelledOut("4829 13"), "4 8 2 9 1 3");
  assert.equal(spelledOut("AB12"), "A B 1 2");
});

describe("a parcel shown delivered that didn't arrive", () => {
  test("gets a message with its delivery, orders, carrier and number", () => {
    const delivered = makeParcel({
      merchant: "Amazon",
      carrier: "ctt",
      carrier_name: "CTT",
      tracking_number: "RR123456785PT",
      status: "delivered",
      delivered_at: "2026-12-07T14:32:00+00:00",
      left_at: "neighbour",
      order_numbers: ["302-1234567-1234567"],
    });
    assert.equal(
      notReceivedText(delivered, GB),
      [
        "Hello,",
        "",
        "My order 302-1234567-1234567 from Amazon shows as delivered on 7 Dec 2026, 14:32 (with a neighbour), but I haven't received it.",
        "",
        "Carrier: CTT",
        "Tracking number: RR123456785PT",
        "",
        "Could you please look into it?",
      ].join("\n"),
    );
  });

  test("says what it can without orders, a carrier or a time", () => {
    const bare = makeParcel({
      merchant: "Loja Exemplo",
      status: "delivered",
      delivered_undated: true,
    });
    assert.equal(
      notReceivedText(bare, GB),
      "Hello,\n\nMy Loja Exemplo parcel shows as delivered, but I haven't received it.\n\nCould you please look into it?",
    );
  });
});
