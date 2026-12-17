import assert from "node:assert/strict";
import { describe, test } from "node:test";

import "./dom.ts";

import { localeOptions } from "../src/format.ts";
import { ParcelsSearchDialog, countText } from "../src/search-dialog.ts";
import {
  MAX_RESULTS,
  compactNumber,
  foldText,
  parcelBadges,
  resultDetail,
  searchParcels,
} from "../src/search.ts";
import { STRINGS } from "../src/strings.ts";
import type { Parcel } from "../src/types.ts";
import { makeParcel } from "./helpers.ts";
import { listener, renderText } from "./render.ts";

const LOCALE = localeOptions({ language: "en-GB", config: { time_zone: "Europe/Lisbon" } });
const ZONE = "Europe/Lisbon";

const LAMP = makeParcel({
  id: "lamp",
  merchant: "Loja Ação",
  carrier: "dpd",
  carrier_name: "DPD",
  tracking_number: "09981234567890",
  order_numbers: ["PT-2026-0042"],
  items: ["Candeeiro de mesa Lumen"],
  status: "in_transit",
  eta_start: "2026-12-14",
});
const BOOKS = makeParcel({
  id: "books",
  merchant: "Livraria Exemplo",
  carrier: "ctt",
  carrier_name: "CTT",
  tracking_number: "RR123456785PT",
  references: ["REF 77 31"],
  status: "delivered",
  delivered_at: "2026-12-09T15:00:00Z",
  archived: true,
});
const NOT_MINE = makeParcel({
  id: "neighbour",
  merchant: "Loja Vizinha",
  status: "in_transit",
  eta_start: "2026-12-10",
  archived: true,
  not_mine: true,
});
const NAMED = makeParcel({ id: "named", name: "Presente da avó", status: "ordered" });
/**
 * Someone else's private parcel, with its hidden fields filled in as if they
 * had reached the page: none of them may find it.
 */
const SECRET = makeParcel({
  id: "secret",
  restricted: true,
  private: true,
  merchant: "Loja Secreta",
  seller: "Vendedor Secreto",
  name: "Prenda secreta",
  carrier: "gls",
  carrier_name: "GLS",
  tracking_number: "620417393436",
  order_numbers: ["SEC-998877"],
  references: ["REF-SECRET"],
  items: ["Anel de prata"],
  status: "out_for_delivery",
  eta_start: "2026-12-11",
});
const PARCELS: readonly Parcel[] = [LAMP, BOOKS, NOT_MINE, NAMED, SECRET];

function found(query: string, parcels: readonly Parcel[] = PARCELS): string[] {
  return searchParcels(parcels, query, LOCALE, ZONE).map((parcel) => parcel.id);
}

describe("folding", () => {
  test("drops case and accents, and collapses spaces", () => {
    assert.equal(foldText("  Loja   AÇÃO "), "loja acao");
    assert.equal(foldText("Avó"), "avo");
  });

  test("compares numbers without spaces and dashes", () => {
    assert.equal(compactNumber("RR 123-456 785 pt"), "rr123456785pt");
    assert.equal(compactNumber("PT\u20112026\u20130042"), "pt20260042");
  });
});

describe("searchParcels", () => {
  test("finds a shop, a carrier, an item or a name, whatever the case or accents", () => {
    assert.deepEqual(found("acao"), ["lamp"]);
    assert.deepEqual(found("LOJA AÇÃO"), ["lamp"]);
    assert.deepEqual(found("dpd"), ["lamp"]);
    assert.deepEqual(found("lúmen"), ["lamp"]);
    assert.deepEqual(found("presente da avo"), ["named"]);
    assert.deepEqual(found("livraria"), ["books"]);
  });

  test("needs every word, in any of what the page shows", () => {
    assert.deepEqual(found("dpd candeeiro"), ["lamp"]);
    assert.deepEqual(found("dpd livraria"), []);
  });

  test("finds a tracking, order or reference number with or without spaces and dashes", () => {
    for (const query of ["09981234567890", "0998 1234 5678 90", "0998-1234-5678-90", "81234567"]) {
      assert.deepEqual(found(query), ["lamp"], query);
    }
    assert.deepEqual(found("rr123456785pt"), ["books"]);
    assert.deepEqual(found("RR 123 456 785 PT"), ["books"]);
    assert.deepEqual(found("pt20260042"), ["lamp"]);
    assert.deepEqual(found("PT 2026 0042"), ["lamp"]);
    assert.deepEqual(found("ref7731"), ["books"]);
  });

  test("includes archived parcels and those not for this home, with their badges", () => {
    assert.deepEqual(found("vizinha"), ["neighbour"]);
    assert.deepEqual(parcelBadges(NOT_MINE), [STRINGS.searchNotMine]);
    assert.deepEqual(parcelBadges(BOOKS), [STRINGS.archived]);
    assert.deepEqual(found("archived"), ["books"]);
    assert.deepEqual(found("not for this home"), ["neighbour"]);
  });

  test("finds by status and day, as the page shows them", () => {
    assert.deepEqual(found("delivered"), ["books"]);
    assert.deepEqual(found("14 december"), ["lamp"]);
    assert.deepEqual(found("2026-12-09"), ["books"]);
  });

  test("lists the newest day first, those without a day last", () => {
    assert.deepEqual(found("loja"), ["lamp", "neighbour"]);
    const many = Array.from({ length: 3 }, (_, index) =>
      makeParcel({ id: `p${index}`, merchant: "Loja", eta_start: `2026-12-1${index}` }),
    );
    assert.deepEqual(found("loja", [...many, makeParcel({ id: "undated", merchant: "Loja" })]), [
      "p2",
      "p1",
      "p0",
      "undated",
    ]);
  });

  test("finds nothing with fewer than two letters or digits", () => {
    assert.deepEqual(found("l"), []);
    assert.deepEqual(found("  "), []);
  });

  test("finds where a parcel waits, a point or a locker, for whoever may see it", () => {
    const waiting = makeParcel({
      id: "waiting",
      merchant: "Loja Exemplo",
      status: "attempted",
      waiting: true,
      pickup_point: "Papelaria Inventada, Rua Exemplo 1",
    });
    assert.deepEqual(found("papelaria", [waiting, SECRET]), ["waiting"]);
    assert.deepEqual(found("waiting for pickup at papelaria", [waiting]), ["waiting"]);
    const hidden = makeParcel({ ...SECRET, id: "hidden", pickup_point: "Papelaria Secreta" });
    assert.deepEqual(found("papelaria secreta", [hidden]), []);
  });

  test("tells a shop's parcels of one day apart: their items, else their number's end", () => {
    const shoes = makeParcel({ ...LAMP, id: "shoes", items: ["Sapatilhas Corrida"] });
    const bare = makeParcel({ ...LAMP, id: "bare", items: [], tracking_number: "09981234567891" });
    assert.equal(resultDetail(LAMP), "Candeeiro de mesa Lumen");
    assert.equal(resultDetail(shoes), "Sapatilhas Corrida");
    assert.match(resultDetail(bare) ?? "", /67891$/);
    assert.equal(resultDetail(SECRET), null);
  });

  test("never finds someone else's private parcel by what the page hides", () => {
    for (const query of [
      "secreta",
      "vendedor",
      "prenda",
      "gls",
      "620417393436",
      "6204 1739 3436",
      "sec-998877",
      "998877",
      "ref-secret",
      "anel",
      "prata",
    ]) {
      assert.deepEqual(found(query), [], query);
    }
  });

  test("finds it by what the page shows: private parcel, its status and its day", () => {
    assert.deepEqual(found("private parcel"), ["secret"]);
    assert.deepEqual(found("out for delivery"), ["secret"]);
    assert.deepEqual(found("11 december"), ["secret"]);
  });
});

describe("the search dialog", () => {
  test("counts what it found, once a query is long enough", () => {
    assert.equal(countText("a", 0), "");
    assert.equal(countText("abc", 0), STRINGS.searchNone);
    assert.equal(countText("abc", 1), STRINGS.searchOne);
    assert.equal(countText("abc", 3), "3 parcels found");
  });

  test("shows the results as the page names them, and opens one", () => {
    const dialog = new ParcelsSearchDialog();
    dialog.parcels = PARCELS;
    dialog.locale = LOCALE;
    dialog.timeZone = ZONE;
    const opened: string[] = [];
    dialog.onOpen = (parcel) => opened.push(parcel.id);
    (dialog as unknown as { _query: string })._query = "loja";

    const content = (dialog as unknown as { renderContent(): unknown }).renderContent();
    const text = renderText(content);

    assert.match(text, /Loja Ação/);
    assert.match(text, /In transit · 14 Dec 2026/);
    assert.match(text, /Candeeiro de mesa Lumen/);
    assert.match(text, /Loja Vizinha/);
    assert.match(text, new RegExp(STRINGS.searchNotMine));
    assert.match(text, /2 parcels found/);
    assert.doesNotMatch(text, /Loja Secreta/);
    const open = listener(content, "data-result=neighbour");
    assert.equal(typeof open, "function");
    (open as (event: Event) => void).call(dialog, { currentTarget: {} } as unknown as Event);
    assert.deepEqual(opened, ["neighbour"]);
  });

  test("shows at most the first results, and says so", () => {
    const dialog = new ParcelsSearchDialog();
    dialog.parcels = Array.from({ length: MAX_RESULTS + 5 }, (_, index) =>
      makeParcel({ id: `p${index}`, merchant: "Loja" }),
    );
    (dialog as unknown as { _query: string })._query = "loja";
    const text = renderText((dialog as unknown as { renderContent(): unknown }).renderContent());
    assert.equal(text.match(/data-result=/g)?.length, MAX_RESULTS);
    assert.match(text, /55 parcels found/);
    assert.match(text, /Showing the first 50/);
  });
});
