# Roadmap

What's planned for Parcels after the 0.1 bug-fix releases, by milestone. Each item links to its issue, where the details are. The order may change, and comments are welcome in the issues.

Size: S small, M medium, L large.

## 0.2.0 – Deadlines

Never miss a pickup, return or customs deadline, and make the next delivery available everywhere.

Shipped in [0.2.0](https://github.com/fratei/ha-parcels/releases/tag/v0.2.0):

- [Needs-attention alerts and filter](https://github.com/fratei/ha-parcels/issues/4) (M)
- [Next-delivery sensors and an ETA-changed event](https://github.com/fratei/ha-parcels/issues/5) (S)
- [Estimated dates for undated parcels](https://github.com/fratei/ha-parcels/issues/23) (M), brought forward from 0.5.0

Still planned:

- [Pickup reminders and a counter view](https://github.com/fratei/ha-parcels/issues/1) (S–M)
- [Return-window countdown](https://github.com/fratei/ha-parcels/issues/2) (M)
- [Customs and import fees](https://github.com/fratei/ha-parcels/issues/3) (M)

## 0.3.0 – Act on a delivery

Reschedule, redirect or chase a delivery from Parcels, and control what notifies.

- [Manage-delivery links](https://github.com/fratei/ha-parcels/issues/6) (S–M)
- [Nobody-home alert](https://github.com/fratei/ha-parcels/issues/7) (S–M)
- ["Not received" helper](https://github.com/fratei/ha-parcels/issues/8) (S–M)
- [Notification controls](https://github.com/fratei/ha-parcels/issues/9) (S–M)
- [Actions on iPad and Android notifications](https://github.com/fratei/ha-parcels/issues/10) (S–M)
- [Open the original e-mail](https://github.com/fratei/ha-parcels/issues/11) (S)
- [Share a parcel](https://github.com/fratei/ha-parcels/issues/12) (S)

## 0.4.0 – Home Assistant everywhere

Assist, blueprints, cards, calendars, device triggers and cameras.

- [Ask Assist what arrives today](https://github.com/fratei/ha-parcels/issues/13) (M)
- [Announcements and automation blueprints](https://github.com/fratei/ha-parcels/issues/14) (S)
- [Compact Today / Next card](https://github.com/fratei/ha-parcels/issues/15) (S–M)
- [Deliveries in the phone's calendar](https://github.com/fratei/ha-parcels/issues/16) (M)
- [Device triggers](https://github.com/fratei/ha-parcels/issues/17) (M)
- [Community parcel card compatibility](https://github.com/fratei/ha-parcels/issues/18) (M)
- [Doorbell and camera delivery evidence](https://github.com/fratei/ha-parcels/issues/19) (M)

## 0.5.0 – Sources and history

More mailboxes, search, statistics and new sources.

- [Search and export](https://github.com/fratei/ha-parcels/issues/20) (S–M)
- [Delivery statistics](https://github.com/fratei/ha-parcels/issues/21) (M)
- [More mailbox types](https://github.com/fratei/ha-parcels/issues/22) (M–L)
- [Translate carrier events](https://github.com/fratei/ha-parcels/issues/24) (S–M)
- [Recipient check](https://github.com/fratei/ha-parcels/issues/25) (M)
- [Outgoing parcels](https://github.com/fratei/ha-parcels/issues/26) (M)
- [Official carrier APIs](https://github.com/fratei/ha-parcels/issues/27) (M per carrier)
- [Owner tools: e-mail dry run and anonymised samples](https://github.com/fratei/ha-parcels/issues/28) (S–M)

## Not planned

- Delivery photos: Parcels keeps no photos, and carriers' photos need their logins.
- Signing in to Amazon for "stops away": it needs an unofficial login.
- Scraping carriers' websites: it can break their terms. Community integrations that do it can be read through the community card compatibility item.
- Paid tracking APIs (Ship24, AfterShip) as sources.
- Price-drop alerts, carbon footprint, receipts and spending: these need the cloud or scraping, or go beyond deliveries.
- Reading SMS: Android only, and heavy on privacy.
