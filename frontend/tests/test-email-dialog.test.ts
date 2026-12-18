import assert from "node:assert/strict";
import { afterEach, describe, test } from "node:test";

import "./dom.ts";

import { REVOKE_AFTER } from "../src/download.ts";
import { localeOptions } from "../src/format.ts";
import { STRINGS } from "../src/strings.ts";
import {
  MAX_EML_BYTES,
  ParcelsTestEmailDialog,
  aiNumbers,
  fileToBase64,
  normalizeSample,
  normalizeTestEmail,
  partText,
  refusalText,
  replacedText,
  secondsText,
  senderLines,
  wouldLines,
  type EmailPick,
  type TestEmail,
  type TestWould,
} from "../src/test-email-dialog.ts";
import { flush } from "./helpers.ts";
import { listener, renderText } from "./render.ts";

const GB = localeOptions({ language: "en-GB", config: { time_zone: "Europe/Lisbon" } });

/** parcels/test_email's answer for a CTT e-mail of a parcel, made up. */
const ANSWER = {
  source: "mailbox",
  checked_as: null,
  subject: "A sua encomenda <b>RR123456785PT</b>",
  sender: "info@ctt.pt",
  received: "2026-11-16T09:30:00+00:00",
  reading: {
    reader: "ctt",
    kind: "in_transit",
    confidence: 0.9,
    merchant: null,
    order_numbers: [],
    items: ["Caneca azul"],
    language: "pt",
    recipient: "ask",
    shipments: [
      {
        carrier: "ctt",
        tracking_number: "RR123456785PT",
        kind: "in_transit",
        eta_start: "2026-11-18",
        eta_end: "2026-11-19",
        window_start: "09:00",
        window_end: "13:00",
        event_time: null,
        pickup_point: null,
        has_code: true,
        reference: null,
        order_numbers: [],
        items: [],
        collect_by: null,
        next_attempt: null,
      },
    ],
  },
  why: {
    sender: {
      domain: "ctt.pt",
      authenticated: true,
      known: true,
      verified: true,
      shopify: false,
      method: "dmarc",
      reason: null,
    },
    notes: ["eta_from_window"],
  },
  would: {
    action: "apply",
    shipments: [{ tracking_number: "RR123456785PT", parcels: [{ id: "p1", title: "Worten" }] }],
  },
  ai: null,
};

const SAMPLE = {
  ok: true,
  reason: null,
  filename: "parcels-sample-2026-11-17.eml",
  eml: "From: CTT <info@ctt.pt>\r\nSubject: A sua encomenda\r\n\r\nRR987654321PT\r\n",
  original_text: "Olá Alex Exemplo, RR123456785PT",
  sample_text: "Olá Cliente Exemplo, RR987654321PT",
  replaced: [
    {
      kind: "tracking_number",
      count: 2,
      formats: [
        { before: "S10", after: "S10" },
        { before: "S10", after: "S10" },
      ],
    },
    { kind: "name", count: 1, formats: [] },
  ],
};

interface TestHost {
  hass: unknown;
  renderRoot: unknown;
  locale: unknown;
  _test: unknown;
  _ai: unknown;
  _sample: unknown;
  _error: string | null;
  _outcome: string;
  open(pick: EmailPick, returnFocus: null): Promise<void>;
  openFile(file: File, returnFocus: null): Promise<void>;
  closeDialog(): void;
  renderContent(): unknown;
}

interface Pending {
  message: Record<string, unknown>;
  resolve(value: unknown): void;
  reject(error: unknown): void;
}

/** The dialog, ready to open; Home Assistant answers each command when told to. */
function dialog(): { host: TestHost; pending: Pending[] } {
  const host = new ParcelsTestEmailDialog() as unknown as TestHost;
  const pending: Pending[] = [];
  host.hass = {
    callWS: (message: Record<string, unknown>) =>
      new Promise((resolve, reject) => pending.push({ message, resolve, reject })),
  };
  host.locale = GB;
  const element = { open: false, showModal: () => (element.open = true), close: () => (element.open = false) };
  host.renderRoot = {
    querySelector: (selector: string) => (selector === "dialog" ? element : { focus() {} }),
  };
  Object.defineProperty(host, "isConnected", { value: true });
  Object.defineProperty(host, "updateComplete", { value: Promise.resolve(true) });
  return { host, pending };
}

async function opened(pick: EmailPick = { parcel_id: "p1", origin_id: "m1" }) {
  const { host, pending } = dialog();
  void host.open(pick, null);
  await flush();
  return { host, pending };
}

async function click(host: TestHost, marker: string): Promise<void> {
  const handler = listener(host.renderContent(), marker) as (() => Promise<void> | void) | undefined;
  assert.ok(handler, `${marker} has a click listener`);
  await handler.call(host);
}

const restore: (() => void)[] = [];

/** Replaces a global for one test. */
function stub(name: string, value: unknown, target: object = globalThis): void {
  const before = Object.getOwnPropertyDescriptor(target, name);
  Object.defineProperty(target, name, { value, configurable: true, writable: true });
  restore.push(() => {
    if (before) {
      Object.defineProperty(target, name, before);
    } else {
      delete (target as Record<string, unknown>)[name];
    }
  });
}

afterEach(() => {
  while (restore.length) {
    restore.pop()?.();
  }
});

describe("Home Assistant's answers", () => {
  test("a test: the reading, why and what Parcels would do", () => {
    const test = normalizeTestEmail(ANSWER);
    assert.ok(test);
    assert.equal(test.reading.reader, "ctt");
    assert.deepEqual(test.reading.items, ["Caneca azul"]);
    assert.equal(test.reading.shipments[0]?.trackingNumber, "RR123456785PT");
    assert.equal(test.reading.shipments[0]?.hasCode, true);
    assert.equal(test.why.sender.verified, true);
    assert.deepEqual(test.would.shipments[0]?.parcels, [{ id: "p1", title: "Worten" }]);
    assert.equal(normalizeTestEmail({ ...ANSWER, checked_as: "elsewhere" })?.checkedAs, null);
    assert.equal(normalizeTestEmail({ ...ANSWER, checked_as: "google" })?.checkedAs, "google");
    for (const value of [null, [], "x", { ...ANSWER, reading: null }, { ...ANSWER, reading: {} }]) {
      assert.equal(normalizeTestEmail(value), null);
    }
  });

  test("a sample: its file only when it was made, under a name Parcels gives", () => {
    const sample = normalizeSample(SAMPLE);
    assert.equal(sample?.ok, true);
    assert.deepEqual(sample?.file, {
      filename: "parcels-sample-2026-11-17.eml",
      mime: "message/rfc822",
      content: SAMPLE.eml,
    });
    assert.equal(normalizeSample({ ...SAMPLE, filename: "../x.eml" })?.file?.filename, "parcels-sample.eml");
    const refused = normalizeSample({ ok: false, reason: "leak", original_text: "x" });
    assert.equal(refused?.file, null);
    assert.equal(refused?.reason, "leak");
    assert.equal(normalizeSample({ ...SAMPLE, eml: "" })?.ok, false);
    assert.equal(normalizeSample({ eml: "x" }), null);
  });
});

describe("what the dialog says", () => {
  const would = (value: Partial<TestWould>): string[] =>
    wouldLines({ action: "apply", reason: null, shipments: [], ...value });

  test("what Parcels would do now", () => {
    const join = (parcels: { id: string; title: string | null }[]) => ({
      trackingNumber: "RR123456785PT",
      parcels,
    });
    assert.deepEqual(would({ shipments: [join([])] }), ["A parcel of its own."]);
    assert.deepEqual(would({ shipments: [join([{ id: "p1", title: "Worten" }])] }), ["Joins Worten."]);
    assert.deepEqual(would({ shipments: [join([{ id: "p1", title: null }])] }), [
      "Joins a parcel you can't see.",
    ]);
    assert.deepEqual(
      would({
        shipments: [
          join([
            { id: "p1", title: "Worten" },
            { id: "p2", title: "CTT" },
          ]),
          { trackingNumber: "1Z999AA10123456784", parcels: [] },
        ],
      }),
      ["RR123456785PT: Joins Worten, CTT, as one parcel.", "1Z999AA10123456784: A parcel of its own."],
    );
    assert.deepEqual(would({}), ["Nothing to add to a parcel."]);
    assert.deepEqual(would({ action: "review", reason: "unknown_sender" }), [
      "Needs review: Unknown sender.",
    ]);
    assert.deepEqual(would({ action: "ai", reason: "unknown_format" }), [
      "Waits for the local AI to read it: Unknown e-mail format.",
    ]);
    assert.deepEqual(would({ action: "ignore", reason: "ignored_sender" }), [STRINGS.testWouldIgnored]);
    assert.deepEqual(would({ action: "ignore", reason: "not_authenticated" }), [
      STRINGS.testWouldUnverified,
    ]);
    for (const [action, line] of [
      ["filtered", STRINGS.testWouldFiltered],
      ["not_parcel", STRINGS.testWouldNotParcel],
      ["refund", STRINGS.testWouldRefund],
      ["return", STRINGS.testWouldReturn],
    ] as const) {
      assert.deepEqual(would({ action }), [line]);
    }
    assert.deepEqual(would({ action: "later" }), ["Something this page doesn't know: later."]);
  });

  test("why, about the sender", () => {
    const sender = {
      domain: "example.com",
      authenticated: true,
      known: true,
      verified: true,
      shopify: false,
      method: "dkim",
      reason: null,
    };
    assert.deepEqual(senderLines(sender), [
      "example.com: verified (DKIM) and a sender Parcels knows or you trust.",
    ]);
    assert.deepEqual(senderLines({ ...sender, known: false, verified: false, shopify: true }), [
      "example.com: authenticated (DKIM), but not a sender Parcels knows or you trust.",
      "Sent through Shopify.",
    ]);
    assert.deepEqual(
      senderLines({
        ...sender,
        authenticated: false,
        verified: false,
        method: "none",
        reason: "untrusted_authserv",
      }),
      ["example.com: not verified. Authentication results from an unknown server."],
    );
  });

  test("the AI's time, what a sample replaced, and why there's none", () => {
    assert.equal(secondsText(34.2, GB), "Answered in 34 s.");
    assert.equal(secondsText(2.46, GB), "Answered in 2.5 s.");
    assert.equal(secondsText(1, GB), "Answered in 1 s.");
    assert.equal(
      replacedText({ kind: "tracking_number", count: 2, formats: SAMPLE.replaced[0]!.formats }),
      "Tracking numbers: 2 (S10 → S10)",
    );
    assert.equal(replacedText({ kind: "gift_message", count: 1, formats: [] }), "Gift message: 1");
    assert.equal(
      refusalText("leak"),
      "Couldn't make a safe sample of this e-mail. Some of its personal data would have stayed in the sample.",
    );
    assert.equal(refusalText(null), STRINGS.testSampleRefused);
    assert.match(refusalText("unreadable_as_sent"), /much shorter than in your mailbox\.$/);
    assert.equal(
      refusalText("unreadable_as_sent", "file"),
      "Couldn't make a safe sample of this e-mail. Parcels can't read this e-mail as it was " +
        "sent: its text as sent is empty.",
    );
    assert.equal(refusalText("leak", "file"), refusalText("leak"));
    assert.equal(
      partText({ type: "text/plain", bytes: 1, encoding: null, charset: null, file: false }),
      "text/plain, 1 byte",
    );
  });

  test("a chosen file is sent as base64", async () => {
    const bytes = new Uint8Array(70_000).map((_, index) => index % 251);
    const sent = await fileToBase64(new Blob([bytes]));
    assert.deepEqual(new Uint8Array(Buffer.from(sent, "base64")), bytes);
  });
});

describe("the dialog", () => {
  test("reads the e-mail it was opened on, and shows it as text", async () => {
    const { host, pending } = await opened({ review_id: "r1" });
    assert.deepEqual(pending.map((p) => p.message), [{ type: "parcels/test_email", review_id: "r1" }]);
    assert.match(renderText(host.renderContent()), new RegExp(STRINGS.testEmailLoading));

    pending[0]?.resolve(ANSWER);
    await flush();

    const html = renderText(host.renderContent());
    // Lit writes an e-mail's text as text: the test sees it as it was sent.
    assert.match(html, /<dd>A sua encomenda <b>RR123456785PT<\/b><\/dd>/);
    assert.match(html, /<dt>Reader<\/dt><dd>CTT<\/dd>/);
    assert.match(html, /<dt>Confidence<\/dt><dd>90%<\/dd>/);
    assert.match(html, /<dt>Who it's for<\/dt><dd>Maybe one of your people: Parcels would ask<\/dd>/);
    assert.match(html, /<dt>Expected<\/dt><dd>Wed 18 Nov – Thu 19 Nov<\/dd>/);
    assert.match(html, /<dt>Code<\/dt><dd>Found, not shown<\/dd>/);
    assert.match(html, /Downloaded again from its mailbox\./);
    assert.match(html, /<ul class="lines" data-would> <li>Joins Worten\.<\/li>/);
    assert.doesNotMatch(html, /data-sample-warning|data-read-text/);
  });

  test("shows the text Parcels read, as text, folded away (#35)", async () => {
    const { host, pending } = await opened();
    pending[0]?.resolve({ ...ANSWER, text: "Olá <b>Alex</b>,\nCódigo: ••••••" });
    await flush();
    const html = renderText(host.renderContent());
    assert.match(html, /<details class="read-text" data-read-text>/);
    assert.match(html, /aria-label="The text Parcels read"/);
    assert.match(html, /data-text>Olá <b>Alex<\/b>, Código: ••••••<\/div>/);
    pending.length = 0;
    const empty = await opened();
    empty.pending[0]?.resolve({ ...ANSWER, text: "" });
    await flush();
    const none = renderText(empty.host.renderContent());
    // Outside the box of the e-mail's own text, so it can't be taken for it.
    assert.match(none, /<p class="hint" data-text-empty>Parcels read no text in this e-mail\.<\/p>/);
    assert.doesNotMatch(none, /data-text>/);
  });

  test("says how a file's sender was checked", async () => {
    const { host, pending } = dialog();
    const file = new File(["From: info@ctt.pt\r\n\r\nOlá"], "ctt.eml", { type: "message/rfc822" });
    void host.openFile(file, null);
    await flush();
    assert.deepEqual(pending[0]?.message, {
      type: "parcels/test_email",
      eml: Buffer.from("From: info@ctt.pt\r\n\r\nOlá").toString("base64"),
    });
    pending[0]?.resolve({ ...ANSWER, source: "file", checked_as: "google" });
    await flush();
    assert.match(
      renderText(host.renderContent()),
      /From the file ctt\.eml\. Its sender is checked with the authentication results that Gmail's server wrote/,
    );
  });

  test("never sends a file over 1 MB", async () => {
    const { host, pending } = dialog();
    await host.openFile(new File([new Uint8Array(MAX_EML_BYTES + 1)], "big.eml"), null);
    await flush();
    assert.equal(pending.length, 0);
    assert.equal(host._error, STRINGS.testFileTooLarge);
  });

  test("asks the local AI only when told, and says how long it took", async () => {
    const { host, pending } = await opened();
    pending[0]?.resolve(ANSWER);
    await flush();

    const asked = click(host, "data-ai");
    await flush();
    assert.deepEqual(pending[1]?.message, {
      type: "parcels/test_email",
      parcel_id: "p1",
      origin_id: "m1",
      use_ai: true,
    });
    assert.match(renderText(host.renderContent()), new RegExp(STRINGS.testAiReading));
    pending[1]?.resolve({
      ...ANSWER,
      ai: {
        error: null,
        seconds: 34.2,
        reading: { ...ANSWER.reading, reader: "ai", merchant: "Worten" },
        notes: [],
      },
    });
    await asked;
    const html = renderText(host.renderContent());
    assert.match(html, /data-ai-status>Answered in 34 s\.</);
    assert.match(html, /data-reading="ai"> <dt>Reader<\/dt><dd>The local AI<\/dd>/);

    const again = click(host, "data-ai");
    await flush();
    pending[2]?.resolve({ ...ANSWER, ai: { error: "not_configured", seconds: null } });
    await again;
    assert.match(renderText(host.renderContent()), /No local AI is set up in the Parcels options\./);
  });

  test("a sample replaces the numbers the local AI read too", () => {
    const shipment = (trackingNumber: string | null) =>
      ({ trackingNumber }) as unknown as TestEmail["reading"]["shipments"][number];
    const reading = {
      orderNumbers: ["EX-1001", "4521"],
      shipments: [shipment("RR123456785PT"), shipment(null), shipment("EX-1001")],
    } as unknown as TestEmail["reading"];
    assert.deepEqual(aiNumbers(null), []);
    assert.deepEqual(aiNumbers({ error: null, seconds: 3, reading: null, notes: [] }), []);
    assert.deepEqual(aiNumbers({ error: null, seconds: 3, reading, notes: [] }), [
      "EX-1001",
      "4521",
      "RR123456785PT",
    ]);
  });

  test("makes a sample to review side by side, then downloads it", async () => {
    const { host, pending } = await opened({ filtered_id: "f1" });
    pending[0]?.resolve(ANSWER);
    await flush();

    const made = click(host, "data-sample");
    await flush();
    assert.deepEqual(pending[1]?.message, {
      type: "parcels/test_email/sample",
      filtered_id: "f1",
      numbers: [],
    });
    pending[1]?.resolve(SAMPLE);
    await made;

    const html = renderText(host.renderContent());
    assert.match(html, /data-sample-status>The sample reads the same as the e-mail/);
    // One landmark per name: each text is its own region (axe landmark-unique).
    for (const title of ["test-original-title", "test-copy-title"]) {
      assert.equal(html.split(`aria-labelledby="${title}"`).length - 1, 1);
    }
    assert.match(html, /data-sample-warning>.*it's a made-up test e-mail that still needs your eyes/);
    assert.match(html, /data-original>Olá Alex Exemplo, RR123456785PT</);
    assert.match(html, /data-sample-text>Olá Cliente Exemplo, RR987654321PT</);
    assert.match(html, /<li>Tracking numbers: 2 \(S10 → S10\)<\/li><li>Names: 1<\/li>/);

    const clicked: string[] = [];
    const anchor = {
      href: "",
      download: "",
      style: { display: "" },
      click: () => clicked.push(anchor.download),
      remove: () => {},
    };
    const timers: number[] = [];
    stub("document", { createElement: () => anchor, body: { append: () => {} } });
    stub("createObjectURL", () => "blob:sample", URL);
    stub("revokeObjectURL", () => {}, URL);
    stub("setTimeout", (_run: () => void, delay: number) => timers.push(delay));
    await click(host, "data-download");
    assert.deepEqual(clicked, ["parcels-sample-2026-11-17.eml"]);
    assert.deepEqual(timers, [REVOKE_AFTER]);
    assert.match(renderText(host.renderContent()), /Downloading parcels-sample-2026-11-17\.eml\./);
  });

  test("says why there's no sample, with nothing to download", async () => {
    const { host, pending } = await opened();
    pending[0]?.resolve(ANSWER);
    await flush();
    const made = click(host, "data-sample");
    await flush();
    pending[1]?.resolve({ ok: false, reason: "different_reading", original_text: "x" });
    await made;
    const html = renderText(host.renderContent());
    assert.match(html, /Couldn't make a safe sample of this e-mail\. The sample didn't read the same/);
    assert.doesNotMatch(html, /data-download|data-original/);
  });

  test("says when it can't read the e-mail as sent, with how it was sent (#35)", async () => {
    const { host, pending } = await opened();
    pending[0]?.resolve(ANSWER);
    await flush();
    const made = click(host, "data-sample");
    await flush();
    pending[1]?.resolve({
      ok: false,
      reason: "unreadable_as_sent",
      original_text: "",
      parts: [
        { type: "multipart/mixed", bytes: null, encoding: null, charset: null, file: false },
        { type: "text/html", bytes: 0, encoding: "quoted-printable", charset: "utf-8", file: false },
        { type: "application/ms-tnef", bytes: 4, encoding: "base64", charset: null, file: true },
      ],
    });
    await made;
    const html = renderText(host.renderContent());
    assert.match(html, /Parcels can't read this e-mail as it was sent/);
    assert.match(
      html,
      /data-parts> <li>multipart\/mixed<\/li><li>text\/html, 0 bytes, quoted-printable, utf-8<\/li><li>application\/ms-tnef, 4 bytes, base64, a file<\/li>/,
    );
    assert.doesNotMatch(html, /data-download|data-original/);
  });

  test("drops an answer that comes after it closed", async () => {
    const { host, pending } = await opened();
    host.closeDialog();
    pending[0]?.resolve(ANSWER);
    await flush();
    assert.equal(host._test, null);
  });

  test("shows Home Assistant's error", async () => {
    const { host, pending } = await opened();
    pending[0]?.reject({ code: "validation_error", message: "The e-mail isn't in the mailbox anymore." });
    await flush();
    assert.match(host._error ?? "", /The e-mail isn't in the mailbox anymore\./);
    assert.doesNotMatch(renderText(host.renderContent()), new RegExp(STRINGS.testEmailLoading));
  });
});
