# Roadmap

What's planned for Parcels, by milestone: the next releases first, then what comes later. Each item links to its issue, where the details are. The order may change, and comments are welcome in the issues.

Size: S small, M medium, L large.

## 0.2.0 – Needs attention and estimates

Needs-attention alerts and filter, estimated delivery days, next-delivery sensors and an ETA-changed event. Shipped in [0.2.0](https://github.com/fratei/ha-parcels/releases/tag/v0.2.0):

- [Needs-attention alerts and filter](https://github.com/fratei/ha-parcels/issues/4) (M)
- [Next-delivery sensors and an ETA-changed event](https://github.com/fratei/ha-parcels/issues/5) (S)
- [Estimated dates for undated parcels](https://github.com/fratei/ha-parcels/issues/23) (M)

## 0.2.1 – Heads-up and returns

A heads-up the day before a delivery, muting per shop or carrier, and the return-window countdown. Shipped in [0.2.1](https://github.com/fratei/ha-parcels/releases/tag/v0.2.1):

- [Heads-up the day before and muting per shop or carrier](https://github.com/fratei/ha-parcels/issues/9) (S–M)
- [Return-window countdown](https://github.com/fratei/ha-parcels/issues/2) (M)

## 0.3.0 – Today at a glance

A compact Today / Next card, Assist's answer to what arrives today, and deliveries in the phone's calendar. Shipped in [0.3.0](https://github.com/fratei/ha-parcels/releases/tag/v0.3.0):

- [Compact Today / Next card](https://github.com/fratei/ha-parcels/issues/15) (S–M)
- [Ask Assist what arrives today](https://github.com/fratei/ha-parcels/issues/13) (M)
- [Deliveries in the phone's calendar](https://github.com/fratei/ha-parcels/issues/16) (M)

## 0.4.0 – Links and buttons

Links to manage a delivery and open its order, buttons on notifications, quiet hours, and a plain look for themed dashboards. Shipped in [0.4.0](https://github.com/fratei/ha-parcels/releases/tag/v0.4.0):

- [Manage-delivery links](https://github.com/fratei/ha-parcels/issues/6) (S–M)
- [Buttons on notifications](https://github.com/fratei/ha-parcels/issues/10) (S–M)
- [Quiet hours, muting per status and time-sensitive notifications](https://github.com/fratei/ha-parcels/issues/29) (S)
- [Plain appearance for the Today and list cards](https://github.com/fratei/ha-parcels/issues/30) (S)

## 0.4.1 – Doorbell and nobody home

A delivery seen by the doorbell or a camera, and an alert when a parcel comes with nobody home. Shipped in [0.4.1](https://github.com/fratei/ha-parcels/releases/tag/v0.4.1):

- [Doorbell and camera delivery evidence](https://github.com/fratei/ha-parcels/issues/19) (M)
- [Nobody-home alert](https://github.com/fratei/ha-parcels/issues/7) (S–M)

## 0.5.0 – Pickups and deadlines

Pickup reminders, customs fees, help when a parcel didn't arrive, the original e-mail and sharing a parcel. Shipped in [0.5.0](https://github.com/fratei/ha-parcels/releases/tag/v0.5.0):

- [Pickup reminders and a counter view](https://github.com/fratei/ha-parcels/issues/1) (S–M)
- [Customs and import fees](https://github.com/fratei/ha-parcels/issues/3) (M)
- ["Not received" helper](https://github.com/fratei/ha-parcels/issues/8) (S–M)
- [Open the original e-mail](https://github.com/fratei/ha-parcels/issues/11) (S)
- [Share a parcel](https://github.com/fratei/ha-parcels/issues/12) (S)

## 0.6.0 – Automations and speakers

Parcels' own triggers and conditions in the automation editor, blueprints for speakers and reminders, and community parcel cards. Shipped in [0.6.0](https://github.com/fratei/ha-parcels/releases/tag/v0.6.0):

- [Triggers and conditions in the automation editor](https://github.com/fratei/ha-parcels/issues/17) (M)
- [Blueprints for speakers and reminders](https://github.com/fratei/ha-parcels/issues/14) (S)
- [Community parcel card compatibility](https://github.com/fratei/ha-parcels/issues/18) (M)

## 0.7.0 – History and sources

Search and export, delivery statistics, translated tracking events, who a parcel is for, and tools to test an e-mail. Shipped in [0.7.0](https://github.com/fratei/ha-parcels/releases/tag/v0.7.0):

- [Search and export](https://github.com/fratei/ha-parcels/issues/20) (S–M)
- [Delivery statistics](https://github.com/fratei/ha-parcels/issues/21) (M)
- [Translate carrier events](https://github.com/fratei/ha-parcels/issues/24) (S–M)
- [Recipient check](https://github.com/fratei/ha-parcels/issues/25) (M)
- [Owner tools: e-mail dry run and anonymised samples](https://github.com/fratei/ha-parcels/issues/28) (S–M)

## Later

### Sources

More mailboxes and new sources.

- [More mailbox types](https://github.com/fratei/ha-parcels/issues/22) (M–L)
- [Outgoing parcels](https://github.com/fratei/ha-parcels/issues/26) (M)
- [Official carrier APIs](https://github.com/fratei/ha-parcels/issues/27) (M per carrier)

## Not planned

- Delivery photos: Parcels keeps no photos, and carriers' photos need their logins.
- Signing in to Amazon for "stops away": it needs an unofficial login.
- Scraping carriers' websites: it can break their terms. Community integrations that do it can be read through the community card compatibility item.
- Paid tracking APIs (Ship24, AfterShip) as sources.
- Price-drop alerts, carbon footprint, receipts and spending: these need the cloud or scraping, or go beyond deliveries.
- Reading SMS: Android only, and heavy on privacy.
