# Parcels

A Home Assistant integration that tracks your parcels from your shipping
e-mails. It reads Outlook.com and Gmail mailboxes with read-only access, keeps
each parcel once, shows the week's deliveries and return pickups on a Parcels
page and, on their day, puts them on your iPhones as Live Activities and in a
persistent notification in Home Assistant.

Everything runs in Home Assistant. Parcels has no server of its own: it talks
to Microsoft or Google with an app you register yourself, and, only if you
turn them on, to 17TRACK through Home Assistant's 17TRACK integration, to a
local AI model on your Home Assistant host, and to the Parcel app at
api.parcel.app, which Parcels contacts itself with your API key.

- [What it does](#what-it-does)
- [Privacy and safety](#privacy-and-safety)
- [Requirements](#requirements)
- [Install](#install)
- [Set up](#set-up)
- [Options](#options)
- [The Parcels page](#the-parcels-page)
- [Delivery day](#delivery-day)
- [Assist](#assist)
- [Calendar on your phone](#calendar-on-your-phone)
- [Shipped without a tracking number](#shipped-without-a-tracking-number)
- [17TRACK](#17track)
- [Parcel app](#parcel-app)
- [Local AI](#local-ai)
- [Entities, actions and events](#entities-actions-and-events)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [Development](#development)

## What it does

- **Mailboxes**: personal Microsoft accounts (Outlook.com, Hotmail, Live) and
  Gmail, signed in from Home Assistant with OAuth. Add as many as you like.
- **Senders it understands**: Amazon (amazon.es, .com, .co.uk, .de, .fr, .it
  and .nl), Shopify stores, Shop, Leroy Merlin Portugal, Zara, and the
  carriers CTT and CTT Expresso, DPD, GLS, SEUR, UPS, FedEx, DHL, Correos
  Express, MRW, Nacex, Paack, and InPost and Vinted Go. In other e-mails a generic detector
  finds tracking numbers, and checks the check digit of UPS (`1Z…`) and
  postal (`AB123456785PT`) numbers. Numbers in tracking links count too,
  also when a click tracker or Outlook's Safe Links wraps the link, up to two
  wrappers deep; links are read, never opened.
- **Languages**: Portuguese, Spanish, English, German, French, Italian and
  Dutch. Delivery dates such as "amanhã, entre as 13:00 e as 14:00" or
  "übermorgen" are read relative to the day the e-mail was sent, and so are
  days under a label, as "Receberá o seu envio:" over "quarta-feira 30 de
  dezembro - segunda-feira 4 de janeiro".
- **Each parcel once**: e-mails about the same order or shipment are merged,
  also across mailboxes, so a parcel appears once however many e-mails you
  get. An order e-mail creates a provisional parcel that the shipping e-mail
  later completes, also when the carrier's e-mail names only the shop. A
  number that one e-mail gives as a parcel's tracking number, and another as
  an order number or a shipment reference, as a shop's e-mail may give GLS's
  number, makes them one parcel, in whatever order they arrive, when their
  carriers agree and the number is in its carrier's documented format, or,
  when no e-mail says whose number it is, in a format with a check digit.
  That join isn't marked as a guess: **Split…** in the parcel's details moves
  it apart again, and it stays apart. A number in no such format is
  suggested in **Needs review** instead. A number that only a carrier's own
  e-mail gives as the order, as GLS's "pedido", is often the shop's
  reference for the carrier: it confirms a match and never rules one out,
  unless it's written like the shop's own order numbers, with the same
  letters and digits in the same places. Once the shop's order number is
  known, the carrier's shows as a shipment reference. An order e-mail that
  fits several of the order's packages joins the one last
  heard of before it was sent, or else the first heard of after it. A
  later e-mail about the same order and items updates that order's parcel,
  and a delivery e-mail without items, or one saying the parcel went back to
  its sender, updates the order's only parcel, or, of several, the only one
  open when it was sent, but not a parcel first heard of after it. When
  Parcels reads that parcel's e-mails after the delivery, also after
  another package's, the delivery joins it marked as a guess you can undo.
  A delivery whose items several open
  packages hold, as when two packages hold the same item, counts as one
  without items. When several were open, in whatever order Parcels reads the
  e-mails, the delivery marks none of them delivered: it gets a parcel of
  its own, and Parcels suggests it for each package in **Needs review**.
  When Parcels read the delivery and the order's e-mail before the packages'
  shipping e-mails, such a delivery stays with the order e-mail's parcel
  instead, and Parcels suggests it for each. A delivery whose items fit only
  one of the order's packages joins that package in whatever order Parcels
  reads the e-mails, marked as a guess you can undo when Parcels read it
  before that package's shipping e-mail, and it never joins a package that
  holds other items: when the package that holds them isn't in Parcels, it
  stays apart. A delivery may name an item otherwise than the order did:
  shorter ("Vela" for "Vela Exemplo - Azul"), or in the local AI's words
  ("Vela azul"). When no package holds its items as named, a package fits
  it if it holds each of them by its words: all the words of the shorter
  title are among the other's, one of them of at least three letters and
  not a number. It doesn't fit when one of the delivery's items may be
  another package's: one that the order's e-mails or another of its
  packages name, and that the package doesn't hold. Nor does it when
  another package may hold the items: one of the order, or of no order and
  naming its shop, by the delivery's carrier (or by any, when the carrier
  of either isn't known), first heard of before the delivery was sent,
  whose items Parcels doesn't know or hold them by their words, and that
  was delivered or out for delivery that day, or delivered the day before,
  as a shop may tell of a delivery late in the day the next morning, or
  that was still out for delivery, and not yet archived, when the delivery
  was sent, whatever day it went out. Another package that may hold the
  items doesn't count when the package's own news had already marked it
  delivered or returned when the delivery was sent, or when the package is
  the order itself, known only from the order's e-mails. A delivery whose
  items fit none of the order's packages is suggested in **Needs review**
  with the order's only package, or, of several, the only one open when it
  was sent, unless one of its items may be another package's in that way:
  then it isn't suggested, in whatever order Parcels reads the e-mails.
  Once you put a delivery with one package, it stays there.
  Once you keep it apart from one, with **Keep apart** or by moving it to a
  new parcel, it stays apart, and Parcels suggests it for the others.
  Parcels checks its guesses about an order's delivery again at every mail
  check, so one that a later e-mail shows wrong is taken back then, and the
  package shows its own status again. Until then, a package such a guess
  made delivered shows as delivered, counts in
  `sensor.parcels_delivered_today` and fires `parcels_delivered` (see
  [Troubleshooting](#troubleshooting)). Once the guess is taken back, the
  delivery goes where the rules above put it: **Needs review** may at once
  suggest it with that same package, as for any delivery whose items fit
  none of the order's packages.
  A package shows the items its shipment's e-mails list, else its order's.
  A shop's e-mail lists them in its table of the order's items, as
  WooCommerce's "Produto Quantidade Preço", or as "T-shirt Exemplo × 1"; one
  that gives each package's number with what it holds gives each package
  its own, unless the line names another package too. Fees, discounts,
  totals, payment details, addresses and sizes ("30 × 40") aren't items,
  nor is what the shop recommends below them.
  What a parser read comes before what the local AI read, and the AI's
  reading of a carrier's own e-mail gives the items only when no other
  e-mail has any: it may take the shipper's name for an item.
  Placeholders such as "item 1" aren't items. Nor, when Parcels compares
  items, is a title that two orders with nothing in common share, as a
  shop's "buy it again" suggestion read as an item, or an item bought
  again: it doesn't tell packages apart. A package whose titles are all
  such ones counts as one without items, so a delivery that names another
  item may join it and show it delivered while it's on its way: in the
  package's **E-mails**, select **Move to a new parcel** on the delivery's
  row. As the local AI may misread
  items, its reading of a delivery with other items updates the order's
  package that the order's own news sent out for delivery, when only one fits
  and their carriers don't differ, marked as a guess. Nor do items that
  only the local AI read keep news apart from its order's only parcel
  while it's open and has no tracking number or shipment, as the AI may
  take a shop's promotions or footer for items: news that doesn't tell a
  delivery, a return or a cancellation joins it, marked as a guess. Once
  that parcel has a tracking number, they still keep news without one
  apart: it may be another package, which that number's delivery would
  show delivered too. Another delivery or
  return without a tracking number, whose items differ from those of the
  order's only open parcel, gets a parcel of its own, and Parcels asks in
  **Needs review** whether to merge the two. A late order e-mail joins its
  order's parcel even once that parcel was delivered or archived, without
  reopening it, unless the parcel holds other items. A number you type when
  adding or editing a parcel, without a carrier or with "Other", may be the
  shop's order number rather than a tracking number, as with Leroy Merlin: the
  shop's e-mails that name that order join the parcel, and adding a parcel by
  such a number, or typing it in a parcel's details, joins the order's only
  open parcel, also one with the carrier's tracking number. Such a join isn't
  marked as a guess, since you typed the number: **Split…** in the parcel's
  details moves it apart again. A shop's e-mail that gives a tracking number
  you typed as its order number is about that parcel too: it joins it, and
  the number stays its tracking number, with the carrier you typed, when the
  number is in that carrier's documented format, or, with "Other", in a
  format with a check digit. Otherwise Parcels suggests the merge in **Needs
  review**. When the order has several open parcels, even
  if you kept it apart from all but one, or you add it as private and the
  order's parcel is someone else's, it stays a parcel of its own, and Parcels
  suggests the merge in **Needs review** with each one you didn't keep it
  apart from. One left apart, such as one added before 0.1.26, joins the
  order's only open parcel later as a guess you can undo. Once an e-mail
  names the number as the order's, it's no longer the parcel's tracking
  number, even after you pick a carrier for the parcel: Parcels stops
  following it on 17TRACK, and drops 17TRACK's news about it, at the next
  refresh, and the carrier's number from the e-mails takes its place. It isn't
  followed for a parcel left apart from the order's, or split from it, either,
  though that parcel still shows it, unless you pick a carrier for it. Adding
  the order's parcel again by the order's number keeps the tracking number and
  carrier you typed for it. Until an e-mail names the number as the order's,
  picking a carrier makes it a tracking number, and a number typed with a
  carrier, or in a carrier's format, stays one. Numbers you type have 5 to 40
  letters and digits, spaces, dashes and dots aside, so type a shop's order
  "#10012" as 10012; a shorter one, such as "#1001", can't be added by its
  number. A number shorter than 8 names an order only when you give the shop
  too. An e-mail that arrives late never moves a parcel back to an earlier
  status. An order's cancellation, also one Parcels reads before the order,
  cancels its parcel while the parcel shows as ordered, or while no news says
  that it shipped: a tracking number, an Amazon shipment, or a status from
  shipped onwards from an e-mail, 17TRACK, the Parcel app or your own edit. A
  delay notice doesn't count, nor does the local AI's reading of the order's
  own e-mail when it names no carrier. After that it's taken for a partial
  cancellation, and the parcel keeps its status. A cancellation that lists
  other items than the order's parcels is about another of its packages: it
  gets a parcel of its own, shown as cancelled, and the order's parcel keeps
  its status, so it can show as late once its expected day has passed. A
  title that a longer one starts with, cut short ("…") or not, counts as that
  title when it keeps at least 12 characters, also when one e-mail lists
  both: "Vela Exemplo" and "Vela Exemplo Grande" are one item. Merges that
  rely on a guess
  (same shop, matching dates, only one candidate) are marked, and you can undo
  them. The parcel's details say so when the e-mails a guess joined list
  other items than the rest of its e-mails, as when the local AI misread
  them. A guess counts only when no other open parcel of that shop could be
  the one, late parcels and those due in the next days included, nor an
  open order of the shop that gave no days, and when the carriers named by
  the shop and the delivery agree. A delivery that names
  only its order is never guessed onto one of the order's packages, even when
  that package's carrier says it's out for delivery that day: the order's
  rules above decide. One guessed onto the shop's only parcel due that day,
  before Parcels knew of the order's packages, leaves it again at the next
  mail check once the package's e-mails list other items, or once Parcels
  knows of another package of the order on its way when the delivery was
  sent, also when the package's own e-mails don't name the order. A
  delivery made on a day before the shop's package was shipped is another
  package, and isn't suggested either, nor is one that Amazon's tracking
  says came at another time, or that it points away from because other
  packages repeat its times. News that an order came that names no package,
  as Amazon's "Delivered" for an order whose "Shipped" came late, is never
  guessed onto a package of the shop that hasn't come: it stays a parcel of
  its own, only suggested, until the carrier says the package came, and it
  joins that package by the shop and the day only when they came within
  three hours of each other. An order the shop said it shipped more than a
  day after a package was first seen moving isn't in that package: it's
  neither guessed onto it nor suggested with it.
  Parcels undoes a guess when the shop's e-mail says the order is out for
  delivery on a later day than the package came, at least six hours after
  it, and, with the [Parcel app](#parcel-app), a guess about an Amazon
  shipment that Amazon's tracking proves wrong later (see [How the day is
  counted](#how-the-day-is-counted)). Some shops tell their carrier's news
  again in their own e-mails, a while later and without the tracking number,
  while the carrier's e-mails, 17TRACK and the Parcel app name neither the
  order nor the shop, at most the agent who sent the parcel for it. Parcels
  then joins the two by their times: the shop tells that the parcel went
  out for delivery, or that it was delivered, 0 to 4 hours after the
  carrier did, on the same day. Only news with its time counts, and of the
  shop's e-mails, only the first of each status. The carrier's package
  takes the shop's parcel, marked as a guess you can undo, when the shop
  told both, about equally late (within 20 minutes of each other), the
  agent the carrier's e-mails name is tied to the shop, both have the same
  people, no other parcel could be either of them that day by its times,
  carrier and people, no other rule suggests either of them for a merge,
  and the guess shows no private parcel to someone else (see [The Parcels
  page](#the-parcels-page)). `parcels_delivered` then fires once for the
  delivery, whichever of the two Parcels reads first, unless the second
  delivery comes in an earlier mail check than one of the two
  out-for-delivery notices: until that notice comes, the two can't join,
  so each delivery is told on its own parcel, as for a pair Parcels only
  suggests. A parcel that holds a shop's own e-mails, the carrier's
  naming the agent and the tracking number ties the two: an ordinary
  order whose e-mails gave the number, a join you keep, a suggestion you
  merge, or the shop's parcel merged by hand with the carrier's package.
  A guess you haven't kept ties nothing. A tie lasts as long as that
  parcel, which Parcels deletes 90 days by default (**Delete delivered
  parcels after** in [Options](#hub-the-parcels-entry)) after its newest
  news, or after Parcels first read of it, if that's later. A tie names
  the agent, not the package: when the shop's own package isn't in
  Parcels, another package the agent sent that day takes the shop's
  parcel if its times fit. Both were delivered, so no status is wrong,
  but the parcel then shows that package's number and delivery time:
  select **Undo** in its details. Otherwise Parcels suggests
  the merge in **Needs review**, as "the shop relayed the carrier's news":
  when the shop told both about equally late, so the first parcel an agent
  sends for a shop is a suggestion, or when both parcels name the
  carrier and you haven't kept the shop's parcel apart from another parcel
  of its order, nor does another rule suggest it for one. A suggestion
  needs at least one person in common, also when either parcel is private;
  a parcel without an owner fits anyone's. Their carriers must fit: a
  carrier's brands count as one, such as CTT and CTT Expresso, and a shop's
  parcel that names no carrier fits any when it told both about equally
  late. When the shop told a status that the carrier told only at other
  times, such as more than 4 hours before, the two get nothing, not even a
  suggestion. The Parcel app's earlier events, read after the fact, keep
  only their text, so of its news only the delivery counts. 17TRACK may
  give a carrier's time an hour or two later than it was (see
  [17TRACK](#17track)): its news read before that time has no time, so it
  doesn't count, and news read after it makes the shop look that much
  quicker. A shop that told it up to 4 hours plus that difference later
  can then count, and when 17TRACK alone brings the carrier's news, a
  shop that told it within that difference doesn't. A package that only
  17TRACK or the Parcel app told of names no agent, so it's never tied to
  a shop nor joined: at most, it's suggested. A package whose carrier
  names a shop Parcels knows, from its list of shops or from that shop's
  own e-mails, or another order, is neither joined nor suggested this
  way. Nor is a shop's parcel whose order has a package with a tracking
  number or an Amazon shipment ID, heard of before the shop's news and
  still on its way 4 hours before it: the order's rules above decide
  which package that news is about. Parcels doesn't tell a shop's name
  in the carrier's e-mails from its agent's, so any name but a known
  shop's counts as an agent's. An agent tied only to other shops, as
  when it sent an ordinary order of another shop's, is never joined: its
  package is suggested only when the shop told both about equally late
  and neither parcel has a match by the rules above that day, not even one
  you undid or kept apart from it. Merging the two,
  from the suggestion or by hand, ties the agent to both shops. E-mails
  from a free-mail address, such as gmail.com, don't count as a shop's.
  Archived parcels are neither joined nor suggested,
  though one that could fit stops a join, and a parcel heard of later
  that could also fit doesn't undo the join. The joined parcel keeps the
  shop's name, and the carrier, tracking number and delivery time from
  the carrier's news; its details show the agent as "Sent by".
  Parcels with different tracking numbers are never merged. Correos
  Express's two numbers for one shipment count as one: the 16-digit one
  ("9", 14 digits and a check digit) and the 23-digit one on its label
  ("6", the same 14 digits, "0182820" and a check digit).
- **Statuses**: a parcel shows the status of its newest news, by the time of
  the event, whether an e-mail, 17TRACK or the Parcel app brought it. News
  that arrives late never moves a parcel back; newer news can. A parcel out
  for delivery or waiting at a pickup point goes back to in transit, out
  for delivery or a failed attempt when the carrier's newer news says so,
  such as "não será entregue hoje no cacifo; nova entrega amanhã". The
  carrier's news is what 17TRACK and the Parcel app read, the carrier's own
  e-mails, and those of a shop whose own service delivers the parcel, such
  as Amazon or Vinted Go, or that sends its carriers' notices itself, such
  as Leroy Merlin. Other shops' e-mails, the Shop app's included, pass on
  the carrier's news late, so they never take these steps, and change
  nothing else then: not the expected date or time window, nor the pickup
  point, its code or the last day to collect. The one exception is a delay
  notice, from anyone: it takes a parcel out for delivery back to in
  transit, with its new date. Amazon's e-mails in Europe never name Amazon
  Logistics, so while no carrier is known and none has sent news, a shop
  with its own delivery service counts as the carrier. These steps back
  never happen:
  - to ordered or shipped, such as on a shop's late order or shipping
    e-mail;
  - from delivered, except to returned to the sender, and from returned or
    cancelled;
  - from out for delivery or a pickup point on news without a date Parcels
    can read, such as 17TRACK's news without a time or some of the Parcel
    app's events (see [Parcel app](#parcel-app)), unless the same delivery
    lists it after the news that set the status, or it's from a later day.

  An e-mail's delivery doesn't count when 17TRACK or the Parcel app,
  following the e-mail's own tracking number, has the parcel at an earlier
  stage at a time more than 30 minutes after the e-mail was sent, and
  before any delivery it tells itself: such an e-mail told a hand-over to
  another carrier as a delivery. The parcel follows the tracker, and the
  carrier's own delivery is the news then. A scan timed before the e-mail,
  or without a time, is only late news. A delivery you marked, or an e-mail
  you accepted in **Needs review**, always counts.

  An e-mail's news counts from when the e-mail was sent, unless it gives an
  earlier time: a day with its time on a line that tells the news or the
  next one, as in "foi entregue ontem às 18:40", or on a line that a label
  opens, as in "Data de entrega: 26/11/2026 18:40" or "Delivered:
  yesterday at 18:40". "Yesterday" or "the day before yesterday" with a
  time counts only in the sentence or clause that tells the news, or after
  such a label: in "Tentámos entregar ontem às 18:40. O objeto … foi
  entregue hoje", 18:40 is the attempt's, and the delivery takes the
  e-mail's time. A date with its time, as in "a 26/11 às 18:40", counts
  anywhere on those lines, also in another sentence. A carrier's e-mail
  that says the parcel was delivered on an
  earlier day, without the time, puts the delivery on that day, up to 30
  days back, and its details show the day without a time. The day must be
  said with the delivery's words: right after them, as in "foi entregue a
  4 de novembro" or "was delivered yesterday", right before them, as
  German and Dutch say it, as in "wurde am Mo., 23.11. zugestellt", or,
  for "yesterday" and "the day before yesterday", opening the sentence, as
  in "Gestern wurde Ihr Paket zugestellt". A date that opens the sentence,
  as in "On 26 November, your package was delivered", a day after a label,
  as in "Entregue em: 26/11/2026" or "Bezorgd: gisteren", and one
  more than 30 days back don't count: the delivery then takes the e-mail's
  time, as one said without a day does, so a recent e-mail about an older
  delivery shows the parcel delivered on the e-mail's day. A time that a
  dash and a number follow, as in "18:40 - 1Z…", doesn't count either: the
  delivery's day then counts without its time, as in "was delivered
  yesterday at 18:40 - 1Z…", or not at all, as after a label. A carrier's
  days count on its own calendar. Its address decides first: SEUR,
  Correos Express, Nacex and
  InPost Spain count on Madrid's, GLS Italy on Rome's, and an address
  ending in .pt, .es, .fr, .be, .lu, .de, .at, .ch, .it or .nl on that
  country's, whatever language the e-mail is in: a SEUR e-mail in
  Portuguese, or one from MRW's .es address, counts on Madrid's.
  Otherwise, "today",
  "yesterday" and "the day before yesterday" count by their own language,
  and other days by the e-mail's: Lisbon's for Portuguese, Madrid's for
  Spanish, and Paris's, Berlin's, Rome's and Amsterdam's for French,
  German, Italian and Dutch. The e-mail's language is the one its
  `Content-Language` header names, when it has one, or else the one Parcels
  guesses from its subject and text, footers included. Other days, as in an
  English e-mail from an address of no such country, and every time of
  day, as in "às 18:40", count in Home Assistant's time zone. 17TRACK's
  news without a time goes on the day Parcels first read it, so it's from
  a later day only when Parcels read it on a later day than the news that
  set the status. So does its news timed after the moment Parcels read it,
  since 17TRACK may give a carrier's local time as if it were UTC.

  The expected date is the carrier's, or the one you typed, as soon as it
  comes. A shop's estimate fills in only when there's none, when the one
  there is a shop's too, or once it has passed, and never while the parcel
  is at a pickup point. Passed means by today: a shop's later estimate that
  came before the carrier's date passed takes over the day after it, unless
  it came while the parcel was out for delivery or the parcel still is. News
  that expects the parcel on the day it's already expected, without a time
  window, keeps the window it has. "Out for delivery" means that day, even
  without a date; a shop's, on one of the days the carrier expects, keeps
  the carrier's time window. A delay notice's new date counts, from anyone,
  unless the parcel is at a pickup point. The day of a hand-over to a
  partner, a depot or a country isn't an expected date: after "delivered to
  the GLS depot in Lisbon today at 14:32", the parcel stays in transit, with
  no Live Activity, until news gives it a date. A day the same e-mail
  expects it on still counts, as in "Expected delivery: 14 December" or
  "CTT will deliver it on Monday".

  When newer news takes a parcel from its pickup point to in transit or out
  for delivery, also after a failed attempt or a problem there, its pickup
  point, pickup code and last day to collect no longer show, so the code
  can't read as a delivery PIN, and neither do those you typed in the
  parcel's details while Parcels showed it there, though the news that it
  left was sent before you typed them. The days to collect it stop being its
  expected date too, unless the news gives a date. Only news about what
  happened since can give new ones: at a new pickup point, the code comes
  from the news that named the point or said the parcel was there, or later
  news, never from the point before. Nor does the PIN of a missed delivery
  show as the code of the pickup point the parcel then goes to. A code you
  typed while the parcel was out for delivery stays its delivery PIN, and
  doesn't show at a pickup point, though the news that it went there was
  sent before you typed it. One you typed before the parcel got to its
  pickup point shows there, unless the news that it got there gives one.
  Back at the point it left, without having gone out for delivery, they
  show again, the last day to collect included, and its days to collect
  from before are its expected date again, unless news gave it a date
  since it left or you had cleared it. At a new pickup point, they aren't.
  A carrier's e-mail saying it's there again dates it instead, as any
  e-mail saying a parcel is ready to collect does: from the e-mail's day
  to the last day to collect it names, or just that day. Without days from
  before, news from 17TRACK, or from the Parcel app without an expected
  date, gives none, so the Parcels page lists the parcel under
  **No date yet** as well as in the week, from the day it got back.
- **Parcels without a tracking number**: when a carrier delivers another
  parcel from the same shop around the expected day, and no e-mail says
  otherwise, the parcel is marked as probably delivered, unless that delivery
  belongs to another order or another carrier. You can undo that. It waits
  until the day after the expected day has ended, as an order a day late
  is still on its way, and news of the parcel since that delivery keeps it
  on its way. One with no news a week after its expected day is archived.
- **Shipped without a tracking number**: some shops show the number only
  on their order page, once you're signed in. Parcels never signs in to
  shops: it keeps the e-mail's link to that page, reminds the parcel's
  owners on their phones, and takes the number you reply with or add on the
  Parcels page (see
  [Shipped without a tracking number](#shipped-without-a-tracking-number)).
- **Parcels that went quiet**: carriers' e-mails, 17TRACK and the Parcel app
  miss some deliveries. A parcel with a tracking number that's on its way,
  with no news from e-mails, 17TRACK or the Parcel app for three weeks,
  counted from its last expected day when that's later, is marked as
  probably delivered, on its last expected day or the day of its last news,
  whichever is later. You can undo that or keep it, and news about the
  parcel takes it back.
- **Shipments of several packages**: packages sent together that arrive on the
  same day share one box, which says how many packages it holds. The details
  list every package with its tracking number. Packages that arrive on
  different days get a box each. Each package of an Amazon shipment is a
  parcel of its own: Amazon's e-mails tell them apart by their tracking
  numbers, or by the package's number in their **Track package** link, and
  the delivery of one doesn't deliver the others, except by the rule below.
  Parcels takes packages as sent together when they have the same carrier,
  tracking numbers close together, and first e-mails within two days of each
  other about the same order or from the same shop. Carriers often e-mail
  about only one package of a shipment, and some packages, such as GLS's in
  Portugal, can't be followed on 17TRACK without a postcode. So once one
  package is delivered, the others of its shipment that were expected that
  day or earlier, still show as on their way and have had no news since are
  marked as probably delivered, at the same time, when they had no news of
  their own since they shipped. One whose carrier told more, on any day, by
  e-mail or in its tracking, isn't until the day after its last expected
  day, or the shop's when that's later, has passed: its carrier will tell
  its delivery too. Only a delivery that everyone who can see a package can
  also see counts. You can undo that, and later news about a package takes
  it back.
- **Shop and carrier apart**: shops such as Amazon often hand their parcels to
  a local carrier. A carrier's e-mail joins the shop's parcel when they share a
  tracking number or an order number, and the details then show the shop and
  who delivers it ("Delivered by"). A small shop's e-mails often give neither
  a tracking number nor days, while the carrier's e-mails name the shop. The
  shop's only order on its way then joins the only package whose carrier
  names the shop, as a guess you can undo, when the times fit: the shop said
  it shipped no later than a day after the package was first seen moving,
  and that was no later than three days after the shop said so. Otherwise
  Parcels asks in **Needs review**, once it has known the package for a day,
  or once the package is out for delivery or came, which of the shop's
  orders it holds: those that shipped up to two weeks before it moved, else
  those only placed. An order only placed is never joined by itself, and
  Amazon's orders keep their own rules. An order placed after the package was
  first seen moving isn't in it. When another of the shop's orders that could
  be in the package turns up later, as when its e-mail is read late, Parcels
  takes such a guess back and asks: the package keeps its place, and the order
  gets its own status back, quietly. The guess stays when the shop says the
  order came with the package, or closed the package, as Zara's "delivered"
  can (see **Zara** below), when you marked the parcel delivered since it was
  matched, or when you keep the other order apart from it. **Undo** of such a
  guess gives the order back with the shop's later e-mails that name only
  it, its "delivered" too.
  Joined in the mail check that brought the package, the package isn't told as
  a new parcel: automations hear of the order's new status. Until an e-mail
  names the carrier, or the tracking number's format gives it away, the parcel
  says "Carrier not known yet". Amazon is the carrier (Amazon Logistics) only
  with one of its numbers (`TBA` and 12 digits) or an e-mail naming Amazon
  Logistics: Amazon's own e-mails name Amazon whoever delivers, and so do the
  Parcel app's codes for Amazon's stores. With the [Parcel app](#parcel-app),
  an Amazon shipment also joins the carrier's package that carried it, by the
  times in Amazon's tracking (see
  [How the day is counted](#how-the-day-is-counted)).
- **Paack**: Paack's order IDs, nine letters and digits, `_` and the package
  number (such as `Ab3Cd4Ef5_1`), are kept as written, capitals included.
  The part before `_` is Paack's shipment reference, which the details show
  as **Shipment reference**. Some of Paack's e-mails give only that part, as
  their order number; it's never taken for the shop's order number. Such an
  e-mail joins the parcel with that reference. When several parcels have
  it, Parcels guesses only if one of them is still open, and otherwise
  suggests merges in **Needs review**. A Paack e-mail joins Amazon's parcel
  when both give the same label barcode (`5340` and 14 digits), which Amazon
  shows as its tracking ID; Paack's order ID isn't Amazon's shipment ID.
  Otherwise the usual guesses apply. Parcels reads Paack's notices, delivery
  included, in Portuguese, Spanish, French, Italian and English, and takes
  the shop from them ("Order from", "Pedido de"). Paack's tracking page asks
  for the order ID and your postcode, so the carrier link opens its search
  page. Parcels never keeps the postcode, e-mail address or phone number in
  Paack's links, and doesn't add Paack's numbers to [17TRACK](#17track),
  which can't follow them without the postcode. Paack's newer notices
  ("Recebemos os detalhes do seu pedido da …", "Seu pedido … chegará nos
  próximos dias", "O seu pedido … está a caminho. Será entregue hoje.") are
  read as shipped, shipped and out for delivery, with the shop they name.
  The number under **NUM. DO PEDIDO** is what Paack's tracking page asks
  for: the shop's reference for Paack, or the shop's own order number. With
  8 to 24 letters and digits, it's the parcel's tracking number, so the
  shop's order with that number is the same parcel; Paack's shipment
  reference alone stays the reference. The PaackGo points these notices
  offer to choose from are never the parcel's pickup point, and their
  request to check your address isn't a failed delivery.
- **Leroy Merlin**: Leroy Merlin Portugal's e-mails about orders and
  marketplace shipments give the status in the subject, the order number,
  the items and Leroy Merlin's shipment number ("Envio n.º"). That number is
  the shop's shipment reference, and the tracking number too when it fits
  the format of the carrier the e-mail names, in its sender name (such as
  "GLS PT Informa"), its text or a link. A marketplace seller shows as
  **Sold by**. The survey Leroy Merlin sends after a shipment never creates
  a parcel: it marks the parcel with that shipment number delivered, after
  its last news and no later than the survey. Leroy Merlin's newsletters
  come from mailing.leroymerlin.pt, which also sends news about orders,
  such as "A encomenda … foi expedida do nosso armazém": an e-mail from
  there counts as a newsletter, and is ignored, only when it has no status
  and names no order or shipment.
- **Zara**: Zara's own e-mails about an order are added by themselves when
  the subject and the e-mail's first line both say one of its usual steps:
  received, pending payment or bought (an order, never cancelled), sent
  (shipped), on its way (in transit) or delivered. The order number must be
  on the next line, and a delivery needs the home as its delivery method
  ("Envio normal ao domicílio", "Standard home delivery"), with no store or
  pickup point named in it, the subject or the first line: delivered to a
  store or a pickup point isn't the parcel coming home. Portuguese and
  English go by Zara's own words, the other languages by the words Parcels
  knows for all shops, never for part of an order or a return. Zara's
  e-mails name no items, carrier or tracking number, so the local AI isn't
  asked to fill those in. Anything else goes to the local AI or waits in
  **Needs review**, as before: part of an order, a cancellation, an
  exchange, a pickup, a delay, and new wording. A return is yours, even one
  that "was delivered", and waits in **Needs review**; a refund does
  nothing. Adverts, carts, codes and account e-mails do nothing. Zara's
  "delivered" comes minutes after the doorbell, so it closes the order's
  package by itself when that's the order's only package with a tracking
  number, nothing else of the order is open, the package went out for
  delivery that day, before Zara's e-mail, and the order wasn't split, as
  far as Parcels knew then: Zara had said it shipped once, and no other
  package naming Zara had come or was out for delivery that day. Otherwise
  it waits in **Needs review**, as a shop's "delivered" naming no package
  does, and leaves by itself when the carrier says the package came, or when
  these hold later, as when the carrier's "out for delivery" is read after
  it. When later news doesn't fit, such as the carrier's "attempted" or
  "ready for pickup", its "out for delivery" the next day, or Zara's second
  "sent" read late, the package opens again, and its carrier says when it
  comes. If it hasn't arrived, select **Undo** in its details. The carrier's
  own "delivered", read later, gives its time.
- **Returns**: an item you send back to a shop becomes a return of its own,
  apart from the parcel it came in, which keeps its delivery day. The return
  shows on its pickup day, in its own color and with an outgoing-parcel icon.
  The pickup day is the date in the shop's e-mail, or the working day after the
  e-mail when the e-mail says so, such as "Pickup date: next working day", in
  any of the seven languages. When an Amazon return e-mail gives no day, the
  pickup goes on the working day after the e-mail, when Amazon's carrier usually
  comes; other returns without a day show on their first e-mail's day. Working
  days are Monday to Friday, without the public holidays of Home Assistant's
  country when the `holidays` package, which Home Assistant's Workday and
  Holiday integrations use, is available. Without it, Parcels knows
  Portugal's national holidays itself, and other countries count Monday to
  Friday. On its pickup day, a return gets a
  Live Activity on iPhones, a notification on iPads and Android phones and a
  line in the persistent notification, like a delivery, and anyone who can see
  it can mark it picked up (see [Return pickups](#return-pickups)). A return is
  done once someone marks it picked up, its day has passed or the shop says it
  has the items. If the parcel the items came in still shows as on its way, it's
  marked as probably delivered, and you can undo that. A parcel that the carrier
  takes back to the shop undelivered isn't a return: it shows as "Returned to
  sender".
- **Refunds**: refund e-mails from shops, in any of the seven languages, are
  ignored: those whose subject is about a refund or that say a refund was
  made, and those whose text opens with a refund and that are read as a
  return or, with confidence, as not about a parcel. They never create or
  change a parcel or a return, and never appear in **Needs review** or
  **Filtered**; the hub's diagnostics only count them. Carriers' e-mails, and
  e-mails read as about an order, a shipment, a delivery or a cancellation,
  are read as usual.
- **Pickups, missed deliveries and where it was left**: from shipping
  e-mails, 17TRACK and the Parcel app, in the seven languages, Parcels reads
  the last day to collect a parcel from its pickup point, the day of the next
  attempt after a missed delivery and where a delivered parcel was left: with
  a neighbour, in the mailbox, at the door, at reception, in the garage or in
  a locker. A line saying who took the parcel, such as "Received by:
  reception", counts when it names one of these; a person's name gives
  nothing. Only these categories are kept, never names, house numbers or
  photos. From e-mails, it also reads the pickup point a carrier took a
  missed parcel to. These show in the parcel's details, its Live Activity
  and notifications, and the persistent notification. Without a day in the
  carrier's e-mail, the page shows the carrier's typical last day, marked
  as such, and the phones are reminded the evening before and on the last
  day (see [Pickups](#pickups)).
- **Delivery PINs**: delivery PINs, one-time codes and pickup codes found in
  e-mails are shown on the parcel's box until it's delivered, and in its
  details. A pickup point's code shows only while the parcel is there. An
  option shows them in iPhones' Live Activities too (see
  [Privacy and safety](#privacy-and-safety)).
- **Customs**: when a notice from CTT, CTT Expresso, DHL, UPS, FedEx or DPD
  says customs hold a parcel until something is paid, the parcel says "Pay
  customs", with the amount and the last day to pay when the notice gives
  them, on the Parcels page, in its Live Activity and notifications and in
  the persistent notification. **Pay customs** opens the carrier's own
  payment page where Parcels knows it, and the phones are reminded 2 days
  before the last day. A receipt for its charges, or a notice that nothing
  is due from you, asks for nothing (see
  [Customs and import fees](#customs-and-import-fees)).
- **A Parcels page** with a Monday-to-Sunday calendar of your deliveries and
  return pickups, the parcels that don't have a date yet, and the e-mails
  Parcels wasn't sure about, and a small **Today** card for any dashboard.
  A parcel's details also show its pickup code large for the counter, share
  it, open its e-mails in your mailbox, and give you a message for the shop
  when a parcel shown delivered didn't arrive (see
  [Pickup points, sharing and e-mails](#pickup-points-sharing-and-e-mails)).
- **Assist** answers "What's arriving today?", "Any parcels tomorrow?" or
  "Is my parcel out for delivery?" in the seven languages, with the parcels
  the person asking may see (see [Assist](#assist)).
- **Your phone's calendar**: a private link that Apple Calendar, Google
  Calendar or Outlook subscribe to, for your deliveries next to your
  appointments (see [Calendar on your phone](#calendar-on-your-phone)).
- **Automations and speakers**: Parcels' own triggers and conditions in the
  automation editor, such as **Parcel out for delivery** or **Parcel waiting
  for pickup**, and blueprints that say the morning's deliveries on
  your speakers, announce a delivery, or remind you of a pickup as you leave
  home (see [Automations](#automations) and [Blueprints](#blueprints)).
- **Community parcel cards**, such as HA Parcel Card, can show Parcels'
  parcels through four sensors you turn on (see
  [Community parcel cards](#community-parcel-cards)).
- **On delivery day**, and on a return's pickup day: Live Activities on
  iPhones, a notification on iPads and Android phones, and a persistent
  notification in Home Assistant.
- **At the door**, if you choose: a doorbell's ring, a mailbox sensor or a
  camera's package detection near a delivery is noted on the parcel's
  timeline, and for a parcel without carrier tracking the phones ask
  whether it arrived. When a parcel is coming and nobody's home, the phones
  say so (see [At the door](#at-the-door) and [Nobody home](#nobody-home)).
- **Optional integrations**, all three off until you set them up:
  - [17TRACK](#17track), through Home Assistant's 17TRACK integration: the
    carrier's status between e-mails, such as in transit, out for delivery or
    delivered. It adds no delivery dates.
  - The [Parcel app](#parcel-app), with a Premium account: the status, events
    and expected dates of the deliveries in your Parcel list. Deliveries that
    are only in Parcel show in Parcels too, and Parcels adds its new parcels
    to your Parcel list.
  - A [local AI](#local-ai) model on your Home Assistant host: it reads the
    e-mails no parser understands and fills in what a parser missed.

## Privacy and safety

- **Read-only access.** Outlook.com: the Microsoft Graph permissions
  `Mail.Read` and `User.Read` (plus `offline_access` to stay signed in).
  Gmail: `gmail.readonly`. Parcels can't send, change or delete e-mail.
- **Your own app.** You register the OAuth app in your own Microsoft or Google
  account, so no third party holds a token for your mailbox. Home Assistant
  stores the tokens in its configuration.
- **E-mails aren't kept.** Parcels downloads the e-mails of the shops and
  carriers it knows or you trust, and other e-mails that look like shipping
  e-mails, reads them in memory and keeps only what it found, such as the
  shop, carrier, tracking and order numbers, items, dates, status and where
  a parcel was left. For each e-mail it keeps a hash of its ID, the ID your
  mailbox gives it, the sender's domain, when it arrived and what Parcels did
  with it, to recognize the e-mails it has read and to download one again
  when needed, for 120 days. A mailbox can list an old e-mail again, for
  example when it's marked read: one that arrived no later than the newest
  e-mail Parcels has forgotten is skipped, so a deleted parcel doesn't come
  back. E-mails in **Needs review** and **Filtered** also keep their
  sender's address and subject until they leave the list; those removed from
  a parcel keep only the sender's domain. E-mail bodies are never stored or
  logged.
- **No remote content.** Images, tracking pixels and links in e-mails are
  never loaded. Links to a carrier's or a shop's pages are built from
  patterns on their own sites, from the numbers Parcels keeps, and go only to
  their own addresses (see
  [Links to the carrier and the shop](#links-to-the-carrier-and-the-shop)).
- **A shop's order page.** Besides Amazon's own **Track package** links, kept
  without their tracking parameters, Parcels keeps one kind of link from
  e-mails: when a shop ships without a tracking number (see [Shipped without a
  tracking number](#shipped-without-a-tracking-number)), its parcel keeps the
  e-mail's link to the shop's order page, picked by its text, such as "Track"
  or "View order", before a general "My orders", and never one to feedback,
  loyalty points, receipts, e-mail preferences or unsubscribing. Only https
  links are kept or shown, without Microsoft's Safe Links (Outlook's, or its
  US government cloud's) or Amazon SES's click tracking around them, so
  opening one skips those; other click trackers stay. Parcels never opens the
  link or signs in to the shop. Only the parcel's owners see it, or
  administrators when it has none: on the Parcels page, and in the reminder on
  their phones, which travels like the other notifications, through the
  companion apps' push relay. It's never logged, nor in diagnostics, entities
  or events. It goes once the parcel has a tracking number, news from a
  carrier, 17TRACK or the Parcel app joins it, its status moves on from
  shipped or in transit, or it's archived. A shop's signed e-mail that waits
  in **Needs review** keeps its link until you accept or dismiss it. A number
  you type into the reminder reaches Home Assistant as the companion app's
  `mobile_app_notification_action` event, which the recorder keeps.
- **Customs payment links.** Parcels links to a payment page only for a
  customs hold, and only to CTT's clearance portal, always the same address
  (`https://p1.appserver.ctt.pt/ProcessoAduaneiro/`), or to the page that a
  DHL or FedEx customs notice links on the host the carrier documents for
  its payments: `del.dhl.com` or `www.fedex.com`. A notice counts only when
  its DKIM or DMARC passes for the carrier's own domain, so a look-alike
  address, such as those CTT warns of, never makes a customs hold or a
  link. Other carriers' holds say to pay through their official site or
  app. GLS never asks for payment online: an e-mail from GLS asking for
  payment waits in **Needs review**, saying it may be a scam, without an
  amount or a link, and the local AI isn't asked about it. What's due
  comes only from the carriers' e-mails, never from the local AI or a
  suggestion you accept. Parcels never opens the link. Only the people who
  may see the parcel see it, on the Parcels page. DHL's and FedEx's pages
  carry their notice's own token, which may open the duty invoice or
  change the delivery: it's stored with the parcel in Home Assistant, for
  its details, and never sent to the phones or anywhere else, such as the
  logs, the diagnostics, the calendar feed, Assist, the AI tool or
  `parcels.get_deliveries`. Their **Pay customs** button on the phones
  opens the parcel's details. CTT's portal, the same for everyone, is the
  button's own link.
- **Opening an e-mail.** **Open the e-mail**, on a row of a parcel's
  **E-mails**, links to the message in Gmail or Outlook.com on the web: the
  link holds the mailbox's address and the message's ID in it, never the
  e-mail's text, which Parcels still doesn't keep. It shows only to the
  mailbox's owner, or to administrators when the mailbox has none, on a
  parcel they may see. It's never logged, nor in diagnostics, entities or
  events.
- **Maps.** A pickup point's **Map** link searches Google Maps for the
  point's name and address as the carrier's e-mail gave them, and only when
  they hold an address: a postcode, or a street with a number. Parcels
  doesn't contact Google; your browser does when you open the link.
- **Sharing.** **Share** and **Not received?** build their text in your
  browser, from what the page shows you. **Share** hands it to your
  device's share sheet, or copies it; **Not received?** only copies it.
  Parcels sends nothing.
- **Buttons on notifications.** A button that changes something carries an
  opaque token, valid for a day, that only its user may use, on any of their
  phones; nothing in it names the parcel. A tap reaches Home Assistant as
  the companion app's `mobile_app_notification_action` event, which the
  recorder keeps, with that token only. **Open tracking**, **Manage
  delivery**, **Track live** and **Open order** carry their page's link,
  with the tracking number, the order number or Amazon's shipment number in
  it, through Apple's or Google's push service and the companion apps' push
  relay, like the rest of the notification. No button carries a delivery
  PIN or code. See [Buttons on notifications](#buttons-on-notifications).
- **The door and who's home.** Of a ring, a sensor or a camera's package,
  Parcels keeps only the time and the kind, with the parcels it may be:
  no picture, no entity name, nothing about the device. It keeps no
  location, and nothing it stores depends on whether anyone is home: it
  reads the persons' states when it needs them, asks the doorbell's
  questions and keeps them the same either way, and keeps the nobody-home
  and ring alerts it sent, and their buttons, in memory only. The
  diagnostics count the doors and people chosen, never which. Home
  Assistant's recorder keeps the notifications sent, as for every
  notification, and the persons' states. See [At the door](#at-the-door)
  and [Nobody home](#nobody-home).
- **Verified senders.** Parcels checks the `Authentication-Results` header
  that Microsoft or Google adds: an e-mail counts as coming from Amazon, a
  carrier or a shop only when DKIM or DMARC passes for that sender's domain.
  Gmail's header must be the topmost one. An Outlook.com e-mail must carry
  exactly one, since Microsoft renames those that arrive with the e-mail; one
  with more waits for review, because a sender could have written the others.
  E-mails from other senders never create a parcel on their own; they wait for
  your review on the Parcels page, where you can trust or ignore the sender.
  An e-mail that Apple's Hide My Email forwarded comes from an address such
  as `sales_at_example_com_…@icloud.com`: Parcels goes by the sender behind
  it, `sales@example.com`, for what it reads, the senders it knows, those you
  trust or ignore, and who told about a parcel. It counts as authenticated
  when DKIM or DMARC passes for Apple's relay, which only Apple's servers
  send from. Apple checks SPF and DKIM of the mail it receives and applies
  the sender's DMARC policy, so the e-mail counts as the sender's own, and
  one from Shopify's domains as signed by Shopify. Without that pass, it
  isn't verified. Only Apple's own From header counts: one From line, with
  one address, the relay's, and no other `@` in it, in its name or a
  comment, encoded or not. Any other is read as the iCloud address it is,
  since an iCloud user could write it, and a `+` behind the relay counts
  only in a Shopify store's own `store+…` address. Behind the relay, Parcels
  relies on Apple's checks: a sender whose DMARC policy is `none`, as some
  carriers' are, asks Apple to deliver even an e-mail that fails them.
- **Local AI only.** The AI fallback is off by default. Parcels only accepts an
  AI task of the Ollama integration whose model runs on the Home Assistant
  host, and refuses cloud models and remote hosts.
- **Lock screen.** Live Activities and notifications show the shop, carrier,
  status and time window, a pickup point's name and the last day to collect,
  the next attempt after a missed one, and where a delivered parcel was left
  (only "with a neighbour", "in the mailbox" and the like), never item names
  or delivery PINs unless you turn those options on. A code that a carrier
  wrote right after the pickup point's name isn't part of the name. With item names on, a
  parcel without items shows its name in the Parcel app instead. A reminder
  to add a tracking number shows the shop and the order number. A customs
  hold shows what's due and by when, as "Pay customs by Mon 7 Dec · €6.75",
  and a reminder to collect a parcel the point's name and the last day.
  A parcel marked private, like a return of its items, notifies only its
  owner and is only counted in the shared persistent notification. The link
  that opens a parcel or a return from them carries only its ID in Parcels.
- **Delivery PINs** are shown on the Parcels page, to the people who can see
  the parcel: on its box until it's delivered, returned or cancelled, in its
  details, large with **Show the code**, and to administrators in the
  e-mails waiting for review. **Share** adds it only when you tick **Include
  the PIN or pickup code**, which starts unticked each time. They
  never appear in entity states or attributes, the recorder, events,
  Parcels' own logs, diagnostics, the persistent notification or the
  notifications of iPads and Android phones, and reach iPhones only with the
  option below. The one exception is a code you pass to the `parcels.update`
  action: Home Assistant fires every action call with its data as a
  `call_service` event, which the recorder keeps. A code you type in
  **Needs review** on the Parcels page goes over Parcels' own websocket
  commands, which aren't recorded. Parcels hides a PIN once its parcel is
  delivered, returned or cancelled, and deletes it at the nightly cleanup
  or when the parcel is archived. It hides a pickup code once the parcel
  leaves its pickup point.
  A delivery that Parcels only inferred keeps its PIN in the details until
  the parcel is archived, in case it hasn't arrived.
- **Delivery PINs on the lock screen** are off by default. With **Show
  delivery PINs on the lock screen** on, the Live Activities of the iPhones
  that may show a parcel (only its owner's when it's private) show its PIN
  or pickup code while it's out for delivery or ready for pickup. **Anyone
  who can see the iPhone can then read the PIN**, without unlocking it.
  - Where it shows: on the second line of the activity's text, on the lock
    screen and in Notification Center, and in StandBy once you tap the
    activity. The one-line views leave it out: the Dynamic Island, a paired
    Apple Watch's Smart Stack, CarPlay, and the menu bar of a Mac using
    iPhone Mirroring.
  - How it travels: an activity always starts without the PIN, and the PIN
    follows in a silent update, so no alert carries it. Parcels sends that
    update straight to the companion app's notify service rather than
    through a service call, whose `call_service` event the recorder would
    keep. Like every Live Activity update, it goes over Home Assistant's
    local push connection when the app holds one open, and otherwise through
    the companion apps' push relay (mobile-apps.home-assistant.io), Firebase
    Cloud Messaging and Apple's push service (APNs).
  - Where else it can appear: in the companion app's notification history
    on the iPhone, for updates that came over the local push connection; in
    the relay's logs when a push fails; and in Home Assistant's log while
    debug logging is on for its websocket API.
  - If you dismiss an activity just as a PIN update reaches it, the app may
    start it again with the PIN. Started through the relay, it then plays
    its start alert, and a paired Apple Watch shows the alert with the PIN.
- **Assist** answers with the parcels the person asking may see, counts
  private parcels without naming them, since others may hear the answer,
  and never says item names, tracking numbers or PINs. A voice satellite
  doesn't mention parcels private to someone. Its AI tool gives an AI agent,
  which may run on a cloud service, what the lock screen shows: no tracking
  numbers, and item names only with **Show item names on the lock screen
  and in calendars**. See [Assist](#assist).
- **Calendar links** work without signing in, as calendar apps can't sign
  in: anyone with yours can read your deliveries, and Google, Outlook and
  iCloud keep what they fetch. Each user has their own link, 43 random
  characters (256 bits) long, and **New link** or **Stop sharing** ends it
  at once. The calendar shows what the lock screen shows, never tracking
  numbers or PINs, and someone else's private parcels aren't in it. See
  [Calendar on your phone](#calendar-on-your-phone).
- **17TRACK** gets tracking numbers only, under a generic name, never item
  names, shops or the numbers of private parcels.
- **The Parcel app** is off until you enter an API key. Parcels then contacts
  api.parcel.app itself and sends the key only there. It reads the deliveries
  in your Parcel list and keeps their tracking number, carrier, name, status,
  events (their text and place), expected dates and, for Amazon's orders,
  the shipment ID, never the postcode or e-mail address Parcel may hold for
  a delivery. It adds parcels with their
  tracking number, Parcel's code for the carrier, the shop's name (or
  "Parcels") and Home Assistant's language, plus the postcode you entered,
  only for carriers that require one. It never sends item names, e-mails or
  private parcels, and sends only the Parcel app user's parcels unless **Add
  everyone's parcels** is on. The key and the postcode are kept in Home
  Assistant's configuration, like the mailbox tokens, are never logged, and
  are redacted in diagnostics.
- **Who a parcel is for.** Parcels reads the recipient's name in memory, while
  it reads an e-mail, and keeps only the person it matched, never the name or
  the address; the diagnostics only count. See
  [Who a parcel is for](#who-a-parcel-is-for).
- **Tests and samples of e-mails.** **Test this e-mail** and its samples are
  for administrators, made in memory and never stored. A sample is a made-up
  e-mail to review before you share it, not an anonymous one. See
  [Test an e-mail](#test-an-e-mail).
- **Translations.** With **Translate tracking events**, the news 17TRACK and
  the Parcel app give goes to the local AI task, without its numbers, codes
  and links; the translations are stored, never logged. See
  [Translated tracking events](#translated-tracking-events).
- **Revoking access.** Delete the mailbox entry in Home Assistant, then remove
  the app in your
  [Microsoft account](https://account.live.com/consent/Manage) or
  [Google account](https://myaccount.google.com/connections). Deleting the
  client secret or the app registration also ends access for every mailbox
  that uses it.

Turn on multi-factor authentication for Home Assistant administrators.
Backups include the mailbox tokens: keep them encrypted, and store the backup
encryption key somewhere safe.

## Requirements

- Home Assistant 2026.11 or later.
- An Outlook.com, Hotmail or Live mailbox, or a Gmail mailbox. Work and school
  Microsoft 365 accounts aren't supported.
- For Live Activities: an iPhone with iOS 17.2 or later and the Home Assistant
  companion app, and remote access to Home Assistant (Home Assistant Cloud or
  your own): the app and Home Assistant exchange the tokens that start and
  update activities, also when you're away from home.
- For the local AI: Home Assistant OS, which runs the Ollama app.
- For 17TRACK: a free [17track.net](https://www.17track.net/) account whose
  password has 16 characters or fewer, and Home Assistant's 17TRACK
  integration.
- For the Parcel app: a [Parcel](https://parcelapp.net/) Premium account.

## Install

Parcels isn't in the Marketplace catalog, so you add it from its link:

1. In Home Assistant, go to **Settings > Marketplace** and select **Add from
   link** in the upper-right corner. If you haven't connected GitHub yet, the
   Marketplace asks you to; custom repositories need that connection.
2. Under **GitHub link**, enter `fratei/ha-parcels` and select **Add**. If it
   asks for the type, choose **Integration**.
3. Open **Parcels** in the list and select **Install**. If Home Assistant asks
   you to restart, in a repair under **Settings > System > Repairs**, restart
   it.

## Set up

### 1. Register an app with Microsoft (Outlook.com)

Registering an app needs a Microsoft Entra directory. If you only have a
personal account, sign up for Azure with it, which creates one; app
registrations cost nothing.

1. Open
   [App registrations](https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade)
   in the Azure portal and select **New registration**.
2. Name it, for example "Parcels", and under **Supported account types**
   choose **Personal Microsoft accounts only**.
3. Under **Redirect URI**, choose **Web** and enter
   `https://my.home-assistant.io/redirect/oauth`.
4. In **Certificates & secrets**, create a client secret and copy its
   **Value**. A secret lasts at most 24 months: set a reminder to replace it.
5. In **API permissions**, add the delegated **Microsoft Graph** permissions
   `Mail.Read`, `User.Read` and `offline_access`.
6. Copy the **Application (client) ID** from the **Overview**.

### 2. Register an app with Google (Gmail)

1. In the [Google Cloud console](https://console.cloud.google.com/), create a
   project and enable the
   [Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com).
2. Set up the **Google Auth Platform** (the OAuth consent screen) with the
   audience **External**, and under **Data Access** add the scope
   `https://www.googleapis.com/auth/gmail.readonly`.
3. Google requires an application home page and a privacy policy link before
   you can publish. Under **Branding**, use the values from Home Assistant's
   own [Nest instructions](https://www.home-assistant.io/integrations/nest/)
   and select **Save**:
   - Under **App domain**, enter `https://www.home-assistant.io` as the
     **Application home page** and `https://www.home-assistant.io/privacy` as
     the **Application privacy policy link**.
   - Under **Authorized domains**, add `home-assistant.io`. This also covers
     `www.home-assistant.io` and the redirect URI on `my.home-assistant.io`.
   - Leave the **Application terms of service link** and the **App logo**
     empty, to avoid triggering Google's verification.
4. Under **Clients**, create an OAuth client of type **Web application** with
   the authorized redirect URI `https://my.home-assistant.io/redirect/oauth`,
   and copy its client ID and secret.
5. Publish the app, or Google signs Parcels out every 7 days: under
   **Audience**, select **Publish app**. Google notes that the app needs
   verification; select **Confirm** without submitting it for verification,
   and don't select **Verify branding** either. Your own use needs neither.
   The status changes to **In production**. When you sign in, Google says it
   hasn't verified the app; select **Advanced** and continue.

If Google reports a problem:

- **Branding shows "Issues found from the previous verification attempt".**
  The list under **View issues**, such as "The website of the home page URL is
  not registered to you", comes from Google's optional brand verification.
  That check can't pass with `home-assistant.io`, and personal use doesn't
  need it. As
  [Google's Branding help](https://support.google.com/cloud/answer/15549049)
  says, "Without verification, only your application domain will be visible
  to users." Never select **Verify branding**, **Request re-verification** or
  **Request additional review**. If a verification is in progress, select
  **Cancel** first: Google blocks Branding changes while it runs. The "not
  registered to you" item may stay listed; it's harmless.
- **The Verification Center says the app needs verification.** That's because
  of the `gmail.readonly` scope. An app for personal use, with fewer than 100
  users, may stay unverified, as
  [Google explains](https://support.google.com/cloud/answer/13464323).
- **Sign-in stops at "Access blocked … Error 403: access_denied".** Check
  that **Audience** says **In production**. While the app is in **Testing**,
  only the accounts listed under **Test users** can sign in.

### 3. Add the application credentials

Go to **Settings > Devices & services**, open the ⋮ menu, choose
**Application credentials** and add the credentials for **Parcels**: one for
Microsoft and one for Google, as needed. Parcels tells them apart by the
client ID: a GUID is Microsoft, an ID ending in `.apps.googleusercontent.com`
is Google.

### 4. Add Parcels

Go to **Settings > Devices & services > Add integration > Parcels**. The first
time, this creates the hub entry, **Parcels**, which holds your parcels,
notifications and options.

### 5. Add your mailboxes

Add **Parcels** again for each mailbox: pick the credentials of its provider
and sign in. Each mailbox becomes an entry named after its address. Each
person can sign in to their own mailbox. The first sync
reads the last 30 days of e-mail; after that Parcels checks every 5 minutes.
In each mailbox's options, set its **Owner** (see [Options](#options)). You
can also set or change it later: the e-mails the mailbox already read move to
the new owner, with their parcels.

When a sign-in expires or is revoked, Home Assistant asks you to sign in again
with the same account. An e-mail that can't be downloaded or read doesn't
hold up the newer ones. Parcels tries it again after 5 and 15 minutes, 1, 4
and 12 hours, 1 day and 2 days; the `parcels.refresh` action tries it at once,
and that try doesn't count. After 8 tries, almost four days, Parcels gives up
on it, and **Needs review** says so (see
[Troubleshooting](#troubleshooting)). The log names only the sender's domain.
Gmail lists an e-mail's headers apart: when they fail to download, the other
e-mails are read, and Parcels tries that e-mail the same way, headers first.
Until they download, neither the log nor **Needs review** can name its
sender. One deleted or moved to the trash meanwhile is forgotten.
When most downloads of a check fail, and e-mails read before can't be
downloaded either, the mail server has the problem: no try counts against
the e-mails, and the mailbox's **Problem** sensor is on until downloads work
again.

### 6. Create the Parcels page

See [The Parcels page](#the-parcels-page). Then, to get delivery day on your
phones, choose the people to notify in the hub's options and follow
[Delivery day](#delivery-day).

### 7. Optional: 17TRACK, the Parcel app and the local AI

- **17TRACK**, for the carrier's status between e-mails: create a free account
  at [17track.net](https://www.17track.net/) and add Home Assistant's
  **17TRACK** integration. **Live status from 17TRACK** is on by default in the
  Parcels options, so Parcels starts using it within 30 minutes, or at once
  when you run the `parcels.refresh` action. See [17TRACK](#17track) for what
  it sends and the limits of a free account.
- **The Parcel app**, if you use [Parcel](https://parcelapp.net/) with
  Premium: make an API key at [web.parcelapp.net](https://web.parcelapp.net/),
  enter it as **Parcel app API key** in the Parcels options and choose the
  **Parcel app user**. See [Parcel app](#parcel-app).
- **Local AI**, for e-mails no parser understands: install the Ollama app and
  pick its AI task in the Parcels options. See [Local AI](#local-ai).

## Options

Open **Settings > Devices & services > Parcels** and select the cog of an
entry.

### Hub (the Parcels entry)

| Option | Default | What it does |
| --- | --- | --- |
| People to notify | none | The companion app devices of these people get Live Activities and notifications. |
| Excluded devices | none | Devices that never get them, such as a shared tablet. |
| Start time | 08:00 | Live Activities for parcels expected today, and for the day's return pickups, start at this time. A return pickup set before it starts none if Parcels first sees it more than 15 minutes later (see [Return pickups](#return-pickups)). |
| Cut-off time | 22:00 | Remaining Live Activities end at this time. 00:00 is midnight, at the end of the day. |
| Quiet hours start and Quiet hours end | the cut-off time to the start time | Parcels' phone notifications wait during them, and only then: news of a parcel on iPads, Android phones and iPhones without its Live Activity, alerts, the heads-up, reminders, and the replies to [buttons](#buttons-on-notifications). Live Activities keep their start and cut-off times, and the persistent notification doesn't wait. They run through midnight; 00:00 to 00:00 is none. Saved as shown while unset, they stay unset. See [Quiet hours](#quiet-hours). |
| Combine Live Activities above | 3 | With more packages than this on one day, they share one Live Activity. Return pickups count; orders that ride along with a package don't. |
| Show item names on the lock screen and in calendars | off | When off, the lock screen and [calendar links](#calendar-on-your-phone) show shop, carrier, status and time window only (and the delivery PIN on the lock screen, if that option is on). Also gives item names to the `parcels.get_deliveries` action and to [Assist](#assist)'s AI tool; spoken answers never say them. |
| Show delivery PINs on the lock screen | off | iPhones' Live Activities also show a parcel's PIN or pickup code while it's out for delivery or ready for pickup. Anyone who can see the iPhone can read it. See [Privacy and safety](#privacy-and-safety). |
| Alerts for parcels that need attention | off | A phone notification when a parcel is late, has had no news for some working days, missed its delivery window or is delayed: once per change, outside quiet hours, while phone notifications are on. Private parcels alert their owners only. See [Needs attention](#needs-attention). |
| Heads-up the evening before | off | A phone notification the evening before a delivery: "Arriving tomorrow: Zalando 09:00–12:00 and Amazon (2) are expected tomorrow." See [Heads-up the evening before](#heads-up-the-evening-before). |
| Heads-up time | 19:00 | When the heads-up, and the evening reminder to collect a parcel, go. Outside quiet hours while either is on. |
| Remind of pickups and customs | on | Phone notifications the evening before and on the last day to collect a parcel from a pickup point, and when customs hold a parcel until something is paid, again 2 days before the last day to pay. See [Reminders to collect and to pay](#reminders-to-collect-and-to-pay). |
| Doorbells | none | Doorbell event entities. A ring near a parcel's delivery is noted on its timeline, and for a parcel without carrier tracking the phones ask whether it arrived. See [At the door](#at-the-door). |
| Door sensors | none | Binary sensors, such as a mailbox sensor: turning on counts as a ring does. Parcels' own aren't offered. |
| Package cameras | none | Camera event entities whose event types include `package`: only a package detection counts, and only those are offered. |
| Alert when nobody's home | off | A phone notification when a parcel is out for delivery, or its time window starts, while everyone who counts is away. See [Nobody home](#nobody-home). |
| People who count for nobody home | everyone | Leave empty for everyone, children included. Shown while the alert is on. |
| Muted shops | none | These shops' parcels start no Live Activity and send no phone notification, alert, heads-up, reminder to add a tracking number, or reminder to collect them or pay their customs; their return pickups and return reminders still notify. Lists the shops of your parcels; you can type others. See [Muted shops and carriers](#muted-shops-and-carriers). |
| Muted carriers | none | The same for the parcels of these carriers. |
| Muted statuses | none | News of these statuses sends no notification to iPads, Android phones and iPhones without the parcel's Live Activity: out for delivery, ready for pickup, delivered, delivery attempted or a problem. Live Activities still show it, and alerts, the heads-up and reminders still go. See [Muted statuses](#muted-statuses). |
| Live status from 17TRACK | on | Has effect only when the 17TRACK integration is set up. See [17TRACK](#17track). |
| Parcel app API key | none | Turns on the [Parcel app](#parcel-app) source; needs Parcel Premium. The Parcel app options below show once a key is entered. Clear it to stop using Parcel. |
| Parcel app user | none | Whose Parcel account the key belongs to. Deliveries only in Parcel become their parcels. Required when your mailboxes have owners. |
| Show deliveries only in Parcel | on | Deliveries in Parcel that no e-mail mentions show in Parcels too. When off, Parcel only updates parcels Parcels has from elsewhere, such as e-mails or those you added. |
| Add new parcels to Parcel | on | Adds the tracking numbers of new parcels to your Parcel list. |
| Add everyone's parcels | off | Also adds the parcels of other people's mailboxes. Shown while adding is on. |
| Parcels added per day | 10 | 1 to 20. Parcel accepts 20 new deliveries a day, refused ones included. Shown while adding is on. |
| Delivery postcode | none | Sent only for carriers that Parcel can't follow without it, such as Paack. With Home Assistant's country set to Portugal, use NNNN-NNN. Shown while adding is on. |
| Test mode and Test device | off | Send Live Activities to the test device only. |
| Archive delivered parcels after | 14 days | Archived parcels stay visible in past weeks. Return pickups are archived this long after their day. |
| Delete delivered parcels after | 90 days | Must be more than the archive period. |
| Local AI task | none | See [Local AI](#local-ai). |
| AI mode | Suggest | Off, Suggest (review every result) or Automatic (known or trusted senders). |
| Translate tracking events | off | Shows the news that 17TRACK and the Parcel app give in another language in Home Assistant's, in a parcel's details, with the original one tap away. Needs the local AI task. See [Translated tracking events](#translated-tracking-events). |

### Mailbox

| Option | Default | What it does |
| --- | --- | --- |
| Owner | none | The person the mailbox belongs to. Their private parcels notify only their devices. Changing it moves the e-mails the mailbox already read, with their parcels and returns, private ones included, to the new owner. The former owner keeps those that a mailbox of theirs also has. |
| Folders to read | Inbox and Junk Email | Outlook.com only. Gmail reads all mail except the trash. |
| Check for new e-mail every | 5 minutes | |
| First sync reads back | 30 days | |

## The Parcels page

Parcels comes with four cards. They load automatically; you don't need to
add a resource.

- **Parcels week** (`custom:parcels-week-card`): a Monday-to-Sunday calendar
  with the week's deliveries. Each box has three lines: the shop; the carrier
  with the time window, package count and PIN, and "Pay customs" or "Held
  at customs" when customs hold it; and the items, such as
  "3 items · Lamp, Bin, Mat". An item that the parcel's e-mails name in
  other words, as "Vela azul" for "Vela Exemplo - Azul", counts and shows
  once, by its longest title. A parcel from the Parcel app with no shop shows
  its name in Parcel instead. Date ranges are drawn as bars and colored by
  status, delivered parcels show ✓ on their delivery day, and parcels found
  by the AI carry an "AI" badge until you confirm them. Packages of one
  shipment that arrive on the same day share a box with a package count.
  An order that rides along with a package of its day (see
  [How the day is counted](#how-the-day-is-counted)) has no box of its own
  that day: the package's box says what it may hold, "May hold 3 orders:
  Cabo USB-C 2 m; Capa; +1", with the "+1" always there, or, in a narrow
  column, only how many. Two boxes that would read the same, as two orders
  of the same product, end with their order number's last digits, else
  their tracking number's, as "Escova de dentes · Order …54321"; so do the
  **Parcels today** and **Parcels without a date** cards, and the search
  results.
  A parcel still on its way after its expected day is late: it moves to the
  top of today, marked "Late · expected Tue 24", or "Late · since Tue 24"
  after a missed delivery or a problem with no new date, and earlier weeks
  no longer show it. Delivered, returned, cancelled and archived parcels are
  never late. On a phone, late parcels have a **Late** group before today.
  Other parcels that need attention say why the same way, as "Window missed
  · 13:00–14:00", "No news for 5 working days" or "Delayed" (see
  [Needs attention](#needs-attention)).
  Under the title, a line such as "2 need attention · 1 to review" counts
  the parcels that need attention, whatever the chosen filter, and what
  waits for you in **Needs review**: "need attention" shows them, with the
  **Needs attention** filter, in this week, and "to review" jumps to the
  review card.
  Above the week you can show **All** parcels, the **Active** ones (not
  delivered, returned or cancelled), the **Recent** ones (changed or expected
  this week, or late), those that **Need attention**, or the **Completed**
  ones. Each device remembers the choice, and **Parcels without a date**
  follows it too.
  Return pickups are pink, with an outgoing-parcel icon, the shop, "Return
  pickup" (later "Return picked up" or "Received by the shop", and "Return
  started" while there's no pickup day), the carrier and the items. They're
  **Active** until done, **Completed** after, **Recent** when their day is
  in this week, and never need attention. Select one for its pickup day and how it was worked out,
  the carrier, the parcel its items came in, its e-mails and its return ID.
  Once it has a pickup day, anyone who can see it can mark it picked up
  there, and undo that until its day is over (see
  [Return pickups](#return-pickups)); administrators can also remove it. A
  parcel's details list its returns.
  Select a parcel for its timeline, carrier and carrier link, tracking
  number, shipment reference, the shipment's other packages, when it was
  delivered and where it was left, the next attempt after a missed one,
  pickup point and the last day to collect it, PIN or pickup code, what
  customs hold it for, marketplace seller ("Sold by"), name in the Parcel
  app and parcel ID, and to mark it delivered, edit it, make it private,
  merge, split, share or archive it (see
  [Pickup points, sharing and e-mails](#pickup-points-sharing-and-e-mails)).
  Its expected date ends in "· Parcel app" when it comes from the Parcel app.
  Without one, an estimate may take its place, as "Estimated Fri, 11 Dec –
  Mon, 14 Dec 2026", with where it comes from (see
  [Estimated delivery days](#estimated-delivery-days)). A parcel that needs
  attention says why at the top of its details, as "It was expected on Tue,
  8 Dec 2026 and isn't delivered yet."
  When the e-mail about a missed attempt doesn't say when it happened, its
  status gives the e-mail's time as "reported …". Merges and deliveries
  that Parcels guessed are marked there, to keep or undo. So are the
  parcels you merged in yourself, with **Merge** or a suggestion's
  **Merge**: "You merged 2 parcels into this one.", with **Undo**, which
  takes each of them out as it was, with the e-mails that came since with
  its tracking number, or that name only its own order number, shipment or
  reference, and keeps them apart. An e-mail that names two of them, or
  none, stays, and so does a delivery you marked by hand. Each gets back
  whether it was private, whose it was, and who you said it is for, and so
  does the parcel that stays; when you changed the merged parcel's privacy
  after the merge, your choice counts for both, as **Not mine** said after
  it does. Said before, **Not mine** goes back only with its own parcel,
  which stays archived, and the other is back as it was. A merge that put
  in several orders or parcels, yours or a guess, lists each under the
  notice, by its first item and order, as "Cabo USB-C
  2 m · Order …12345", with its own **Undo**, next to **Undo all**; the
  others stay to check. **Split…**
  still moves single e-mails, and splitting exactly what one merge brought
  is its **Undo**. Merges made before 0.7.3 have no **Undo**: use
  **Split…**. A merge you make, or its Undo, isn't news: it fires no event or
  trigger, sends no alert, and devices get it silently. **Undo** and
  **Keep** on a merge ignore further clicks until the parcel shows the
  change, and after **Undo** the details say "Merge undone.". A delivery
  marked by hand, or kept, has **Undo** there too, which brings back the
  parcel's earlier status, until a carrier, the shop, 17TRACK or the
  Parcel app reports the delivery. When the mark was all that was left of
  the parcel, e.g. after its only e-mail was read again as not about a
  parcel, **Undo** removes the parcel. A delivery that only a shop's news
  of its order told, as Zara's "delivered" can, has **Undo** too, under
  "Zara said the order was delivered; the carrier hasn't.": it says that
  the package hasn't arrived, and the package goes back to its carrier's
  status until the carrier says it came, or you mark it delivered.
  **E-mails**, closed until you open it, lists the parcel's e-mails and
  other sources, oldest first: where each came from (the sender, 17TRACK,
  the Parcel app or your edits) and when, what it said, such as a status
  with its date or time window, and what it added: items, order numbers,
  carrier and tracking number, shop, seller, pickup point, and the Amazon
  shipments of an order sent in several, as "Shipment 1/2". The orders of
  a box, each sent on its own, aren't numbered. A carrier's e-mail
  that names someone other than the parcel's shop, such as the shop's
  agent, says "Sent by" them. E-mails from one
  sender that add nothing new share a line, such as "3 more from FedEx". It
  shows only what Parcels keeps, never subjects or bodies. **Move to a new
  parcel** splits one row off, or says why it can't, for example when it
  shares the tracking number, or the Amazon shipment and package of a row
  that stays with no tracking number to tell them apart. Parcels then keeps
  the two apart: later e-mails about either don't merge them again.
  For an e-mail that isn't about the parcel, such as a survey or an ad,
  administrators can select **Remove from Parcels**: what it added goes, the
  parcel is worked out again without it, or deleted if nothing else made it,
  and Parcels doesn't read the e-mail again. It's then listed under
  **Filtered**, where **Restore** reads it again and brings the parcel back
  as it was: the same parcel, private if it was. Both can be undone.
  **Split…** shows the same details for each row.
  **Merge** lists the likely matches first (same order or shop, still open,
  close dates), each with its items, order number, carrier, tracking number,
  status, date and time, and who wrote about it, such as "2 e-mails from CTT
  Expresso". A parcel that looks like another package, with its own tracking
  number that differs, of another carrier's network, or delivered on another
  day, comes after them and says so, as "Another package: DPD …00212, due
  tomorrow", or only "Another package: …40001" without a carrier; merging it
  asks first, with focus on **Cancel**, and **Merge anyway** takes no press
  for a moment, so a double click doesn't answer. Older parcels, and
  deliveries made
  before the other parcel was shipped, are behind **Show older** and the
  search. An Amazon shipment that
  the Parcel app follows also shows when, and where if known, Amazon's
  tracking says it was delivered, and the parcels that tracking rules out
  or points away from are marked so and listed last. For administrators,
  when a carrier's e-mails don't say which of a shop's parcels it's
  delivering, the box says "Possibly: …" with the candidates' items. The
  details list every parcel that Parcels suggests may be the same package
  under **Possibly the same package as**, to merge or rule out with one
  tap. They're grouped by why, each group under its own hint: the same
  order, a shared shipment reference, Amazon's tracking, the carrier's
  e-mails naming the shop but not the order, or, for the rest,
  that the carrier's e-mails name no order, as for a shop that tells its
  carrier's news again. The nearest to the parcel's day come first, in
  each group and among the groups. When the parcel shown joins another, as
  when you rule out one of an order's two packages and Parcels joins it with
  the other by itself, or a mail check joins it, the details follow it
  there, with its notice and **Undo**. A delivery whose items aren't known
  says why, such as "Carrier e-mails don't list items", and which other
  orders it could also be, with their items, so you can rule them out. The
  card also adds parcels by tracking number, and its calendar button gives
  you a private link for your phone's calendar (see
  [Calendar on your phone](#calendar-on-your-phone)). Options: `title` (an
  empty string hides it) and `show_archived` (default `true`). A parcel
  archived as not for this home stays off the days whatever the option: a
  line under the week names it (see
  [Buttons on notifications](#buttons-on-notifications)).
- **Parcels without a date** (`custom:parcels-list-card`): active parcels that
  don't have a delivery date yet, with an estimate when Parcels has one, as
  "Estimated Fri 11 Dec – Mon 14 Dec", and why one needs attention, as "No
  news for 5 working days". A missed delivery or a problem without a new
  date isn't listed: the week shows it on its day, and in today once it's
  late. Options: `title` and `appearance`, as the Today card's.
- **Parcels review** (`custom:parcels-review-card`): **Needs review** lists the
  e-mails Parcels wasn't sure about, with what it found filled in, to accept,
  edit or dismiss, and to trust or ignore a sender Parcels doesn't know (see
  [Trusted and ignored senders](#trusted-and-ignored-senders)). It also
  lists parcels that may be the same one, to merge or keep apart, the latest
  day first: a box's day, or the day its package came or is due, then those
  without one; merging two parcels you kept apart, later, forgets that you
  did. A package whose carrier names the shop lists the shop's orders that may
  be in it, without a day. As the shop's name is the orders' too, it goes by
  its carrier and number, as "Same parcel as CTT …727PT?", and its buttons
  name each order by its first item and number, as "Merge Order #7504 into CTT
  …727PT", there and in both parcels' details. A carrier's box lists the
  shop's orders that have shipped and were expected on its day or before; once
  you merge one, it asks for the others as **Merge another order into this
  box?**, which takes the focus, until you merge them or select **Done**;
  archived, the box asks nothing until you bring it back,
  then asks again. Its orders' names keep the "+1" of the others when the
  line is cut, as on a phone. Merging a private parcel with one that isn't
  says that it makes the merged parcel private. A shop's e-mail that its
  order came, or went back, naming no package, waits here while all the order's
  packages with a tracking number are on their way, unless it's Zara's
  closing the order's only package (see **Zara** in
  [What it does](#what-it-does)), and leaves by itself when a carrier says
  one came: **Accept** closes the package when the
  order has one on its way; with several, or one and another you put away
  before it came, select **Edit** and add the tracking number of the one
  that came. The refusal counts those on their way and those you put away
  apart, as "One package of this order is on its way, and you put away 1
  more.". After a refusal, focus stays on that e-mail. While
  e-mails wait for the local AI, it says how many and, after the AI's first
  answer, about how long they'll take. When Parcels gave up on e-mails it
  couldn't download or read, it says how many and from which senders, where
  known, with **Try again** and **Dismiss**.
  **Filtered** lists e-mails that looked like shipping e-mails but
  turned out not to be about a parcel, and those removed from a parcel in its
  details; you can restore them, or clear one or all of them. A filtered
  e-mail goes back to **Needs review**; a removed one is read again, or waits
  in **Needs review** when it's gone from the mailbox. A cleared e-mail isn't
  read again, apart from one check for returns after updating to 0.1.5 (see
  [Troubleshooting](#troubleshooting)). Below them, **Ignored senders** lists
  the senders Parcels ignores, each with **Stop ignoring**.
  Items leave the list as soon as you act on them, and come back with the
  error if the action fails. The card shows to administrators. Anyone else
  sees it, with **Needs review** alone, only while a parcel private to them
  may be the same one as another they can see. After their last decision it
  hides, and keyboard focus moves to that parcel in the week or list card, or
  to the card's title when the parcel isn't on it; screen readers hear what
  was done. When no week or list card can take focus, the review card stays
  and says it, with focus on it. Once that message is dismissed, it says
  there's nothing to review until there's something to decide again.
  Dismissing a message on any card keeps keyboard focus in that card.
  Option: `title`.
- **Parcels today** (`custom:parcels-today-card`): a small card for your
  main dashboard or a wall tablet, with today's parcels and return pickups,
  and the next delivery after today, as "Next Zalando · Tomorrow 09:00–12:00
  +1 that day". A parcel is today's as `sensor.parcels_arriving_today`
  counts it: on the last of the days it's expected, or once it's out for
  delivery. Before that last day, it can be the next delivery, as "Next IKEA
  · Mon 7 Dec – Fri 11 Dec". Late parcels, today's deliveries, missed
  deliveries and problems, and parcels waiting for pickup show too, as the
  week shows them today. Estimates never count. Select a box or the next
  delivery for its details. In sections, it takes the section's whole width.
  The card hides while there's nothing today and nothing next, but not in
  the card picker. Options: `title` (default "Today"; an empty string hides
  it), `person` (only that person's parcels and those of no one in
  particular, such as `person.alex`), `hide_when_empty` (default `true`;
  while you edit the dashboard it always shows, and says when it hides)
  and `appearance` (default `card`; see below).

  ```yaml
  type: custom:parcels-today-card
  person: person.alex
  ```

**Plain appearance.** On a dashboard whose blocks have no frame of their
own, `appearance: plain` shows the Today and list cards without one: no
background, border, shadow or padding, so the dashboard's header and spacing
frame them. Each box is a rounded block on a fill, with its status as an
icon in the status's colour instead of the coloured edge and the tick, and
the Today card's next delivery is a link in the text colour, underlined only
while you point at it or it has focus. A theme can match them with
`parcels-row-background` (the boxes' fill; default: the theme's
`secondary-background-color`), `parcels-row-radius` (default `16px`) and
`parcels-accent` (the colour of links and of focus rings; default: the
theme's `primary-color`). The defaults follow the theme's light and dark
modes by themselves; colours you set follow them only when you set them per
mode, as below, or light rows would stay light under light text in dark
mode. In light mode, the status icons are mixed with the text colour, so
they stay visible on a light fill. Details and dialogs keep their look, and
the default appearance doesn't change. With `title: ""`, a header of the
dashboard's own can name the card. `appearance` takes `card` or `plain`:
any other value shows Home Assistant's configuration error, as the cards'
other options do.

```yaml
type: custom:parcels-today-card
title: ""
appearance: plain
```

In a theme with light and dark modes:

```yaml
My theme:
  parcels-row-radius: 16px
  modes:
    light:
      parcels-row-background: "#efe8dc"
      parcels-accent: "#7a5c2e"
    dark:
      parcels-row-background: "#2f2d2a"
      parcels-accent: "#d9b27c"
```

A package that a shop shipped without a tracking number says **No tracking
number from the shop** on its box, in the week or under **No date yet**, and
at the top of its details, with **Add tracking number**: one field, ready to
type in. It takes 5 to 40 letters and digits, with at least one digit, once
spaces, dashes and dots are left out, or a Paack order ID, so a word isn't
saved as a number. Parcels finds the carrier from the number when its format
names one, joins the parcel that already has it, if any, and 17TRACK and the
Parcel app follow it as usual. A number Parcels refuses keeps the form open,
with why in the field. The parcel's owners, or administrators when it has
none, also get **Open order page**, the shop's page for the order, from its
e-mail, in a new tab. Without that link, the details say to look in your
account on the shop's website. See
[Shipped without a tracking number](#shipped-without-a-tracking-number).

Delivery notifications open `/dashboard-parcels/week`. A parcel's Live
Activity or notification adds `?parcel=` and the parcel's ID, and the week
or list card opens that parcel's details; a return pickup's adds `?return=`
and the return's ID, and the card opens the return's details. Someone else's
private parcel opened by its link says "This parcel is private.". To make them
land on your page, go to **Settings > Dashboards > Add dashboard > New
dashboard from scratch**, name it **Parcels** with the icon
`mdi:package-variant-closed`, and keep the URL `dashboard-parcels`. Open it,
choose **Edit dashboard > ⋮ > Raw configuration editor** and paste:

```yaml
views:
  - title: Week
    path: week
    icon: mdi:calendar-week
    type: sections
    max_columns: 4
    sections:
      - type: grid
        column_span: 4
        cards:
          - type: tile
            entity: sensor.parcels_arriving_today
          - type: tile
            entity: sensor.parcels_in_transit
          - type: tile
            entity: sensor.parcels_ready_for_pickup
          - type: tile
            entity: sensor.parcels_delivered_today
          - type: custom:parcels-week-card
            grid_options:
              columns: full
      - type: grid
        column_span: 2
        cards:
          - type: custom:parcels-list-card
            grid_options:
              columns: full
      - type: grid
        column_span: 2
        cards:
          - type: custom:parcels-review-card
            grid_options:
              columns: full
```

For a month view, add Home Assistant's own calendar card with
`calendar.parcels`. It has no week grid, which is why Parcels brings its own.
The calendar keeps late parcels on the days they were expected.

A parcel marked private shows in full only to its owners: the people whose
mailboxes its e-mails came from, or who added it, when it was made private,
or the person who marked it when it had none. Not even the person it's for
sees it, as for a gift (see [Who a parcel is for](#who-a-parcel-is-for)).
Only its owners may change it. Others see "Private parcel" on its day, with its status and time window, but not its
shop, carrier, items, pickup point, the last day to collect it or where it
was left, and can't open its details. Its owners stay those: an e-mail from
someone else's mailbox, such as the carrier's with its tracking number,
still joins it as one parcel, and that mailbox's owner sees "Private
parcel". Made shared again, its owners are its e-mails' again. When a parcel
becomes private, marked, merged or joined to a private parcel, all its
notifications leave the devices of people who aren't its owners: its news
and Live Activities, **Pay customs**, **Parcel late**, the pickup,
collect-by, number and return reminders, and the doorbell's question. Made
shared again, it comes back to them quietly. A return of a private parcel
is private too: others see only "Private return" on its day. Parcels never
guesses that someone else's e-mail or parcel goes with a private parcel, by
its shop and date for example: it suggests the merge instead, to the private
parcel's owners only. Merging, or accepting such a suggestion, keeps the
parcel private to the private parcels' owners: the other parcel's people
don't join them, and see "Private parcel". Parcels then archives the packages it added at 17TRACK for them,
and doesn't add the parcel to the Parcel app, though a delivery it added
there before stays in your Parcel list.
Suggestions show to administrators who can see both parcels, and to
the owners of a private parcel in them who can see the other one, also when
they aren't administrators: in **Needs review** and in the parcel's details.
One about two parcels private to different people shows to no one. What isn't
a guess still joins, such as an e-mail with the parcel's tracking number,
one that gives it as an order number, or one that names only its order (an
order confirmation, or a delivery without a tracking number), without
adding its mailbox's owner. A tracking number or shipment reference (such
as a Paack order ID) added by hand that's already tracked, with any
carrier, leaves its parcel as it is, for everyone, its owners included:
the carrier, shop and **Private** typed with it don't apply, and the
dialog says "This number is already tracked; it stays as it is.". To change
the parcel, its owners edit it. Someone else's private parcel stays
"Private parcel" to whoever typed its number.
Editing a parcel by hand can't give it someone else's private parcel's
tracking number, shipment reference or order number, and adding one by such
an order number can't join it: Parcels refuses them, saying the parcel is
private to someone else. Automations and scripts can. The review
card's **Filtered**, and the e-mails in its **Needs review**, show only to
administrators.

### Pickup points, sharing and e-mails

A parcel's details also help with what its news asks of you:

- **At a pickup point**: the last day to collect it, the day the carrier's
  e-mail gave or, without one, the carrier's typical one, marked "·
  typical" (see [Pickups](#pickups)), or "Collect it soon: its carrier
  gives no time." when the carrier documents none; **Map**, when the point
  has an address; and "Bring an ID." at the counters that ask for one,
  named as such.
  **Show the code** shows its PIN or pickup code large, with the point's
  name and the last day, "(typical)" when it is, to show at the counter or
  type at the locker; screen readers read it one character at a time.
  Parcels draws no QR code or barcode: InPost and Correos document that
  theirs exist, not what they hold, so one drawn from the code might not
  open the locker.
- **Held at customs**: what to pay and by when, as "Pay €6.75 by Mon, 7 Dec
  2026", with **Pay customs**, or which site to pay through without it (see
  [Customs and import fees](#customs-and-import-fees)).
- **Share**, for a parcel you may see: its shop and carrier, its news, its
  pickup point, from which day it can be collected when that's later than
  today, and its last day to collect it, as text, through your device's
  share sheet, or copied where it has none. The tracking number goes unless
  you untick it, and the PIN or pickup code only when you tick it, each
  time. Someone else's private parcel can't be shared, nor one marked
  private that has no owner.
- **Not received?**, on a parcel shown delivered: a message for the shop or
  the carrier, with when it was delivered and where it was left, its order
  numbers, carrier and tracking number, to copy into your own message, and
  **Open order** for each order with a page, such as Amazon's. Nothing is
  sent.
- **Open the e-mail**, on a row of **E-mails**: the message in Gmail or
  Outlook.com on the web, in the mailbox that got it, for the mailbox's
  owner, or administrators when it has none. On an iPhone or an iPad it
  opens in the browser, not in the Gmail or Outlook app. Outlook.com's link
  goes by the message's ID when Parcels read it, so a message moved to
  another folder since may not open. It shows for 120 days after Parcels
  read the e-mail, while its mailbox is in Parcels.

### Links to the carrier and the shop

A parcel's details link its carrier's and its shop's own pages, which the
[buttons](#buttons-on-notifications) open too:

- **Track on the carrier's site**: the carrier's tracking page for the
  number, when the number is in one of the carrier's full formats, with its
  check digit where the format has one. Any other number, partial, with a
  wrong check digit or of a format Parcels can't check, opens the carrier's
  search page instead, where you type it, so that such a number can't show
  someone else's parcel. Such formats include SEUR's numbers other than its
  14-digit parcel numbers, GLS's of 12 or 13 digits, DHL Paket's 12-digit
  and JVGL numbers, DHL eCommerce's, Correos Express's and CTT Expresso's
  13-digit numbers, and CTT's that aren't UPU S10 numbers. A check digit
  catches most typos, but a typo in a number without one, as GLS's,
  SEUR's, DPD's without its check character and DHL's JJD numbers, or in
  an S10 number's letters, still opens the page for the number as typed:
  check a number you type. GLS's and Paack's pages also ask for the
  delivery postcode, which Parcels doesn't keep: you type it there.
- **Manage delivery**: where the carrier lets you change a delivery, to
  another day, address, pickup point or safe place: DPD's myDPD, SEUR's
  "Change my delivery" and DHL Express's On Demand Delivery, where you type
  the number; of DHL's parcels, only Express waybills get it. CTT's and
  Correos Express's tracking pages offer the changes themselves, so their
  **Manage delivery** opens the tracking page, for a number in a full
  format. GLS, UPS, FedEx and Paack offer changes only through their own
  e-mails, text messages or accounts.
- **Track live**: where the courier shows on a map on the day of delivery:
  DPD's myDPD, SEUR's tracking page, for a number in a full format, and
  Amazon's **Track package**. The details show each page once, so they
  don't show it: DPD's is **Manage delivery**'s page, SEUR's and Amazon's
  the tracking page. Buttons offer it.
- **Open order**: Amazon's order details, in the store the order came from,
  and Leroy Merlin Portugal's orders page. Both ask you to sign in. The
  details show it to everyone who may see the parcel, as they show its
  order numbers; its button goes only to the phones of the parcel's owners,
  or of administrators when it has none.
- **Pay customs**: for a parcel customs hold until something is paid,
  CTT's clearance portal for CTT and CTT Expresso, and for DHL and FedEx
  the payment page their own notice links, on the host they document for
  payments (see [Customs and import fees](#customs-and-import-fees)).

Each follows a pattern from the carrier's or the shop's own site, cited in
Parcels' code, or for a customs payment page a host the carrier documents,
and goes to its own address only. Someone else's private
parcel shows none. UPS's, FedEx's, SEUR's, myDPD's and Leroy Merlin's sites
block automated reading, so their patterns could be checked only through
search engines or web archives: a carrier or a shop that moves a page breaks
its link until a later release.

### Trusted and ignored senders

Parcels knows Amazon, Shop, Shopify stores, Leroy Merlin Portugal, Zara and
the carriers above. Their e-mails are added straight away when DKIM or DMARC
passes. One that Parcels can't read, but whose subject looks like shipping
mail, or whose text names an order or a parcel number in shipping words,
such as "A sua encomenda 123456789 foi expedida", goes to the local AI or
waits in **Needs review**; it's never taken for an e-mail about no parcel.
That is, unless its subject asks for a review, a rating, your opinion, how
it went, help to improve, a survey or whether you'd recommend the sender,
as in "Ajude-nos a melhorar", "Como classificaria …?", "We'd love to hear
from you", "How did we do?" or "How likely are you to recommend us?", ends
with a survey's question, as in "Tem um minuto?", or is about an invoice, a
service notice such as opening hours, a fraud warning or new terms, the
sender's app or offers, or a cart or checkout you left unfinished, as in
"Complete your purchase", "Ainda tem artigos no carrinho" or "Ihr Warenkorb
wartet auf Sie": such an e-mail isn't about a parcel, even when it
names an order, unless its subject also gives the parcel's status, as in
"Foi entregue: avalie a entrega", "Entrega concluída: avalie a sua
experiência", "Encomenda levantada", "Paket abgeholt" or "Your parcel is
waiting – got a minute?". An
invoice whose text names an order or a parcel number and gives news of it
or a customs charge, as in "A sua encomenda n.º 123456 foi enviada. Segue a
fatura em anexo.", still goes to the local AI or waits in **Needs review**.
Nor is a link to follow the order in the shop's account pages ("Acompanhe a
sua encomenda na área de cliente") taken for shipping words. Two e-mails
from one sender within 7 days that Parcels couldn't read, and that turned out to
be about a parcel, as you accepted them in **Needs review** or the local AI
added them in Automatic mode, raise the repair "Shipping e-mails from …
aren't understood" (see [Troubleshooting](#troubleshooting)). Those that
the AI or you found weren't about a parcel, or that you dismissed, don't
count.
With the same exception for a status in the subject, what Parcels reads in
such an e-mail counts only when it brings news. A survey or a review
request, known by such a subject, names a delivery, its number and its last
status, as in "O objeto … foi entregue. Ajude-nos a melhorar". That's no
news: Parcels takes it for no parcel, so it never marks a parcel delivered,
adds one or shows one ready for pickup. When its text also gives news, the
news wins: a status other than delivered or waiting at its point, such as
in transit with its day ("will be delivered on Monday 30 November"), out
for delivery or a missed attempt, a pickup code or a last day to collect
count as in any shipping e-mail. When Parcels can't tell the status for
sure, a day to come within a month sends it to **Needs review**, but only
in a sentence that names a parcel, an order, a delivery, a courier or one
of the e-mail's numbers: a prize draw's day or the day a shop closes isn't
news, and a carrier's name alone doesn't make the sentence about the
parcel. Any delivery counts, so a carrier's note that it delivers on
Sundays from a later day, as in "A partir de 4 de dezembro, também
fazemos entregas ao domingo", still sends the survey to **Needs review**,
where **Dismiss** removes it. A carrier's receipt for
a parcel you handed in ("Recibo do seu envio", "O seu envio foi aceite",
"Ihre Einlieferungsbestätigung", "Your shipment receipt") names a parcel
and its last status but brings no news about it either: Parcels takes it
for no parcel, and so it does with a marketplace's notice that a seller
sent you a message, or a prompt to open a complaint or a dispute,
as in "Recebeu uma mensagem referente à encomenda nº …" or "Abrir
reclamação sobre o pedido …", from any sender but a carrier: what a seller
writes isn't the carrier's news, and a tracking number given only there
isn't read. A message from whoever brings the parcel, as in "Nova mensagem
do seu estafeta", still counts. Leroy Merlin's survey after a shipment
still marks that shipment delivered (see **Leroy Merlin** in
[What it does](#what-it-does)). A carrier's receipt whose subject reads as
shipping news, as in "Confirmação de envio", is read as news, since
carriers and shops tell whoever waits for a parcel the same way: it goes
to the local AI or waits in **Needs review**, where **Dismiss** removes
it. A receipt whose subject also gives a status, as in "Recibo do seu
envio – em trânsito" or "Your shipment receipt – in transit", waits in
**Needs review** too, and the local AI isn't asked: it's usually about a
parcel you sent, so Parcels doesn't add it as one on its way to you. Under
any other subject, as in "Your delivery", a delivery e-mail
counts, even when its text asks for a rating or invites you to a survey:
rating requests in footers and closing lines, as in "Let us know how we
did", "Diga-nos como correu", "Avalie a nossa entrega" or "Conte-nos a sua
opinião", change nothing, also on the status's own line, as in "foi
entregue hoje às 14:25. 2 minutos para nos avaliar?". One on that line
that starts with a lowercase word right after a date, an abbreviation or a
single letter, as in "foi entregue a 16/11. dois minutos para nos
avaliar?", may send the e-mail to **Needs review**, as Parcels can't tell
that full stop from one inside a sentence. Only when its text asks you to
answer a few questions or a survey, or to rate the delivery on a scale, as
in "Responda a 3 perguntas sobre a entrega", "Take our short survey",
"Choose 1 to 5 stars" or "Que nota de 0 a 10 dá à entrega?", and the
delivery is an old one, as its subject or text names an earlier day, as in
"A sua entrega de 4 de novembro", or says "yesterday", does it wait in
**Needs review**, so a survey weeks after a delivery can't mark a parcel
delivered unchecked.
**Accept** then dates the delivery on the earlier day its text gives, as
**Statuses** in [What it does](#what-it-does) says, as in "foi entregue a
4 de novembro" or "was delivered yesterday". When only the subject names
the day, when the day is more than 30 days back, or when you change the
status in **Edit**, the delivery counts from when the e-mail was sent.
An invoice is no parcel either, unless its text gives a status or a
customs charge, as in "Your package is out for delivery today": then what
Parcels read waits for the local AI or in **Needs review**. In both cases,
a product's name in quotes, as in 'Ordered: "Customer Feedback Board"', is
no topic. An e-mail waiting for the local AI that Parcels now reads as no
parcel is settled without the AI, unless you asked for the AI. Nor does a
survey from anyone, or a seller's message from anyone but a carrier, go to
the local AI or under **Filtered** when the parsers can't read it: it's no
parcel either.
An e-mail with parcel details from any other sender waits in
**Needs review**; one with nothing parcel-like goes to **Filtered**, or is
skipped when its sender isn't authenticated.

In **Needs review**, **Accept** shows when what Parcels found has a
tracking number, an order number or another reference, such as a shipment
ID, and no carrier or one Parcels knows; otherwise **Edit** comes first.
For an e-mail from a sender Parcels knows, or from a free mail domain such
as gmail.com, which anyone can send from, **Dismiss** removes only that
e-mail, as the card says under it: Parcels keeps reading the sender's other
e-mails. Parcels knows a Shopify store by Shopify's signature on the e-mail,
whatever the store's domain. For other senders, you can also:

- **Trust the sender**, for a shop that e-mails you itself: its e-mails are
  then treated like a known sender's, and those waiting in review are read
  again. When the e-mail failed the sender checks, Parcels first asks you to
  confirm, since anyone can send e-mail that claims a domain. It then adds
  that sender's e-mails waiting in review, as you have seen them. Later
  e-mails that fail the checks still wait in review, marked as from a trusted
  sender. **Sender check details** on such an e-mail show how many
  authentication headers it had and which servers wrote them, with no
  addresses.
- **Ignore the sender**: Parcels first asks you to confirm, saying what it
  stops. It then stops reading the sender's e-mails, news about parcels
  already added included, and drops those waiting in **Needs review** and
  **Filtered**.

Both apply to the whole domain, so `mail.shop.example` counts as
`shop.example`. Trusting an ignored sender stops ignoring it, and reads its
ignored e-mails again as **Stop ignoring** does; ignoring a trusted sender
stops trusting it. Free mail domains can't be trusted or ignored, even with
the actions below.
**Filtered** lists the ignored senders, with **Stop ignoring**: Parcels then
reads again the sender's e-mails of the last 30 days that it ignored, up to
50, and every mailbox looks over its lookback period again, on its next
check, for those it skipped meanwhile. The sender isn't trusted again. If
Home Assistant stops first, Parcels finishes both after its next check.
Administrators can also use the `parcels.trust_sender`,
`parcels.ignore_sender` and `parcels.unignore_sender` actions, which trust
or ignore a sender Parcels knows only by its domain, not from one of its
e-mails under review.

### Search and export

The magnifier at the top of the week searches every parcel the page holds:
all those Parcels keeps, archived ones included, until they're deleted after
the **Delete delivered parcels after** days in the options (90 by default).
Type a shop, a carrier, an item, a tracking or order number, or a pickup
point. Case and accents don't matter, and numbers match with or without
spaces and dashes. Parcels archived as not for this home are found too,
labelled as on the page. Someone else's private parcel matches only by what
the page shows of it, its status and days: never by its shop, numbers or
items. Screen readers hear how many parcels were found; the arrow keys,
**Home** and **End** move through them, and **Enter** opens one.
[Delivery statistics](#delivery-statistics) keep their totals of parcels
after they're deleted.

The export button next to it makes a file of the same parcels: a CSV for
spreadsheets, or a JSON with the exact values. Each row holds the parcel's
ID, shop, carrier, tracking and order numbers, status, days (ordered,
shipped, expected, delivered), items, and whether it's private, archived or
not for this home; never a PIN, a pickup code or a link. Someone else's
private parcels aren't in it. The CSV is UTF-8 with a byte order mark, so
Excel reads accents right; for Excel in a language that writes decimals
with a comma, as Portuguese or German, choose a semicolon as the separator
(the default follows your browser's language). A cell that starts with `=`,
`+`, `-`, `@`, a tab or a line break gets an apostrophe in front, so a
spreadsheet doesn't run it as a formula; the JSON keeps the values exact.
**Download** saves the file. **Share** opens the share sheet where the
browser can share files, as in the iPhone app. **Copy** copies the text
where the browser lets a page copy: over https, in a browser or the
companion apps. On plain http, as `http://homeassistant.local:8123`, the
companion apps included, **Show as text** shows it for you to select and
copy.

The `parcels.export` action returns the same rows to automations and
scripts, a page at a time: `from_date` and `to_date` (by the parcel's day:
its delivery, else its expected day, else its status's), `status`,
`archived` (included by default), `format` (`json` or `csv`), `separator`,
`limit` (up to 1,000) and `offset`, with the `total` count. Called without
a user, as by an automation, it leaves out every private parcel. Automation
traces keep the response, items included.

### Delivery statistics

The chart button at the top of the week shows how carriers and shops did in
the last 3 or 12 months: how many parcels were delivered, the typical and
the slowest number of working days from shipped to delivered, how many came
on time, early or late, how many missed a delivery, and how many were picked
up at a point or locker. Select a column's heading to sort by it. Everyone
sees the same figures.

- **On time** counts deliveries by the end of the first day or time window
  that the carrier or the shop promised and Parcels saw, early ones
  included; **Early** and **Late** show apart too. The shop may have
  promised another day before Parcels saw the parcel. The latest promise is
  counted apart, in the `parcels.get_statistics` action. Parcels' own
  estimates and days you typed are never promises.
- **Typical** is the median, and **Slowest** the time that 9 in 10
  deliveries took or less. Working days leave out weekends and Home
  Assistant's holidays, and the day it shipped; a delivery on a later day
  counts at least one, even a Friday's parcel delivered on Saturday.
- A parcel collected at a point or locker counts up to when it got there:
  when it was ready to collect, or the missed delivery that took it there.
  When you collected it doesn't make the carrier slow or late.
- Counts always show, as "4 of 5". A percentage shows from 20 parcels with
  a promise, and **Slowest** from 30, marked approximate.
- Deliveries Parcels inferred count, but not for days or on time. Parcels
  marked **Not mine** don't count, nor cancelled or returned ones. Private
  parcels are only counted, apart from every carrier and shop.

The totals stay after Parcels deletes the parcels, for the last 24 months,
as many as can be shown. They aren't Home Assistant's long-term statistics,
whose hourly means can't give a median.

### Who a parcel is for

When an e-mail says who a parcel is for, Parcels looks for that person among
Home Assistant's people. Only an explicit recipient field counts: the name
that opens the delivery address ("Shipping address", "Morada de entrega",
"Lieferadresse"…), or the name after a recipient label ("Recipient:",
"Destinatário:", "Empfänger:", "Destinataire :"…). Greetings never count, a
shop's or a carrier's, since a shop greets the buyer and some carriers write
to the sender too. Nor do the e-mail's **To**, the sender, the seller, who
signed or received the parcel, a neighbour, the driver, a pickup point or
locker, a company alone, or "c/o". FedEx's English e-mails name the
recipient after a bare "To", too common a word to tell apart; its e-mails in
other languages count. A quoted or forwarded e-mail's fields don't count
either: what follows a forwarded message's divider, or a "From:" line with a
"Sent:" line under it ("De:" and "Enviado:"…), is an earlier e-mail's, so a
shipping notice that writes such lines of its own names no one. Nor does a
name with a word that is also a street's or a service's, such as "Plaza",
"Lane", "van der Laan", "Piazza", "Calle" or "Corso".

- **For Alex**: the field gives the full name of exactly one person, as
  Home Assistant has it (the person's name, or their user's), of two words
  or more, exactly as written apart from case and spacing. The parcel's
  details say "Alex · named in its e-mail".
- **For Alex?**: the field fits one person less surely: by the first name,
  as "Alex Example" for a person called Alex, or only with its accents left
  out, as "Ines Exemplo" for "Inês Exemplo". The details ask, and
  nothing changes until you select **Yes**. **No** is remembered for the
  parcel, also when later e-mails give the same name.
- **No one**: the name fits several people, or no one, or the parcel's
  e-mails name different people.

A parcel for someone counts among their parcels: the person options of
[triggers and conditions](#automations), of `parcels.get_deliveries` and of
the Today card find it. A private parcel stays its owners' alone, as a gift
should: its details show them who it's for, and they answer its question,
but the person it's for doesn't see it, isn't asked, doesn't export it and
isn't found by those person options. To share it, its owners make it not
private. Notifications and Live Activities don't change: they go by whose
mailboxes the e-mails came from. Administrators and the parcel's people can
select **Not for Alex** in the details. Parcels keeps only the person, never the name or the address it
read, and its diagnostics only count the parcels with a recipient, asked
about or declined. It checks the e-mails it reads from 0.7.0 on: a parcel
from before learns who it's for when an e-mail of it arrives or is read
again.

### Test an e-mail

Administrators can see how Parcels reads an e-mail, and why, without
changing anything. **Test this e-mail** is on each e-mail of a parcel's
**E-mails**, and on each e-mail in **Needs review** and **Filtered**; it
downloads the e-mail again from its mailbox. **Test an .eml file**, at the
bottom of the review card, reads an e-mail you saved from your mailbox, of
up to 1 MB. The dialog shows:

- how Parcels reads it: the reader, the kind of e-mail, the confidence, the
  shop, order numbers, items, how its recipient fields match your people
  (never who), and each shipment's carrier, number, status, days, time
  window and pickup point, and whether it has a code, never the code;
- why: whether the sender is verified, and how, and the reader's notes;
- **The text Parcels read**, folded away: the e-mail as text, as the readers
  and the local AI get it, with codes and PINs as dots and the secret part of
  links, such as a `key` or a `token`, hidden;
- what Parcels would do with it now: a parcel of its own or join which
  parcel, wait in **Needs review** or for the local AI, or nothing, and why.

A file's sender is checked with the `Authentication-Results` that Gmail's or
Outlook.com's server wrote at its top, as they are in the file. Nothing
proves a file's headers, and the dialog says so; a file without them can't
be verified. **Read with the local AI** also asks the AI task and says how
long it took; that call doesn't count in the AI's daily limit or totals.
Nothing changes: no parcel, **Needs review** or **Filtered** entry,
notification, event, statistic or "seen" mark. The e-mail stays in memory
for the request; the diagnostics count the tests.

**Make a sample** makes a copy of the e-mail to share in a bug report, with
its personal data replaced: names, addresses, postcodes, phone numbers and
e-mail addresses; tracking, order and customer numbers, by made-up ones of
the same format and check digit; codes and PINs; items; pickup points; and
the personal parts of links, and their secrets always, such as GLS's `key`
or a `token`. A forward, by its subject's "Fwd:", "Enc:",
"WG:"… or a forwarded message's divider, comes from who forwarded it: their
name, address and sign-off are replaced too. The shop's own name, address
and domain stay where they're written whole, also when a word of your
people's names is in them, as Alex in "Alex Store"; anywhere else that word
is replaced. Images, attachments and the headers Parcels doesn't need are
removed. Parcels makes none of an e-mail whose text, as it was sent, it
can't read as it reads the e-mail, as when its text part is empty: the
dialog then lists the e-mail's parts, by type, size and encoding, without
their names or content, to report instead. Parcels reads the sample, and makes none unless it reads the same
as the e-mail, and none of the values it replaced, your people's names or
any word of them of 3 letters or more, with or without accents, or your
mailboxes' addresses is left in it outside the shop's own name and address.
A first name of one or two letters on its own ("Jo") isn't replaced or
checked: too many words are spelt alike. The dialog shows
the e-mail and the sample side by side, with what was replaced by kind and
count, and **Download .eml**. A sample is a made-up test e-mail that still
needs your review, not an anonymous one: dates, the shop and what was
bought can still identify an order, and the check only proves that the
values Parcels knew are gone. Nothing is stored.

## Delivery day

### How the day is counted

The day counts packages, not orders. A shop's e-mails often give no
tracking number, and the carrier's e-mails about the package name no
order, so Parcels can't always tell which package holds which order. An
order of the day without a tracking number rides along with the day's
packages that may hold it:

- a carrier's package that no order is linked to, apart from the Amazon
  shipments it carried (see below), from the order's shop or from a shop
  that isn't known, preferring the shop's own;
- by the carrier the shop named, if it named one;
- not one you kept apart from the order, with **Not this one**, nor one
  that Amazon's tracking of the order rules out (see below);
- for an order that came, a package delivered within three hours of it. A
  delivery you marked by hand had come by then, maybe hours before: an
  order you marked may be in a package delivered earlier that day, and a
  package you marked may hold an order that came earlier. An order whose
  first news came after the package was delivered, or that had news since,
  wasn't in it. An Amazon shipment that Amazon's tracking says came rides
  along only with a package that came within ten minutes of it, by the
  carrier's own news: their times agree to the minute, so a package that
  came at another time didn't hold it, though one Parcels never hears of
  may have;
- not a package first seen moving more than six hours before the shop said
  the order shipped: shops ship before carriers scan. A package is seen
  moving at its carrier's first scan, or earlier in Amazon's tracking of an
  order it carries, but not when that tracking says only that the order was
  placed. Entries a tracking gives only a day for, at midnight, at
  midnight in Spain's time as most carriers' (23:00 in Lisbon) or at 23:59
  as CTT's does, aren't scans, and neither are those that only say a label
  was made, as "Shipper created a label" or "Hemos recibido la
  información". Pairing an order with a package by its shop and day allows
  a day;
- not a package missing a scan of the order's that Amazon's tracking shows
  while the package was being scanned, when none of the order's scans
  agrees with the package's;
- for an order out for delivery, only the packages out for delivery too,
  when one is;
- for an Amazon order whose "Shipped" e-mail came within five minutes of
  that of an order a package carries, only that package: Amazon sends
  those of everything in one package at once. Amazon's tracking still
  comes first, and this joins, asks and marks nothing.

One package may hold several orders, since shops pack orders together. An
order that rides along doesn't count, and starts no Live Activity or
notification of its own. Instead, the package's Live Activity or
notification says, last, how many orders it may hold, with their shop when
they're all from one: "0 of 1 delivered · Paack out for delivery · may hold
8 Amazon orders", "may hold 1 Amazon order", or "may hold 3 orders" from
several shops; once the package came, or every package of a shared
activity, "may have held". A shared activity counts each order once, even
when several of its packages may hold it. Only orders the device may show count: another
person's private orders don't, and their shop isn't named. With **Show item
names on the lock screen** on, the package also says what it may hold, such
as "Possibly: Desk lamp (+2)". Both are guesses: the order keeps its own
status, and nothing marks it delivered. An order that no package may hold
counts on its own, as "Expected today", and so does one with a failed attempt
or a problem. When an order stops riding along, for example after **Not this
one**, it counts on its own again.

The rest of Parcels counts the day the same way, so that each package counts
once:

- On the [Parcels page](#the-parcels-page), an order riding along has no
  box of its own that day. The package's box says what it may hold, as
  "May hold 3 orders: Cabo USB-C 2 m; Capa; +1": each order by its name in
  the Parcel app, else its first item. In a narrow column, as the week on
  an iPad, it says only "May hold 3 orders", or "May hold 3 · 1 out" and
  "May have held 2 · 1 not confirmed" where their status matters. A package
  over several days says it on the day its orders ride along only. A
  package that carries orders,
  joined by a guess, by Amazon's tracking or by you, still may hold the
  day's others, under its own: "3 orders: A; B; +1", then "May hold 4 more:
  C; D; +2". Where an order's own status matters, the line says so. While
  one is out for delivery and the package isn't yet: "May hold 3 orders, 1
  out for delivery: …", and when only that package may hold it, every card
  shows the package as out for delivery: in doubt, it's coming now. An
  order that several packages may hold leaves them as they are. Once the
  package came, the orders whose own news didn't say they came read "May
  have held 2 orders, not confirmed: …", muted: in doubt, not delivered.
  Once one of them says it came, the line names only the others: "May have
  held 2 orders, 1 not confirmed: Mochila". The package's details
  list each order under **May hold**, right after the status, with its own
  status, and open its details: "Due the same day, so they may be in this
  package. They keep their own status." The order's details say "May be in
  this package: Correos Express …0011", which opens the package's. Where
  the package's question asks about an order, **Merge** and **Not this
  one** are on its line there, not again under **Possibly the same package
  as**. Once you answer, focus moves to the next line, or to the section's
  heading when none is left. Search still finds each order. The week keeps a delivered order in
  the box of a package that came with it, on that day.
- `sensor.parcels_arriving_today`, `sensor.parcels_delivered_today` and
  `sensor.parcels_in_transit` count the package once, and each entry of
  their `parcels` attribute has `may_hold_orders`, how many orders riding
  along it may hold, `may_hold_out_for_delivery`, how many of them are out
  for delivery, and `may_hold_not_confirmed`, once it came, how many of them
  didn't say they came. Once the package came, an order it may have held isn't
  arriving today, nor delivered unless its own news says so, but it's in
  transit, as its own status says: no order is in no count. The binary
  sensor and the **Expected today** condition answer as before: the
  package is there.
- [Assist](#assist), the LLM tool and `parcels.get_deliveries` tell the
  package once, with `may_hold_orders`, `may_hold_out_for_delivery` and
  `may_hold_not_confirmed`, and `may_hold` with the orders' names where
  item names are allowed. A
  package only expected that alone may hold an order out for delivery is
  told as out for delivery. Asked what's coming, an order its package may
  have held, not confirmed, is on its way, as the sensors count it.
- Parcels' **Out for delivery** and **Delivered** triggers don't run for an
  order riding along: the package's do, so an announcement speaks once. The
  events still fire for each order, with `rides_with` (see
  [Events](#events)).
- The [calendar](#calendar-on-your-phone) has no event for an order riding
  along today: the package's event says "May hold 2 Amazon orders", or
  "May have held 2 Amazon orders" once it came, and a calendar feed names
  them where item names are allowed.

Only today's orders ride along, and on the page a delivered one on the day
it came: tomorrow's stay on their own, as no package is out for them yet.
The next day, an order that didn't come has its own box again, late. An
order shows in a package's box only where that package shows: with a filter
that hides the package, on a Today card of a person it isn't for, or for a
package without a date, which **No date yet** lists, the order keeps its own
box. A private order rides along only for its owners. Everyone else, and
what everyone sees, as the sensors, the events, the triggers, the calendar
and the persistent notification, count it on its own, as before, and
nothing in a package's box, count or event tells of it.

**Amazon's shipments.** With the [Parcel app](#parcel-app), Parcels knows
when Amazon's tracking says each shipment reached the carrier and was
delivered, which repeats the carrier's scans to the minute. A carrier's
package carried a shipment when it was delivered at that minute (from a
minute before to two after) and one more of its news agrees with Amazon's:
a scan from 17TRACK or the Parcel app, or the carrier's first e-mail, sent
when the package reached it. The van leaving doesn't count, since a van
takes many packages, and when both name a place, it must be the same one.
When exactly one package agrees, the shipment joins it, marked as merged
automatically, with **Undo**; one package may carry several shipments. If
another guess already merged either of them, Parcels suggests it instead.
When several agree, Parcels doesn't guess: the shipment rides along with
them as above, and **Needs review** and the details suggest each, to merge
or rule out. A package delivered at another time didn't carry the shipment:
more than two hours apart by the carrier's scans, or more than two hours
before Amazon's delivery by the carrier's e-mails or your mark, which say
only that it had come by then. Parcels doesn't guess that package, the
shipment doesn't ride along in it, and **Merge with…** marks it. Parcels
never joins parcels you kept apart with **Not this one**.

A shipment still on its way can join its package too. Amazon's tracking
repeats the carrier's scans on the way, as when the package reached a hub
and left it. So a package carried a shipment that Amazon's tracking doesn't
show delivered yet when two of the package's scans, from 17TRACK or the
Parcel app, repeat two of the shipment's at two different times, each to
the minute as above. The van leaving, the carrier's e-mails, its
"information received", which two packages of one sender can share, and
times at midnight, which give only the day, don't count, and when both name
a place, it must be the same one. A package delivered more than two hours
before the shipment's latest news didn't carry it. Packages that travel
together share their scans, so the shipment joins the package, marked as
merged automatically, with **Undo**, only when it's the only package that
agrees and no other package of the same carrier repeats even one of the
shipment's scans; shops pack orders together, so the package may already
carry other shipments. Otherwise **Needs review** and the details suggest
each package that agrees, to merge or rule out.

One scan repeated to the minute is enough when Amazon's tracking and the
package name the same place, however each writes it ("(CO) C.O. VILALFA"
and "1234567 - (CO) C.O. VILALFA"), or when a shipment the package already
carries has that scan too, at the same place, and none of the shipment's
scans made while the package was being scanned is missing from the
package's. A place named by its city alone counts as any facility in it.
When Amazon's scan names no place, Parcels waits for the package's
delivery day, then suggests it, and joins them by itself a day after the
package came, when no other package was scanned within two minutes of that
scan, none of the shipment's scans is missing as above, and the shipment
has no news after the package came: Amazon's tracking can lag that long,
and until then the shipment keeps its own status. A scan a minute off is
no evidence. A
join that rests on one scan is undone, as **Undo** would, when one of the
shipment's scans turns out to be missing from the package, or the shipment
has news after the package came; any join is, when another package repeats
more of the shipment's scans.

A package carrying several orders is named by them, as "3 orders: Cabo
USB-C 2 m; Capa; +1", on the page, its Live Activity and its alerts; on
the lock screen the name fits in whole words, with the count of the other
orders always there. A private order never joins a package that isn't
private by itself, nor the reverse: only its owners are asked, and the
question says that merging makes the package private. **Undo all** on a
package takes out every shipment that joined it by itself; each one's own
**Undo** takes out only it. A shipment that **Undo** took out was told as part of the
package: that day, it starts no Live Activity and sends no alert of its own
until it has news of its own, from a carrier, Amazon or you. Its date, which
the Parcel app gives back after the Undo, is no news while it still
includes that day. It doesn't ride along with another package of the day,
as below, unless that package repeats one of its scans on the way:
everything on a van comes the same minute.

Short of such a link, Amazon's tracking still narrows the packages a
shipment rides along with, which merges nothing. When some of the day's
packages repeat its times as above, the van leaving apart, it rides along
only with those repeating the most of them, even if another package names
its shop. Otherwise the shop and the carrier decide, as above, but a
package delivered while Amazon's tracking still shows the shipment on its
way didn't carry it, once the Parcel app had shown that delivery: the same
read of the shipment, or an earlier one, showed another shipment delivered
with that package, their times agreeing as above, or news in Amazon's
tracking at least an hour after the package came. Parcel updates Amazon's
tracking on your phone (see [Parcel app](#parcel-app)), so the time of a
read alone proves nothing.

The same times narrow the suggestions and the guesses. When some packages
repeat a shipment's times, also packages still on their way,
**Needs review** and the details suggest the shipment only for those
repeating the most of them, and no guess by the shop and the dates, or the
day, merges it with another package. **Merge with…** marks the others
"Amazon's tracking points to another package" and lists them last, and, on
those packages, marks the shipment so. You can still merge them if you know
better. Narrowing never turns a suggestion into a merge.

A guess that merged a shipment and a package because the shop and the
dates, or the day, matched (see [What it does](#what-it-does)) is undone,
as **Undo** would, when Amazon's tracking rules that package out as above,
when exactly one other package agrees with the shipment's times as above
and the merged one doesn't, when another package repeats more of the
shipment's scans to the minute, when Amazon's tracking has news of the
shipment more than half an hour after the package came, or when the merged
package repeats none of its times and others do, even before the shipment
came. A guess about any shop's order, with Amazon's tracking or without, is
undone too when the shop's own e-mail says the order is out for delivery on
a later day than the package came, at least six hours after it; the e-mails
that name only that order leave with it. The two are then kept apart, and
the shipment joins, rides along or is suggested as above. The package
keeps its parcel and ID, the order leaving it, so devices told of the
package hear nothing new of it, and no `parcels_parcel_added` fires for
it. Your own merges,
merges of one order's e-mails, archived parcels and parcels you typed a
tracking number on stay as they are. While Amazon's tracking ties a package
to a shipment without joining them, as above, whether you're asked about it
or either is put away, neither the shop and the day nor a shop's relayed
news give that package another parcel, and no question lists it for one.

### Live Activities

[Live Activities](https://companion.home-assistant.io/docs/notifications/live-activities/)
put a parcel on the iPhone's lock screen and in the Dynamic Island, and update
it as the carrier sends news. With watchOS 11 or later, a paired Apple Watch
shows them in its Smart Stack.

To get them:

1. Update the Home Assistant companion app on each iPhone. In the iPhone's
   **Settings > Home Assistant**, allow **Live Activities**, and accept the
   app's one-time prompt when the first one arrives.
2. In the hub options, choose the **People to notify**. Their iPhones get Live
   Activities; their iPads and Android phones get one notification per parcel
   that's replaced on each key change (out for delivery, ready for pickup,
   delivered, delivery attempted, problem), and one per return pickup,
   outside [quiet hours](#quiet-hours) and with
   [buttons](#buttons-on-notifications).
3. Optional: run the **Test Live Activity** action (see
   [Actions](#actions)) to check an iPhone. The demo ends after a minute.
   With **Show delivery PINs on the lock screen** on, it lasts two minutes
   and shows the made-up PIN 4826 a few seconds after it starts.

How they behave:

- At the start time (08:00), each parcel expected today starts an activity:
  one with a single-day date, on the last day of its date range, or announced
  for today. Orders that ride along with a package don't. Until the cut-off, a
  parcel joins later in the day as soon as its date becomes today, on the same
  terms, or it goes out for delivery, becomes ready for pickup or its delivery
  is missed: it starts an activity, or the shared activity counts it. So a
  missed delivery that is a parcel's first news, as a registered letter's
  notice, reaches the phones as any missed delivery does; one that happened
  before the last cut-off, read for the first time later, stays quiet. Return
  pickups get theirs too (see [Return pickups](#return-pickups)).
- With more packages than the threshold (3) on one iPhone, they share one
  activity, such as "2 of 5 delivered · next: Amazon via DPD 13–14h", for the
  rest of the day. It names the next package's shop and carrier, or the one
  that's known. Orders that ride along with a package don't count, and the
  text ends with how many its packages may hold, such as "0 of 1 delivered ·
  Paack out for delivery · may hold 8 Amazon orders" (see
  [How the day is counted](#how-the-day-is-counted)); so does a package's own
  activity. Return pickups count, and the text counts them: "2 of 3
  delivered · 1 return pickup · next: Amazon via DPD 13–14h".
- Two packages of one shop and carrier that would read alike, as two
  Correos Express boxes for Amazon out for delivery together, end with the
  last five characters of their tracking numbers, as "Out for delivery ·
  Correos Express …00101", as the Parcels page writes them; so do iPad and
  Android notifications, the first package's replaced quietly when the
  second comes, and the persistent notification, where packages of one
  shipment delivered the same minute do too. The rest of a number never
  shows. Once they read apart, an activity drops it quietly.
- When an order joins a package or leaves it, by Parcels' guess, by your
  merge or by **Undo**, the package's notification on iPads and Android
  phones is replaced quietly with what it holds now, as an iPhone's
  activity updates. A change in how many orders it may hold waits for its
  next news.
- A parcel moved to a later day says so on its activity, which ends 30
  minutes later. Its news after that comes to the iPhone as a notification,
  as on an iPad, with the same text and sound, once; so does the news of a
  parcel that joins the day already expected on a later day, such as a
  missed delivery that is its first news, with a next attempt tomorrow
  ("Missed 14:07 · next attempt tomorrow"). A shared activity doesn't count
  a parcel expected on a later day: its news comes the same way, and the
  shared activity loses it silently.
- The icon and the progress bar take the color of the status: blue on the
  way, orange out for delivery, green delivered, purple ready for pickup,
  red for a failed attempt or a problem, and pink for a return pickup. The
  card stays dark, and the icon and the text still say the status. A shared
  activity takes the color of its most urgent package (out for delivery,
  then a problem, then a return pickup that waits, then a pickup), and turns
  green when all are delivered and the return pickups are done. Android
  notifications take the color too; iPad notifications have no color.
- The message always shows the time window, such as "Out for delivery
  13:00–14:00 · DPD". On the lock screen a countdown takes its place only in
  the last hour of the window (all of a shorter one), started by one silent
  update. A window with only an end ("by 14:00") counts down only while the
  parcel is out for delivery. A shared activity shows no countdown while one
  of its packages has a failed attempt or a problem, so its text says so
  ("2 of 5 delivered · 1 problem · next: Amazon via DPD 13–14h"), and a
  customs hold as one, "1 to pay customs", or "1 at customs" when nothing
  is asked or it's paid; a parcel's
  own activity keeps its countdown. No activity counts down while it shows a
  delivery PIN.
- Updates are sent only when something changes, and silently unless the
  status changed, as when only the number of orders a package may hold
  changes, or the parcel flips back (see below). A new activity's updates
  wait until the iPhone has told Home Assistant that it holds the activity,
  usually within seconds, and then the latest goes; sent earlier, an update
  would start a second activity. When that hasn't happened after 5 minutes,
  the key news comes as notifications meanwhile, as on an iPad.
- The text says what comes next. A pickup says where and until when, such as
  "Ready at Locker 12 · collect by Wed 24", with the pickup point's name up to
  its first comma. A missed delivery says when and what next: "Missed 11:20 ·
  next attempt Mon 22", or "Missed 11:20 · taken to Shop 7 · collect by Thu
  25" when the carrier took it to a pickup point, with "from tomorrow" before
  the last day when its notice says it can be collected only from then, as
  CTT's "a partir de amanhã"; so does the persistent notification. When the
  e-mail doesn't say
  when the carrier came, the time is the e-mail's, and says so: "Missed ·
  reported 11:50". A delivered parcel says where it was left when the carrier
  said so: "Delivered ✓ 10:25 · with a neighbour". iPad and Android
  notifications say the same.
- When newer news takes a parcel out for delivery or ready for pickup back
  to in transit (see **Statuses** in [What it does](#what-it-does)), its
  activity says what holds now, such as "Expected tomorrow · CTT", with an
  alert, as on every change of status. On iPads and Android phones, a new
  notification with the same text replaces the one that said it was out for
  delivery or ready for pickup.
- A parcel that flips back and forth alerts only for its first change: news
  that brings back a status the parcel left less than 15 minutes before,
  such as out for delivery again after a step back to in transit when the
  carrier's e-mails and 17TRACK disagree, changes its activity silently
  until its status changes again. Here a status counts together with whether
  the parcel is expected today or on a later day: a step back to in transit
  that also moves the parcel to a later day alerts, though it was in transit
  for today a moment before. Its notifications come as passive ones on iPads
  and iPhones, and Android phones replace theirs without a sound while it
  still shows. A shared activity changes silently when that's all that
  changed. An activity's start, a delivery and undoing a delivery marked by
  hand alert as usual (see below for notifications). So does the first news
  a device gets of a parcel that day, as on a device of someone just added
  to the people to notify, or when a private parcel made public joins a
  shared activity.
- With **Show delivery PINs on the lock screen** on, a parcel's activity
  shows its delivery PIN or pickup code while it's out for delivery or ready
  for pickup: the status takes the first line and the PIN leads the second,
  such as "Out for delivery" and "PIN 4826 · 13:00–14:00 · DPD". How many
  orders the package may hold stays at the end, after the PIN. A code
  longer than 20 characters isn't shown, nor a pickup code once the parcel
  has left its pickup point, such as for a delivery home (see **Statuses**
  in [What it does](#what-it-does)). A shared activity shows the PIN of
  the package it names next when that one is out for delivery. Otherwise, when
  exactly one of its packages is ready for pickup, it shows that package's
  pickup code with the pickup point's name, such as "PIN 59031 · Locker 12";
  with two or more, none. Activities start, and restart after 7.5 hours,
  without the PIN: it follows in a silent update once the iPhone has told Home
  Assistant that it holds the activity. Parcels checks 5, 20 and 80 seconds
  after the activity starts or alerts that the parcel is out for delivery or
  ready for pickup, then every 5 minutes. Turning the option on or off changes
  running activities silently. See [Privacy and safety](#privacy-and-safety)
  for where the PIN shows.
- Tapping a parcel's activity or notification opens its details on the
  Parcels page, and a return pickup's opens the return's; the shared
  activity opens the week.
- A delivered parcel shows "Delivered ✓" with the time when it's known, and
  its activity ends 30 minutes later. So does a shared activity once every
  package is delivered ("3 of 3 delivered ✓") and its return pickups are
  done. Undoing a delivery marked by hand brings the activity back with the
  parcel's earlier status, also once it ended, and alerts, as the delivery
  did. On iPads, Android phones and iPhones whose activity you dismissed,
  the earlier status comes as a notification without a sound, such as "Out
  for delivery · DPD", replacing the one that said "Delivered". When it's no
  key news, such as "Expected today · DPD", only a notification that said
  "Delivered" is replaced. News after it alerts as usual, as does a new
  delivery. The same goes when a delivery is taken back otherwise, such as
  by undoing the merge that brought it.
- A delivery that Parcels only inferred, such as from another package of the
  same shipment (see [What it does](#what-it-does)), shows "Probably
  delivered", without a time, and alerts no one: the activity changes
  silently and ends 30 minutes later, and iPads and Android phones get no
  notification. Undoing it is silent too while the activity shows; once the
  activity ended, undoing it starts the activity again, with the start
  alert. When the carrier then reports the delivery, it alerts while the
  activity still shows, as "Delivered ✓" with its time, and iPads and
  Android phones get their notification.
- A shared activity counts an inferred delivery apart, as "2 of 3 delivered ·
  1 probably", and a day whose last packages were only inferred isn't done:
  there's no check mark, and the activity keeps showing. The carrier's report
  then alerts, as "3 of 3 delivered ✓", and the activity ends 30 minutes
  later. If no report comes, it ends at the cut-off, or when it would restart
  after 7.5 hours (see below): a restart would alert with nothing new.
- When Parcels joins a shop's parcel with the carrier's package as the
  shop's relay (see **Each parcel once** in [What it does](#what-it-does)),
  the joined parcel takes the place of both. Its activity keeps the title
  it started with, the shop's or the carrier's name, and its text names the
  other one. What a device heard of either parcel isn't news again: the
  change comes without a sound, an iPhone's second activity for the other
  parcel ends, and iPads and Android phones keep one notification, the
  joined parcel's. When the join gave the carrier's package the shop's
  name, as when the carrier's e-mail came first, that notification comes
  again without a sound, with the shop's name. Until they join, they're two
  parcels, so a delivery each told before the join alerted on its own (see
  [Events](#events)).
- What Parcels changes as it starts after an update, as when it joins a
  shop's parcel with its relay or places a release's e-mails again (see
  [Troubleshooting](#troubleshooting)), comes without a sound to the
  devices that heard of the parcel that day, as a parcel that flips back
  does (see above), a delivery or its undo included. A join is handed over
  as above. A device's first news of a parcel that day still alerts, and
  so does an activity that starts, since iOS can't start one silently.
- Apple ends activities after 8 hours, so an undelivered parcel's activity,
  or that of a return pickup still waiting, is restarted after 7.5 hours,
  unless you dismissed it. The new activity plays the start alert once,
  because iOS doesn't let a new activity start silently.
- An activity you dismiss (swipe away on the lock screen) stays dismissed for
  the rest of the day: Parcels sends it nothing more and doesn't start it
  again. Its parcels' key news (out for delivery, ready for pickup, delivered,
  delivery attempted, problem) then comes to that iPhone as notifications, as
  on an iPad, except news that one of the iPhone's activities already showed
  that day, unless the parcel's status changed since: out for delivery again
  after a missed delivery is news. That includes the news of a parcel moved
  to a later day, such as "Missed 12:30 · Expected tomorrow · CTT", unless an
  activity showed the missed delivery: the move alone isn't news. A
  notification that no longer holds is replaced, as on an iPad (see above).
  A shared activity works the same way for all its packages; a return
  pickup's activity stays dismissed too, without notifications.
  Turning the **Live Activities** switch off and on again brings dismissed
  activities back, as does an iPhone that stops being notified and is
  notified again.
- At the cut-off (22:00) the remaining activities end. Undelivered parcels stay
  in the persistent notification.
- The start time and the cut-off are in Home Assistant's time zone. Change
  it under **Settings** → **System** → **General** and the day follows within
  seconds: moving east past the start or the cut-off starts or ends the
  activities at once.
- Apple limits how often activities can start remotely, so a parcel starts
  about once per iPhone and day. Parcels remembers what it sent, so a restart
  of Home Assistant neither ends nor duplicates an activity.

The **Live Activities** switch turns all of this off and on. Turning on **Test
mode** sends them to the **Test device** only, which is useful for the first
days.

### The persistent notification

From the start time until the next morning, a persistent notification in Home
Assistant (`parcels_today`) lists the day's parcels with their shop, carrier,
status and time window, and links to the Parcels page. It also gives the
pickup point and the last day to collect, the time of a missed attempt and
what comes next, and where a delivered parcel was left, such as "Delivered
10:25 with a neighbour ✓". A delivery that Parcels only inferred reads
"Probably delivered", without a time. Packages of one shipment with the same
status share a line, with their count ("4 packages"); delivered
ones keep their own line, with the time when it's known. Orders that ride
along with a package aren't in the count: a shop's orders that the same
packages may hold share a line, such as "Amazon · 2 orders · Possibly in a
package from CTT Expresso". Private parcels are only counted, private
orders too: those don't ride along there, so nothing tells of them.
A parcel that your merge moved to another day leaves it, as one that new
rules of a release moved: nothing was delayed, so it doesn't read "Moved
to tomorrow". Parcels ready for pickup stay in it
for up to a week, and so does a missed delivery the carrier took to a point:
on the day of the miss it's that day's news, "Delivery attempted 14:09, taken
to Loja CTT Exemplo, collect by Mon 28 Dec"; the following days, while it
waits there, a pickup as the Parcels page says it, "Waiting for pickup at
Loja CTT Exemplo, collect by Mon 28 Dec", with "from tomorrow" while it can't
be collected yet. The day's return pickups follow the parcels (see
[Return pickups](#return-pickups)). The **Daily notification** switch turns
it off and on.

### Return pickups

A return whose carrier comes for it today shows like a delivery, on the
devices of the people to notify who may see it:

- From the start time, or as soon as an e-mail sent after it sets its pickup
  for today, each iPhone gets a pink Live Activity. Its title is the shop, or
  the carrier when no shop is known, and its text says "Return pickup today ·
  CTT", with the carrier unless it's the title. With **Show item names on the
  lock screen** on, the first item follows ("· Wool hat +1 more"). iPads and
  Android phones get one notification instead.
- The carrier may come early, so a return whose pickup was set for today
  before the start time starts its activity, and its iPad and Android
  notification, only until 15 minutes after the start time. If Home Assistant
  was down then, or Parcels was updated later that day, it starts none that
  day; the Parcels page and the persistent notification still list it. What
  counts is when the e-mail was sent, not when Parcels read it, so one read
  late, such as when a mailbox is added, starts nothing either. To start its
  activity anyway, select **Mark picked up** and then **Undo**.
- The persistent notification lists it after the parcels ("Example Shop ·
  CTT · Return pickup today") and counts it in its title ("2 parcels and 1
  return pickup today").
- Once the carrier has it, select **Mark picked up** in the return's details
  on the Parcels page, or call `parcels.mark_return_picked_up`, also from an
  automation. Anyone who can see the return can, not only administrators.
  The activity then says "Return picked up ✓ 10:12" and ends 30 minutes
  later, and the persistent notification says "Return picked up 10:12 ✓".
  To take that back, select **Undo** in its details (until the day is over)
  or call `parcels.undo_return_picked_up`; the activity starts again if it
  had ended, unless you had dismissed it.
- When the shop says that the return arrived, the activity says "Return
  picked up ✓" and ends 30 minutes later. A return whose pickup moves to
  another day, or that's removed, ends at once, and one marked picked up
  before the start time starts nothing until someone takes that back.
- Return pickups count towards **Combine Live Activities above**. A shared
  activity counts them in its text and its progress ("2 of 3 delivered · 1
  return pickup · next: Amazon via DPD 13–14h"), and a marked one as done
  ("1 return picked up ✓").
- A return of a private parcel shows only on its owners' devices, never with
  its items, and the persistent notification only counts it ("+1 private
  return pickup").

Tapping the activity or notification opens the return's details. Return
pickups are also in `calendar.parcels`, but not in the sensors. The **Live
Activities** switch turns their activities and notifications off and on,
like the parcels'.

### Heads-up the evening before

With **Heads-up the evening before** on (see [Options](#options)), the
phones of the people to notify get one notification at the heads-up time,
19:00 unless you change it, when parcels are expected tomorrow:

> **Arriving tomorrow**
> Zalando 09:00–12:00, Amazon (2) and Leroy Merlin (next attempt) are
> expected tomorrow.

- Only a real expected day counts: one a shop, a carrier, 17TRACK or the
  Parcel app gave for tomorrow, or a carrier's next attempt after a missed
  delivery. A range of days, an [estimate](#estimated-delivery-days) and the
  day a parcel was handed over to another carrier don't.
- It names the shops, or the carriers when no shop is known; with more than
  5, the first 4 and "and 2 more" (or how many remain). Packages of one
  shipment count once.
- It goes once per device and evening. When the first parcel for tomorrow
  becomes known after the heads-up time, it goes then, until
  [quiet hours](#quiet-hours) start; none goes when nothing is expected
  tomorrow. About a single parcel, it has
  [buttons](#buttons-on-notifications).
- It comes quietly to a phone that heard an alert from Parcels in the last
  2 minutes, as the evening's
  [reminders to collect](#reminders-to-collect-and-to-pay) at the same
  time do: at the heads-up time, a phone hears one alert.
- Private parcels count only on their owners' devices, and muted ones not
  at all. Tapping it opens the Parcels page.
- `switch.parcels_live_activities` turns it off and on, with the other phone
  notifications. Turned back on after the heads-up time and before quiet
  hours start, it sends the evening's heads-up at once.

### Reminders to collect and to pay

With **Remind of pickups and customs** on, as it is unless you turn it off
(see [Options](#options)), the phones are reminded of a parcel's deadlines:

> **Collect by tomorrow**
> Your Zalando parcel waits at Cacifo InPost LIS01M until tomorrow
> (typical).

- **Pickups**: a parcel waiting at a pickup point with a last day to
  collect it, from the carrier's e-mail or typical (see [Pickups](#pickups)),
  gets "Collect by tomorrow" the evening before, at the heads-up time, and
  "Last day to collect" on the last day, at the start time,
  [time-sensitive](#time-sensitive-notifications). At a counter that asks
  for an ID, named as such, they add "Bring an ID.". A parcel whose carrier
  documents no time gets none: its details say to collect it soon.
- **Customs**: a parcel that customs hold until something is paid gets "Pay
  customs", as "Your AliExpress parcel waits at customs: €6.75 to pay by
  Wed 8 Jul (typical).", within 2 days of the notice that asked, except on
  a phone that the parcel's Live Activity or notification told of the hold
  that day, which says so itself; and again at the start time 2 days
  before the last day to pay, as CTT reminds you. A hold on a parcel
  already shown with a problem, or as held at customs with nothing to pay,
  brings no news of its own, so the iPads and Android phones, whose
  notification still says what they were told, get it as Parcels learns
  of the request; so do they with problems muted (see
  [Muted statuses](#muted-statuses)), which keep the hold's news from them.
  Without a payment page, it says to pay through the carrier's official
  site or app.
- **Once a day**: a parcel gets at most one reminder of each kind a day
  saying the same, so a hold learned of 2 days or less before its last day
  to pay gets one "Pay customs".
- **When**: outside [quiet hours](#quiet-hours): what they hold goes as they
  end, while it still holds, except the evening reminder, which doesn't go
  when the heads-up time falls in them. The options don't allow that while
  the reminders are on; it can happen with options saved before 0.5.0 until
  you save them again. When quiet hours end after the start time, the
  morning reminders go as they end. A reminder missed while Home Assistant
  was down goes when it's back, that day. A reminder comes a few seconds
  after its moment, after the parcels' own news of that moment.
- **One alert**: a reminder comes quietly to a phone that heard an alert
  from Parcels in the last 2 minutes, as from the
  [heads-up](#heads-up-the-evening-before) or another reminder: at the
  heads-up time a phone hears one alert. So a parcel ready on its last day,
  or after the heads-up time the evening before, alerts once, with its news
  or on an iPhone its Live Activity's start, and its reminder comes after
  it, quietly. "Last day to collect" stays time-sensitive, and alerts, when
  nothing told the phone of its parcel that day, so that it shows through a
  Focus.
- **Who**: the phones that get Parcels' notifications, as the other
  reminders; a private parcel's, its owners' only. Never for a muted shop's
  or carrier's parcel, an archived one, or while
  `switch.parcels_live_activities` is off: turned back on, it sends what's
  due then.
- **Taken off**: a parcel's newer reminder replaces its earlier one, and its
  reminder leaves the phones once the parcel was collected, left its point,
  was paid for, or was muted, archived or removed. One whose point, last
  day or amount changed leaves at once: as when a parcel moves to another
  point, the new one comes at its own moment, that evening too if it's
  still before quiet hours; changed back the same day, the one that holds
  comes again. A reminder muting took off doesn't come back
  when the shop or carrier is unmuted: the parcel's next one comes at its
  own moment.
- They have [buttons](#buttons-on-notifications), and tapping one opens the
  parcel's details. The hub's diagnostics count the reminders sent
  (`deadline_reminders`).

### Muted shops and carriers

Parcels from a shop in **Muted shops**, or carried by a carrier in **Muted
carriers**, start no Live Activity and send no phone notification, no
[alert](#needs-attention), no heads-up, no
[reminder to add a tracking number](#shipped-without-a-tracking-number)
and no [reminder to collect it or pay its customs](#reminders-to-collect-and-to-pay).
Muting one ends its Live Activity and takes its notifications off iPads,
Android phones and iPhones. They still show on the Parcels page, in the
persistent notification, in the sensors and in the calendar, and their
return pickups and [return reminders](#return-windows) still go. A parcel's
shop is the one Parcels shows for it; a marketplace seller counts too. A
shop is muted by its name or website, whatever the case or accents and in
any script: "Amazon.es" and "www.amazon.es" mute Amazon.

Unmuting brings back what's current, not what the parcel got while muted.
A parcel the phones already knew comes back quietly with its latest news,
but iPhones restart its activity with a sound and Android may sound once:
iOS can't start an activity silently, and Android holds back the sound only
of a notification that still shows. One delivered while muted starts no
activity: an iPhone gets the delivery as a notification, quietly from the
start time to the cut-off. A parcel first heard of while muted arrives as
new news, with its sound, and a still-fresh alert can go once.

### Muted statuses

News of a status in **Muted statuses** (see [Options](#options)) sends no
notification to iPads, Android phones and iPhones without the parcel's Live
Activity. The statuses whose news notifies can be muted: out for delivery,
ready for pickup, delivered, delivery attempted and problem; ordered,
shipped and in transit send no notification of their own. Live Activities
still show it, and [alerts](#needs-attention), the
[heads-up](#heads-up-the-evening-before) and reminders still go. What a phone
was told of the parcel before goes, as it no longer holds, and the next
status that isn't muted notifies as usual. A status unmuted while a parcel
holds it brings its news back, quietly on iPads and iPhones; an Android
phone may sound once, as Android holds back the sound only of a
notification that still shows.

### Quiet hours

During quiet hours, Parcels' phone notifications wait: news of a parcel on
iPads, Android phones and iPhones without its Live Activity,
[alerts](#needs-attention), the [heads-up](#heads-up-the-evening-before),
[return reminders](#return-windows),
[reminders to add a tracking number](#shipped-without-a-tracking-number) and
the replies to [buttons](#buttons-on-notifications). Only quiet hours hold
them back; Live Activities keep their own start and cut-off times. So a
parcel's news reaches:

- **iPads and Android phones** whenever it's outside quiet hours, also
  before the start time and after the cut-off.
- **iPhones** through the parcel's Live Activity from the start time to the
  cut-off, during quiet hours too, and as a notification when the activity
  can't show it, as after the user dismissed it, outside quiet hours; once
  a Live Activity shows the parcel, that notification goes. From
  the cut-off, once their activities end, as notifications until quiet
  hours start. Before the start time, a delivery, which no Live Activity
  shows, comes as a notification, outside quiet hours or as they end: the
  Live Activity brings the rest of the day's news as it starts.

Alerts, the heads-up, reminders and the replies to buttons reach every
phone outside quiet hours.

They run from **Quiet hours start** to **Quiet hours end**, through
midnight: from the cut-off to the start time, 22:00 to 08:00 by default,
unless you set them, as notifications waited before 0.4.0. Saved as the
options show them while unset, they stay unset, and go on following the
cut-off and the start time. 00:00 to 00:00 is none. When they end, what
still holds goes, also what they held before midnight: a parcel that went
out for delivery and was delivered during them gets one notification, that
it was delivered, on iPhones too, as no Live Activity shows it. They release
it once, as they end: last night's delivery e-mail read after that reaches
no phone, and the Parcels page shows it. A missed delivery during them,
since the last cut-off, reaches every phone once they end and the day has
started, also when the parcel is then expected another day. A
correction that morning of a delivery they released, by **Undo** or by the
carrier, reaches no phone when it takes the parcel back to in transit on
another day. One that makes it a missed delivery with a new day replaces it
quietly on every phone, iPhones included. One that brings it back to today,
or makes it a missed delivery without a new day, replaces it quietly on
iPads and Android phones, and on an iPhone the parcel's Live Activity takes
its place, with the alert every start has, as iOS can't start one quietly.
Live Activities keep their own start and cut-off times, and the persistent
notification in Home Assistant doesn't wait. The heads-up time must be
outside quiet hours.

**One alert as they end.** In the first 2 minutes after quiet hours end, the
first of what they held alerts each phone, and the rest comes quietly,
without a sound or a banner and not time-sensitive: the parcels' news,
alerts, the heads-up, reminders and the [doorstep's](#at-the-door), also
when several come at the same moment. When an iPhone's Live Activities start
then, as they do when quiet hours end at the start time, they start first:
each start is an alert, one for each activity that starts, as iOS can't
start one quietly, and everything held then comes quietly. Time-sensitive
news keeps its level, so each parcel out for delivery that quiet hours held
alerts, and so does news of what happened after they ended, such as a parcel
going out for delivery a minute later, and the answer to your own reply to a
reminder. So does each "Last day to collect", except where its parcel's own
news or Live Activity told the phone that day (see
[One alert](#reminders-to-collect-and-to-pay)).

On Android, what comes quietly comes on its own notification channel,
**Parcels (quiet)**, of low importance: in the notification list, without a
sound or a pop-up, also when it's new. The Home Assistant app gives a
channel the importance of the first notification on it, and Parcels can't
change it after that; you can, in the phone's notification settings for the
Home Assistant app. Parcels' quiet updates of a notification, such as a flip
back, come on its usual channel, quiet while the notification they replace
still shows; a customs hold's change, such as "Customs paid", comes on
**Parcels (quiet)**.

### Time-sensitive notifications

News that matters today is time-sensitive: a parcel out for delivery, or one
ready for pickup, or missed, whose last day to collect is today, as the
carrier's e-mail gave it, and the reminder on a parcel's last day to collect
it (see [Reminders to collect and to pay](#reminders-to-collect-and-to-pay)). On iPhones
and iPads it shows through a Focus, and may be announced. An Android phone
gets it with
[high priority](https://firebase.google.com/docs/cloud-messaging/android-message-priority),
which wakes it even after a long while asleep, and a phone that's off or
without a connection gets it when it's back; Do Not Disturb still silences
it, as it does the Home Assistant app's other notifications. Each person can
turn time-sensitive notifications off for the Home Assistant app, in the
iPhone's or iPad's **Settings > Notifications > Home Assistant**. News that
comes quietly, such as a step back that flips back, is never time-sensitive.

### Buttons on notifications

Parcels' notifications have buttons, three at most, as Android shows no
more, in the same order on iPhones, iPads and Android phones. An Apple Watch
shows an iPhone's notifications with their buttons when the Home Assistant
Watch app is installed. Live Activities can't have buttons: tapping one
opens the Parcels page.

| Notification | Buttons |
| --- | --- |
| Out for delivery | Mark delivered · Track live, else Open tracking · Not mine |
| Ready for pickup | Picked up · Open tracking · Not mine |
| Delivered | Not mine · Open order · Mute this shop |
| Delivery attempted | Manage delivery, else Open tracking · Mark delivered · Not mine |
| Problem | Manage delivery, else Open tracking · Open order · Not mine |
| Late, window missed, no news ([alerts](#needs-attention)) | Mark delivered · Manage delivery, else Open tracking · Open order |
| Delayed ([alert](#needs-attention)) | Manage delivery, else Open tracking · Open order · Not mine |
| [Heads-up](#heads-up-the-evening-before) about one parcel | Manage delivery, else Open tracking · Open order · Mute this shop |
| [Return reminder](#return-windows) | Open order |
| Problem, held at [customs](#customs-and-import-fees) until paid, and its [reminders](#reminders-to-collect-and-to-pay) | Pay customs, else Open tracking · Open order · Not mine |
| [Collect by tomorrow, Last day to collect](#reminders-to-collect-and-to-pay) | Picked up · Open tracking · Not mine |
| [The doorbell's question](#at-the-door) | Delivered · Not yet |
| [Nobody's home](#nobody-home) | Manage delivery, else Open order · Mute this shop |
| [Doorbell rang. Nobody's home.](#nobody-home) | Manage delivery, else Track live, else Open tracking, else Open order |

A button shows only when it has something to do: a page for the parcel (see
[Links to the carrier and the shop](#links-to-the-carrier-and-the-shop)),
**Open order** only on the phones of the parcel's owners, or of
administrators when it has none, and **Mute this shop** only on
administrators' phones, never for a private parcel. Reminders to add a
tracking number keep their own buttons.

- **Mark delivered**, or **Picked up** for a parcel ready for pickup and on
  the reminders to collect one, marks the parcel delivered, as the Parcels
  page does; **Undo** in its details
  takes it back. The phone that tapped hears of the delivery quietly, the
  others as usual.
- **Not mine** archives a parcel that isn't for this home: its notifications
  leave every phone, news doesn't bring it back, and it leaves the week's
  days, **Active**, **Needs attention**, `calendar.parcels`, the phone
  calendars and returns: it has no return window, so it counts in no
  sensor and sends no return reminder. While it would be in the week shown, or, without a date, in
  this week, a line under the week names it: "Not for this home: Example
  Shop". Select its name to open its details, which say so, with **Undo**,
  which brings it back, as `parcels.unarchive` does. Merged with one of your
  parcels, by hand or as Parcels joins their e-mails, it keeps the merged
  parcel archived as not for this home: bring that back the same way. A
  parcel brought back comes back with its latest news, as an unmuted one
  does: quietly on iPads, while an iPhone starts its Live Activity again
  with its usual sound and an Android phone may sound once. One delivered
  meanwhile starts no Live Activity: an iPhone gets the delivery as a
  notification, quietly from the start time to the cut-off.
- **Mute this shop** adds the parcel's shop, or its marketplace seller, to
  **Muted shops** (see [Muted shops and carriers](#muted-shops-and-carriers));
  remove it there to unmute.
- **Manage delivery**, **Track live**, **Open tracking**, **Open order** and
  **Pay customs** open the carrier's or the shop's page. DHL's and FedEx's
  **Pay customs** opens the parcel's details instead, where their page is,
  as its link carries the notice's own token; CTT's opens its portal.
- **Delivered**, on the doorbell's question, marks the parcel delivered at
  the time of the ring, with **Undo** in its details; **Not yet** changes
  nothing (see [At the door](#at-the-door)).

Mark delivered, Delivered, Not mine and Mute this shop need the phone
unlocked, on Android from Android 12; Not yet doesn't. A button works for a day, once, for its user, on
any of their phones, while they may still see the parcel, as on the Parcels
page; muting needs an administrator. A tap once the parcel's status
changed, a second tap, or a tap once the button expired changes nothing and
says so in the notification's place, quietly, as "Already delivered.
Nothing changed."; the same tap within two minutes, as when a phone sends
it twice, says nothing, nor does a tap during quiet hours.

### At the door

Choose **Doorbells**, **Door sensors** or **Package cameras** in the hub's
options, and Parcels notes what they see near a delivery. With none chosen,
nothing is watched.

- **Doorbells** are event entities of the doorbell device class, such as
  DoorBird's, UniFi Protect's or Reolink's: any of their events counts.
- **Door sensors** are binary sensors, such as a mailbox sensor: turning on
  counts, not coming back from unavailable.
- **Package cameras** are event entities whose event types include
  `package`: only a package detection counts. The options offer only those,
  and name a camera chosen before that no longer detects packages. A camera
  that detects packages with a binary sensor can be a door sensor.

Parcels' own entities, such as **Delivery today**, aren't offered and never
count: they'd note its own deliveries.

An event more than 2 minutes old when it shows, as one restored at a
restart, doesn't count.

**Which parcels.** A ring counts for each parcel still to come that day, as
the sensors and Live Activities count them: on the last of its expected
days, on the day of its next attempt, or out for delivery since that day.
It counts within 30 minutes of the parcel's time window; while it's out for
delivery, until the end of the day; and otherwise between the start time
and the cut-off. Archived parcels don't count. The doorbell can't tell
which parcel came, so each of them gets the note.

**The note.** Each such parcel's timeline gets a note, "Doorbell rang",
"Package seen" or "Sensor triggered", with its time, from Home Assistant.
Rings within 10 minutes of a note of the same kind, before or after it,
make no other, and the note keeps the first ring's time, as a ring may
arrive late. A note is never a status: it changes no expected day, alert,
merge or Live Activity. A parcel keeps its newest 20 notes. On the
timeline, notes show lighter than statuses, and one day's notes of one kind
between two statuses make one row, as "Doorbell rang 3 times" with the
first and the last time.

**The question.** For a parcel without carrier tracking, which neither
17TRACK, the Parcel app nor the carrier's own e-mails follow, as one that
Amazon's own drivers or a shop's own transport bring, the phones that get
its notifications ask:

> **Doorbell rang at 14:46**
> Did the Leroy Merlin parcel arrive?

- **Delivered** marks it delivered at the time of the ring, as **Mark
  delivered** does, with **Undo** in its details. It needs the phone
  unlocked.
- **Not yet** changes nothing.

It asks once per parcel a day, one notification per parcel, grouped
together; never for a muted shop's or carrier's parcel, nor while phone
notifications are off. With **Show item names on the lock screen and in
calendars** on, the items show on a second line. Only the first of a ring's
notifications alerts a phone; the others, and any that come within 2
minutes of another alert from Parcels, come quietly. During quiet hours it
waits for their end, and goes then while the parcel is still to come:
"Doorbell rang yesterday at 23:30". Once the parcel is no longer to come, as
when someone answered **Delivered**, or its shop or carrier is muted, the
question leaves every phone, as it does two days after the ring. It's asked
the same whoever's home; while nobody's home, its title says so (see
[Nobody home](#nobody-home)).

A ring, a sensor or a camera never marks a parcel delivered by itself.

### Nobody home

Turn on **Alert when nobody's home**, and when a parcel is coming while
everyone who counts is away, the phones that get its notifications say so:

> **Nobody's home**
> Your Amazon parcel is out for delivery with CTT Expresso.

with **Manage delivery**, else **Open order**, and **Mute this shop**.

- **Who counts**: the people chosen in **People who count for nobody home**,
  or everyone when none are, children included. A person is away only when
  their state is known and isn't home: someone whose state is unknown or
  unavailable may be home, so there's no alert. People removed since don't
  count, and with no person in Home Assistant there's never an alert.
- **When**: a parcel still to come today goes out for delivery while nobody's
  home, or everyone leaves while it's out for delivery; or its time window
  starts while nobody's home: "Your Amazon parcel is expected 14:00–16:00
  with DPD." Leaving during a window alerts only once the parcel is out for
  delivery. A window that started during quiet hours counts as they end,
  by who's home then.
- **How often**: once per parcel a day, outside quiet hours; what they held
  goes as they end, if it still holds. Never for a muted shop's or carrier's
  parcel, nor while phone notifications are off. Out for delivery, it's
  time-sensitive. It leaves the phones once the parcel is no longer to come
  or its shop or carrier is muted, as with **Mute this shop** on it, and
  the next day.
- **One alert**: as a parcel goes out for delivery, its news comes first,
  with its alert, and "Nobody's home" comes a few seconds later, quietly:
  on an iPhone after its Live Activity's update or start. The alert comes
  quietly to any phone that heard an alert from Parcels in the last 2
  minutes.
- **Which phones**: those that get the parcel's notifications, as for its
  news, also of people who don't count for nobody home.

With doorbells, sensors or cameras chosen, a ring while nobody's home asks
its questions with "Doorbell rang at 14:46. Nobody's home." as their title,
and, once per ring, says so of the other parcels of the day it counts for,
those with carrier tracking or already asked about:

> **Doorbell rang. Nobody's home.**
> It may be your Amazon parcel, out for delivery with DPD (+1 more).

with that parcel's link. During quiet hours that alert doesn't go, and the
questions wait for their end, as any do, without saying nobody was home. It
leaves the phones once the parcel it names is no longer to come or muted,
and the next day; a later ring's alert takes its place.

Parcels keeps no location, and nothing it stores depends on whether anyone
is home (see [Privacy and safety](#privacy-and-safety)). So the alerts, and
their buttons, are kept in memory only: after a restart, one already sent
that day may come again, in the earlier one's place, and **Mute this shop**
on one sent before the restart does nothing.

## Needs attention

A parcel on its way needs attention when:

- **its delivery window was missed**: it was expected today in a time
  window that ended 30 minutes ago;
- **it's late**: its expected day (the last, for a range) has passed, or a
  missed delivery or a problem without a new date is from an earlier day. A
  customs hold isn't late: it says what it asks (see
  [Customs and import fees](#customs-and-import-fees));
- **there's no news**: it shipped, with no expected day, and has had no
  news for 4 working days, 3 with Amazon or Paack, 7 with Asendia, Cainiao
  or YunExpress. Working days are Monday to Friday, minus Home Assistant's
  country's public holidays, as for [Return pickups](#return-pickups). Only
  parcels that a carrier's e-mails,
  17TRACK or the Parcel app follow count: a shop says nothing between
  shipping and delivery;
- **it's delayed**: its newest news is a delay notice.

Parcels waiting at a pickup point, delivered, returned, cancelled or
archived need nothing. The Parcels page shows why on the parcel's box and at
the top of its details, counts them under the week's title, and lists them
under **Needs attention** (see [The Parcels page](#the-parcels-page)).
There, the week says how many more need attention in a later week, as "1
more in a later week", with a link to the first such week.
Someone else's private parcel says only that it's late or missed its
window.

With **Alerts for parcels that need attention** on (see [Options](#options)),
the phones of the people to notify also get a notification, such as "Parcel
late: Example Shop was expected yesterday and hasn't arrived.", or "No news
of a parcel: No news from DPD about Example Shop for 5 working days.". There's
one per change, such as a new expected day or new news, only outside
[quiet hours](#quiet-hours) and while `switch.parcels_live_activities` is
on: one found during them waits for their end, unless it's old by then. A
parcel's newer alert replaces its earlier one, and its alert goes once the
parcel needs nothing. Tapping it opens the parcel's details; its
[buttons](#buttons-on-notifications) mark it delivered, manage the delivery
or open the order. A missed
delivery or a problem isn't alerted again as late: its own notification
told it. Neither is a time window that had already ended when the news
giving it came, as in an "out for delivery" e-mail sent after its window
ended (or a tracker's first news after it): its Live Activity told it. A delay notice's alert says when the parcel is now
expected only when the notice gives that day; one without a new day
drops the parcel's time window, which the delay put off. A delay notice for
a parcel that was out for delivery that day isn't alerted: its Live
Activity already steps back. Orders of one shop late since the same day,
without tracking numbers, and packages of one shipment, share one alert,
"3 Amazon orders late: They were expected yesterday and haven't been
confirmed.", adding "They may have come in yesterday's package." when a
package that came may have held them: each phone counts only those it may
show, and the alert shrinks without a sound as they come, or goes. With
**Show item names on the lock screen** on, it names two of them, by their
items or what the Parcel app calls them: "Cabo USB-C 2 m, Capa +1. They
were expected yesterday …". A merge you make, or its **Undo**, alerts
nothing: a parcel late since before isn't alerted again because it joined
another. A private parcel alerts its owners only, and
[muted](#muted-shops-and-carriers) parcels alert no one.

## Estimated delivery days

A parcel on its way without an expected day may get an estimate from the
deliveries Parcels saw: how many working days each took, from the first news
that it left to its delivery, among the parcels of the same shop and
carrier, else of the carrier, else of the shop; for a parcel only ordered,
from its order, among the shop's parcels. It takes at least 3 deliveries,
the newest 20, and gives the days that the middle half of them took.
Deliveries that Parcels inferred, private parcels and deliveries that took
more than 30 working days don't count.

An estimate shows only on the Parcels page, as "Estimated Fri 11 Dec – Mon
14 Dec", with where it comes from, as "From 6 earlier deliveries by DPD from
this shop, which mostly took 2–4 working days after shipping." It never
starts a Live Activity, the persistent notification or an alert, never
makes a parcel late, and isn't in the sensors or the calendar. Someone
else's private parcel shows none.

## Return windows

A delivered parcel's details on the Parcels page show its last day to
return it, as "Return by Sat, 12 Dec 2026 · 3 days left", until that day
has passed:

- the day its shop's e-mail gives ("You can return it until 12 December",
  "Rücksendung bis zum 12.12.", "Pode devolver até 12 de dezembro"), or its
  number of days ("You have 30 days to return it", "no prazo de 30 dias"),
  counted from the delivery; of several, the longest, the shop's own
  guarantee rather than the legal minimum. At Amazon, its e-mail's number
  of days never ends the window before the typical one below;
- otherwise a typical window, which says "Typical for this shop; its own
  terms decide.": 14 days from the delivery, the EU's right to withdraw; 30
  at Amazon; and 100 days from the purchase at Leroy Merlin, which is the
  order's day when Parcels saw the order, else the day of the parcel's first
  e-mail or tracker news. At Amazon, what was ordered from 1 November to 25
  December can be returned until 31 January, or for 30 days after its
  delivery when that ends later; the order's day comes from any of its
  packages' e-mails, so they agree, and without any, Parcels can't tell and
  gives the 30 days. No window ends before 14 days from the
  delivery. Some items can't be returned;
- for Vinted, the 2 days after the delivery to report a problem with the
  item, as "Report a problem by Sat, 12 Dec 2026".

A parcel known only from its carrier, with no shop, has none, and neither
has a delivery that Parcels only inferred. The **Remind everyone 2 days
before the return window closes** switch under it (for Vinted, **Remind
everyone before the last day to report a problem**) sends a phone
notification as [quiet hours](#quiet-hours) end, at the start time unless
you set them, 2 days before the last day, or on the delivery day for
Vinted, such as "Return window: Zalando: the return window closes Sat 12
Dec, in 2 days."; when it's turned on later, as the next quiet hours end.
It goes once, to the people to notify who may see the parcel, with
**Open order** for the shop's order page when there's one, while
`switch.parcels_live_activities` is on: one due while the switch is off
goes when it's turned back on before quiet hours start, or else as they
end, up to the last day. Muting doesn't stop it. Anyone who
can see the parcel can turn it on, also with `parcels.update` and
`return_reminder: true`.

`sensor.parcels_return_deadline` gives the last day of the window that
closes first, among delivered parcels that aren't private. A parcel archived
as not for this home has no return window.

## Pickups

A parcel waits at a pickup point when it's ready for pickup, or when, after
a missed delivery, the carrier took it to a point it names, with no next
attempt. On the Parcels page and its cards, such a missed delivery shows as
a pickup, in the pickup colour: "Waiting for pickup at Loja CTT Exemplo",
and its details add "after a missed delivery". When its notice says it can
be collected only from a later day, as CTT's "a partir de amanhã", the
details also say "from tomorrow" until then, and so do its notifications,
**Share** ("Collect from Tue, 15 Dec 2026"), Assist and
`parcels.get_deliveries`; **Parcel ready for pickup** fires that
day, and the **Parcel waiting for pickup** condition holds from then (see
[Automations](#automations)). The sensors, the calendar, the week and the
cards count it as waiting at once. Its last day to collect it is the day the
carrier's e-mail gives.
Without one, Parcels takes the carrier's typical time for that kind of
point, counted from the day the parcel became ready, or, when its news gave
no day or no date, from when Parcels first read it, and shows the day as
typical. Where a carrier's own pages give different times, the shortest
counts, so a reminder is never late. Working days skip weekends and the
public holidays of Home Assistant's country, and count from the day after
the notice, as CTT counts them; so do the working days an e-mail gives, as
CTT's "durante 10 dias úteis", which skip Christmas when Parcels knows the
country's holidays: from the `holidays` package, which Home Assistant's
Workday and Holiday integrations use, or, without it, Portugal's national
holidays, which Parcels knows itself. Another country without the package
counts Monday to Friday; the hub's diagnostics show which (`working_days`).
German "Werktage" in a last day to collect or to pay count Saturdays, as
they do in German, so the earlier day.

| Carrier | Counter: shop, office or Pickup point | Locker |
| --- | --- | --- |
| CTT | 6 working days | 5 days |
| CTT Expresso | 5 working days | 5 days |
| DPD | 7 working days | 3 days |
| GLS | 7 days | none documented |
| InPost | 5 days | 5 days |
| Correos | 15 days | 5 days |
| Correos Express | 7 days | none documented |
| SEUR | none documented | 5 days |
| DHL eCommerce | 10 days | none documented |
| DHL Paket (Germany, `JJD…` numbers) | 7 days | 6 days after the day it's placed |

- **A locker** is a point whose name says so, such as "Cacifo", "Locky",
  "Citypaq", "Packstation", "Pickup Station", "Taquilla", "Casier",
  "Consigne", "Armadietto", "Pakketautomaat" or "Pakketkluis"; any other
  point is a counter. Without the point's name, the earlier of the
  carrier's two times counts, when it documents both.
- **Amazon's own times** count for a parcel Amazon sent to a point, by the
  point's kind: 3 days at an Amazon locker, 7 at an Amazon counter or a
  CTT counter, 5 at a CTT locker and 14 at other points; 3 without the
  point's name. At another carrier's point, such as an InPost locker or a
  GLS ParcelShop, the carrier's own time counts when it's shorter. With
  only Amazon's e-mail, the point's name says whose it is ("Citypaq …",
  "Cacifo InPost …"), and a locker of a network not known counts 3 days,
  as an Amazon locker.
- **No time documented**: UPS, FedEx, DHL Express, Paack, Vinted Go and the
  others document none for Portugal or Spain, and FedEx says each notice
  gives its own. Their parcels get no typical day and no reminder: their
  details say to collect them soon. A DHL parcel is DHL Express by its
  10-digit waybill, DHL Paket by its `JJD…` number, and DHL eCommerce
  otherwise.
- **DHL Paket** keeps a parcel 7 working days at a Postfiliale or a
  Paketshop, counting Saturdays, so Parcels counts 7 days, the earlier day;
  and 7 days in a Packstation, the day it's placed there included, or 9
  after a missed delivery: the earlier counts.
- **Bring an ID**: CTT's, CTT Expresso's, GLS's, DHL eCommerce's, DHL
  Paket's and Correos's counters ask for one, and the details and the
  reminders say so, only for a point named as a counter: not a locker, nor
  a point whose name isn't known.

The times come from the carriers' own help pages, read in December 2026
and cited in Parcels' code. Carriers change them, so when the day matters,
go by the carrier's notice.

## Customs and import fees

Since 1 July 2026 the EU charges a flat €3 duty per item on parcels up to
€150 bought from outside the EU, and since 1 November 2026 a €2 handling
fee per item (Council Regulation (EU) 2026/382, and Regulation (EU)
2026/2108 with Delegated Regulation (EU) 2026/2152), besides import VAT.
A seller may charge them at checkout; otherwise the carrier holds the
parcel until you pay them.

Parcels reads customs notices from the carriers' own e-mails, from CTT,
CTT Expresso, DHL, UPS, FedEx and DPD:

- **What's due**: the amount to pay, when the notice gives it: the amount
  after its label, as "Total a pagar: 6,75 € (IVA incluído 1,26 €)" or
  "Amount due (incl. VAT of EUR 4.46): EUR 23.85", the total after "=", or
  the notice's only one; never the VAT in it, the goods' value, a weight, a
  count or what the sender owes. A notice whose amounts are unclear gives
  none. A notice can name the duties or import charges without the word
  customs; news that the duties themselves were paid, prepaid or included,
  as with DDP or IOSS, is no hold, nor is a parcel that waits at its point
  once they're paid. News that it's held, or that the duties are due, is a
  hold whatever else it says was paid, as "Your prepaid shipment is held at
  customs". The last day to pay, when the notice gives one, as "Pague até
  …", "Payment due date: …" or "O pagamento deve ser efetuado até …", also
  in a table, never a day to collect or a delivery day. Without one, a CTT
  or CTT Expresso parcel's is typical: 20 days from the notice. CTT counts
  its 20 days from the parcel's arrival in Portugal, and its notice may come
  before or after it, so the real last day can differ: CTT's portal shows
  it.
- **Paid, or nothing to pay**: a receipt for these charges, an amount
  paid that covers what was due, a notice that the shipper or the seller
  paid them (as with DDP or IOSS), or one that nothing is due, as "Payment
  status: paid" or "Pagamento: não aplicável", in any of the 7 languages,
  asks for nothing, and ends what an earlier notice of the hold asked. So
  does a total, or a balance, of €0.00. A payment of part of it asks for
  what's left, with the balance when the notice gives it; a receipt for
  another parcel, or one that names only another parcel's number, and news
  that the shipping, the order or another fee (storage, return, handling,
  service) was paid, settle nothing. It must say so outright: "Once payment
  has been received, we will deliver", "If you have already paid, please
  disregard this message", "Na betaling ontvangt u een
  betalingsbevestiging", a question, or nothing more to pay the driver are
  parts of a request, and duties not paid yet, or still due or open ("is
  still due", "sind noch offen", "moeten nog worden betaald"), ask for
  them; the seller paying them, said either way ("Los aranceles los paga
  el vendedor"), asks for nothing, but said with a negation, a condition
  or a limit, or asked, it asks ("Die Einfuhrabgaben zahlt der Absender
  nicht", "… solo si lo indicó en el pedido", "¿Los aranceles los paga el
  vendedor?"). In doubt, Parcels keeps asking: a payment missed can send
  the parcel back, while the carrier's site shows one already made. Cash
  on delivery, paid to the driver, is no customs charge.
- **Its own state**: the parcel says "Pay customs" on the Parcels page,
  also on the week's boxes, and "Pay customs by Mon 7 Dec · €6.75" in its
  Live Activity, its notifications and the persistent notification, with
  "(typical)" after a typical day and the month when it's a week or more
  away; "Held at customs" when the notice asks for nothing, "Customs paid"
  once a notice says it was paid, and "No customs to pay" once one says
  nothing was due from you, as when the sender paid ("Nothing to pay" on
  the week's boxes, which a narrow column shows whole). The details' status
  says since when: the receipt's time once paid. A hold isn't a late
  delivery: it never says "Late", nor needs attention as one. An iPad's or Android
  phone's notification of the hold is replaced quietly, on Android on the
  **Parcels (quiet)** channel, when what it asks changes, or it's paid or
  nothing is due; a request after a hold that asked for nothing comes with
  its own alert. Its next news, such as in transit once paid, ends it. Screen
  readers hear by when to pay, or since when it's held, never a delivery
  window the parcel kept.
- **Where to pay**: **Pay customs** opens CTT's clearance portal for CTT and
  CTT Expresso, and for DHL and FedEx the payment page their notice links,
  when it's on the host they document for payments and its words speak of
  paying: FedEx's on `www.fedex.com`, or `fedex.com`, taken as
  `www.fedex.com`. On the phones, DHL's and FedEx's **Pay customs** opens
  the parcel's details, where that page is: its token stays off the phones.
  Otherwise, as for UPS and DPD, Parcels says to pay through the carrier's
  official site or app.
- **Reminders**: see [Reminders to collect and to pay](#reminders-to-collect-and-to-pay).

Parcels reads customs notices from the carriers' common wordings, in the 7
languages: a notice in unusual words may not be read as a request, a
receipt or a statement that nothing is due, and the parcel then says "Held
at customs", or what an earlier notice asked. The carrier's notice, and its
site, decide.

Fake customs-fee messages are a common scam. CTT's notices send you to its
portal, and carry payment references only when you chose Multibanco or
Payshop there; GLS never asks for payment online. Parcels reads a notice
only from the carrier's own domain, verified by DKIM or DMARC, never links
a look-alike address, and puts an e-mail from GLS asking for payment in
**Needs review**, without an amount or a link, with a warning that it may
be a scam and **Dismiss** first: **Accept** adds only its tracking number,
never a customs hold (see [Privacy and safety](#privacy-and-safety)).

## Assist

Ask Assist, by voice or in the app, what arrives today or tomorrow, or
what's out for delivery. Parcels understands these questions, and similar
wordings, in Assist's language; words around them, such as "hey" or
"please", and missing accents don't matter:

| Language | Today | Tomorrow | Out for delivery |
| --- | --- | --- | --- |
| English | What's arriving today? | Any parcels tomorrow? | Is my parcel out for delivery? |
| Portuguese | O que chega hoje? | Tenho encomendas para amanhã? | A minha encomenda está em distribuição? |
| Spanish | ¿Qué llega hoy? | ¿Hay paquetes para mañana? | ¿Está mi paquete en reparto? |
| German | Was kommt heute an? | Kommt morgen ein Paket? | Ist mein Paket in Zustellung? |
| French | Qu'est-ce qui arrive aujourd'hui ? | Y a-t-il des colis demain ? | Mon colis est en cours de livraison ? |
| Italian | Cosa arriva oggi? | Ci sono pacchi per domani? | Il mio pacco è in consegna? |
| Dutch | Wat komt er vandaag binnen? | Komen er morgen pakketten? | Is mijn pakket in bezorging? |

The answer names the shops, else the carriers, with their time windows, as
"Out for delivery: Zalando (13:00 to 14:00). Also expected today: IKEA and 1
private parcel. Waiting for pickup: CTT at Cacifo Saldanha." A parcel
counts on a day as `sensor.parcels_arriving_today` counts it: on the last
of the days it's expected, on its next attempt after a missed delivery, or
today once it's out for delivery. Packages of one shipment count once, as
"Amazon (2 packages)", and an order riding along with a package of the day
counts with it (see [How the day is counted](#how-the-day-is-counted)).
Estimates never count, and neither does the day a
shop handed a parcel to its carrier. Asked about today, Assist also says
what was delivered today and what waits for pickup, a missed delivery the
carrier took to a point included: it's no longer expected.

Asked whether a parcel is on its way ("Is my package on its way?", "A minha
encomenda está a caminho?", "¿Está mi paquete en camino?", "Ist mein Paket
unterwegs?", "Mon colis est-il en route ?", "Il mio pacco è in arrivo?",
"Is mijn pakket onderweg?"), Assist says what's out for delivery today,
what's expected next, the rest on its way and what waits for pickup, as
"Expected tomorrow: Amazon (2 packages, 09:00 to 12:00). Also on the way:
Fnac and Worten."

Assist answers with the parcels the person asking may see on the Parcels
page. Their own private parcels are counted, never named, since others may
hear the answer, and other people's aren't mentioned. A voice satellite
asks as no one in particular, so it doesn't mention parcels private to
someone. Answers never say item names, tracking numbers or PINs. Parcels
answers these questions before your conversation agent does, also when
it's an AI. Questions that could be about something else, such as "What's
due today?" or "What do I receive today?", are left to your agent unless
they name a parcel or a delivery, though "Was kommt heute?", "Qu'est-ce
qui arrive aujourd'hui ?" and "Wat komt er vandaag?", and the same for
tomorrow, are taken as about parcels, also with words around them.
Where a parcel is, or when one arrives, is for an AI agent (below).

An AI conversation agent that may control Home Assistant (the Assist API)
also gets the **Get parcel deliveries** tool, for other questions such as
"When does my Zalando order arrive?". It answers for the person the agent
talks to, as above, with each parcel's shop, carrier, status, expected day
and time window, and item names only with **Show item names on the lock
screen and in calendars**. It never gives tracking numbers, since the agent
may run on a cloud service.

For automations and scripts, the `parcels.get_deliveries` action returns
the same, with the tracking numbers of each line's packages: `day` is
`today`, `tomorrow` or `upcoming`
(every parcel still to come, the default). An automation runs as no one in
particular: it gets parcels private to someone only when a person who may
see them runs it, or with `person`, which gives what those people own or
no one does, their private parcels counted. The answer also has `speech`,
the sentence Assist would say, in `language` (`en`, `pt`, `es`, `de`,
`fr`, `it` or `nl`; Home Assistant's language by default, else English):
it never says item names or tracking numbers, and only counts private
parcels. `private_parcels` counts the private parcels, and
`private_by_kind` counts them by kind. Today's orders riding along with a
package that answers too are no lines of their own: the package's line has
`may_hold_orders`, how many it may hold, `may_hold_out_for_delivery`, how
many of them are out for delivery, which makes a package only expected of
kind `out_for_delivery`, `may_hold_not_confirmed`, once it came, how many of
them didn't say they came, and with item names `may_hold`, the names of
those that aren't private, as the LLM tool has. A parcel waiting for pickup, also
after a missed delivery the carrier took to a point, is of kind
`ready_for_pickup`, with its `pickup_point` and its last day to collect it,
`collect_by`, the e-mail's or with `collect_by_typical` the typical one (see
[Pickups](#pickups)), and `available_from`, the day it can be collected
from while that's later than today, as when a missed delivery's notice
says "a partir de amanhã", else `null`; `speech` then says so, as "(from
tomorrow)" or "(from Thursday)". `private_pickups_later` counts the private
parcels waiting for pickup that can be collected only from a later day,
which `private_by_kind` counts too. With `tts_engine`, the text-to-speech engine that will
speak `speech`, `voice_language` is that engine's own code for the language,
which `tts.speak` needs: `pt-PT` on Home Assistant Cloud, `pt_PT` on Piper,
`pt` on Google Translate, as Home Assistant matches languages for Assist,
in its country's region when the engine has it. It's `null` when the engine
doesn't speak the language: leave `language` out of `tts.speak` then, for
the engine's default voice.

```yaml
action: parcels.get_deliveries
data:
  day: tomorrow
  language: pt
response_variable: deliveries
```

## Calendar on your phone

Each Home Assistant user can have their deliveries in their phone's
calendar, next to their appointments. On the Parcels page, select the
calendar button at the top of the week, then **Make a link** and **Copy
link**, and add it as a subscribed calendar:

- iPhone and iPad: in **Settings**, **Apps > Calendar > Calendar Accounts >
  Add Account > Other > Add Subscribed Calendar**, then paste the link. Mac:
  in Calendar, **File > New Calendar Subscription**.
- Google Calendar: on a computer, in Google Calendar, **Other calendars >
  \+ > From URL**, then paste the link.
- Outlook: **Add calendar > Subscribe from web**, then paste the link.

The calendar has the events of `calendar.parcels` that you may see: each
parcel on the days it's expected or was delivered, at its time window when
it has one, and return pickups on their day. A parcel archived as not for
this home, with a notification's **Not mine**, isn't in either. Each event
keeps its parcel, so it moves when the day changes. The calendar asks apps
to look for changes every hour, but each app decides how often it does:
Google can take hours. Each event links to its parcel on the Parcels page.

An event shows what the lock screen shows: the shop, carrier, status and
time window, and the pickup point. Item names come only with **Show item
names on the lock screen and in calendars**, and tracking numbers and PINs
never, so a parcel without a shop or carrier is called "Parcel". Before you make a link, the dialog says whether item names are
included. Your own private parcels show with their details; other people's
aren't in your calendar. Today's orders riding along with a package (see
[How the day is counted](#how-the-day-is-counted)) have no event of their
own: the package's event ends with "May hold 2 Amazon orders", with their
names, as "May hold 2 Amazon orders: Cabo USB-C 2 m; Capa", when item
names are included. `calendar.parcels` counts them as everyone sees them:
a private order there keeps its own event, "Private parcel".

Anyone with the link can read your deliveries without signing in, as
calendar apps can't sign in, so keep it to yourself. **New link** makes
another and ends the old one at once, and **Stop sharing** ends it; then
remove the calendar from your apps too. A link also stops working when its
user is removed or deactivated in Home Assistant.

The calendar app fetches the link from Home Assistant, so your phone must
reach its address. The link uses Home Assistant's external URL when it has
one (see **Settings > System > Network**), else its local one. Google,
Outlook and iCloud calendars fetch it from their servers, so for them it
must be reachable from the internet, for example through Home Assistant
Cloud.

## Shipped without a tracking number

Some shops e-mail that your order shipped, but show its tracking number only
on their order page, once you're signed in to their website. Parcels never
signs in to shops. Instead it reminds you to add the number:

- **Which parcels**: a parcel that a shop's e-mail says has shipped or is on
  its way, while it still is, with no tracking number or Amazon shipment, no
  news from a carrier, Amazon, Vinted, 17TRACK or the Parcel app, and not
  archived. Amazon's orders never count. The parcel keeps the e-mail's link
  to the shop's order page (see [Privacy and safety](#privacy-and-safety)),
  and the Parcels page offers to add the number (see
  [The Parcels page](#the-parcels-page)).
- **When**: once per parcel, as the first [quiet hours](#quiet-hours) end
  (at the **Start time**, 08:00, unless you set them) at least two hours
  after the shop's e-mail: the next morning, or the same morning for an
  e-mail sent by 06:00. It comes only outside quiet hours, while the **Live
  Activities** switch is on: while it's off, the reminder waits until it's
  on again outside them. None comes when a number arrives first, from any source, or for
  e-mails more than three days old.
- **Who**: the phones of the parcel's owners among the **People to notify**,
  except **Excluded devices**: iPhones, iPads and Android phones alike. In
  test mode, only the **Test device**, if it's an owner's. A parcel without
  owners, from a mailbox without an owner, gets none.
- **What**: a notification titled "No tracking number": "Example Shop
  shipped order 1001 without a tracking number. Open the order page to find
  it, then add it here.", with **Open order page**, which opens the shop's
  page, and **Add number**, a field to type the number in. Tapping it opens
  the parcel's details. The order page goes to the phones only on a host
  Parcels' links allow, such as Amazon's stores and Leroy Merlin's: other
  shops' pages can carry your account's details, so the notification says
  "Find it on the shop's website" and has no **Open order page**, and the
  parcel's details on the Parcels page keep the link.
- **The reply** sets the parcel's tracking number as **Add tracking number**
  on the Parcels page does, with the rights of the Home Assistant user the
  phone is signed in as: Parcels finds the carrier from the number when its
  format names one (otherwise 17TRACK and the Parcel app find it), joins the
  parcel that already has it, if any, and 17TRACK and the Parcel app follow
  it as usual. On its delivery day, it gets its Live Activity like any
  parcel. Only 5 to 40 letters and digits, with at least one digit, once
  spaces, dashes and dots are left out, or a Paack order ID, count as a
  number: words such as "thanks" or "já chegou" don't. A reply that Parcels
  can't use as a tracking number gets "Tracking number not added" back,
  with the same actions, to try again.
- **A late reply**, once the parcel has its number from elsewhere (a
  carrier's e-mail, or a package it joined) or stopped waiting for one,
  changes nothing: it gets "Tracking number not added", such as "Example
  Shop's order already has a tracking number.", without actions.
- **Afterwards**: once the parcel has a number or stops waiting for one,
  the reminder is taken off the phones.

Only replies from the companion app count: Parcels takes the
`mobile_app_notification_action` events of its own reminders, fired as the
phone's user. A reply from a user who can't see the parcel, someone else's
private one, is ignored, without a word to anyone. The hub's diagnostics
count the parcels waiting for a number and the reminders sent
(`number_reminders`).

## 17TRACK

Optional. Carriers e-mail the main steps only; 17TRACK follows the carrier's
own tracking in between.

- **What it adds**: the carrier's status between e-mails, such as in transit,
  out for delivery, delivered, a failed attempt or ready for pickup, with the
  carrier's own wording in the parcel's history. When that wording says so
  clearly, also the last day to collect, the next attempt and where a
  delivered parcel was left. 17TRACK's "ready to be picked up" also stands
  for out for delivery, so it's a pickup only when the carrier's wording
  says so, or names a place where parcels wait to be collected, such as a
  locker, a pickup point or a Packstation, without saying the parcel is
  still on its way there, won't be left there, or that the carrier took it
  from there; otherwise the parcel takes the status that wording gives, or
  in transit. In all seven languages, wording such as "will be delivered to
  the locker today" is out for delivery, and wording such as "wird morgen
  an die Packstation geliefert" or "won't be delivered to the locker" is in
  transit. Wording that denies a delivery today, such as "não será entregue
  hoje no cacifo" or "not out for delivery yet", isn't out for delivery:
  the parcel keeps 17TRACK's status, or is in transit when that status is
  "ready to be picked up". Such news, when it's newer, also takes a parcel
  back from out for delivery or the locker (see
  [What it does](#what-it-does)). News without a time goes on the day
  Parcels first read it, and the parcel's details say "Date not known". So
  does news whose time Parcels can't read, such as text that isn't a time
  or a time before 2000, and news timed after the moment Parcels read it.
  17TRACK may give a carrier's local time as if it were UTC, since Home
  Assistant's 17TRACK integration asks for no time zone, so a time can read
  later than it was by the carrier's offset from UTC: a Portuguese
  carrier's not at all in winter and an hour in summer, a Spanish
  carrier's an hour in winter and two in summer. Parcels knows such news
  again by the time 17TRACK gave, so reading it again, also once that time
  has passed, isn't new news. When the carrier's own e-mail states the time
  of a delivery 17TRACK or the Parcel app told, within two hours of theirs,
  the e-mail's time is the parcel's. That correction isn't news.
- **What it doesn't add**: delivery dates. Home Assistant's 17TRACK integration
  gives no expected date, so a parcel without one stays under **No date yet**.
- **What it leaves out**, so they don't take up places in your account:
  - Amazon Logistics numbers, which 17TRACK can't follow;
  - Paack's and SEUR's numbers, and GLS's when Home Assistant's country is
    Portugal, Spain or the Netherlands. 17TRACK follows them only with the
    recipient's postcode, and SEUR's also with the last four digits of a
    phone number
    ([17TRACK's list](https://res.17track.net/asset/carrier/info/additional_parameters.json)),
    and Home Assistant's 17TRACK integration sends only the number, so they
    would stay "Not Found";
  - the tracking numbers of returns;
  - the numbers of parcels without news for three weeks. 17TRACK's
    [API documentation](https://api.17track.net/en/doc?version=v2.4) says
    tracking stops after 30 days without carrier events.
- **What it sends**: tracking numbers only, each under a generic name such as
  `parcels-1a2b3c`. Never item names, shops, or the numbers of private
  parcels, because every Home Assistant user can see the 17TRACK packages.

To set it up:

1. Create an account at [17track.net](https://www.17track.net/). Home
   Assistant's integration only accepts passwords of 16 characters or fewer.
2. Add Home Assistant's **17TRACK** integration.
3. Keep **Live status from 17TRACK** on in the Parcels options. It's on by
   default.

Parcels adds the numbers of active parcels to your 17TRACK account, the
parcels due soonest first and up to 10 at a time, reads their status every 30
minutes (every 10 while one is out for delivery or due that day) and archives
them there once the parcel is done or without news for three weeks, when it's
a number 17TRACK can't follow (added by an earlier version), or when 17TRACK
still can't find a number after two weeks. Numbers you added to 17TRACK
yourself are read but never archived. A parcel Parcels marked as probably
delivered isn't done: 17TRACK goes on following its number, so that its news
can confirm the delivery or take it back, and one that isn't in 17TRACK yet
is added after the parcels on their way.

**Limits of a free account.** 17TRACK gives free members a tracking quota of
40 numbers, and paid plans 100 or 200
([17TRACK app user manual](https://help.17track.net/hc/en-us/articles/360020938192-17TRACK-APP-user-manual),
[pricing](https://buyer.17track.net/en/pricing)). By 17TRACK's quota rules,
you can add as many numbers as the quota minus the numbers being tracked;
adding or reactivating a number uses quota, and archiving or deleting one
frees it. In practice a free account follows at most 40 numbers at once,
including the ones you add yourself, and Parcels frees its own as parcels are
done.

When the account is full, 17TRACK refuses new numbers, and Parcels can't tell
that refusal from others. It tries a refused number again after 6 and 12
hours, then once a day while its parcel is active, so the number gets in once
a place frees up. The hub's diagnostics show how many numbers are waiting
(`failed`), the last error, with 17TRACK's code when it gives one, and how
many numbers 17TRACK can't find, by carrier (`not_found_by_carrier`). They
also count, at the last refresh, the times Parcels couldn't read
(`unreadable_times`), the times after the refresh (`future_times`) and the
packages it couldn't read at all (`unreadable_packages`). A package Parcels
can't read doesn't stop the others; Parcels reads it again at the next
refresh, and Home Assistant's log says so once while it lasts, with the
error's type only.

17TRACK also sells a tracking API for developers, with its own free
allowance. That's a different product, and Parcels doesn't use it.

## Parcel app

Optional, for [Parcel](https://parcelapp.net/) users with Premium. Parcel
follows the carriers' tracking of the deliveries in your Parcel list; Parcels
reads that list through Parcel's API and adds new parcels to it. Once you
enter an API key, Parcels itself contacts api.parcel.app.

- **What it adds**: the status and events of your deliveries, and their
  expected date or time window, which fills in what the e-mails didn't give.
  When an event's text says so clearly, also the last day to collect, the
  next attempt and where a delivered parcel was left.
  When an e-mail and Parcel disagree, the newer news wins (see **Statuses**
  in [What it does](#what-it-does)). In a parcel's
  details, a date from Parcel ends in "· Parcel app", and the delivery's name
  in Parcel is shown.
- **What it reads**: the deliveries in your Parcel list. Parcels keeps their
  tracking number, carrier, name, status, events (their text and place),
  expected dates and, for Amazon's orders, the shipment ID, never the
  postcode or e-mail address Parcel may hold for a delivery.
- **What it sends**: for each parcel it adds, the tracking number, Parcel's
  code for the carrier, the shop's name as the delivery's name ("Parcels"
  when there's none), Home Assistant's language, and the postcode you
  entered, only for carriers that require one. Never item names, e-mails or
  private parcels, and Parcel sends no push notification about them.

To set it up:

1. Make an API key at [web.parcelapp.net](https://web.parcelapp.net/). Parcel's
   API is for Premium accounts.
2. Enter it as **Parcel app API key** in the Parcels options and choose the
   **Parcel app user**, the person whose Parcel account it is. Parcels checks
   a new key with one read of your list.

**Deliveries only in Parcel**, such as the ones you add in the app, show as
parcels of the Parcel app user, named after the shop when Parcels can tell
it, such as Amazon, and otherwise after their name in Parcel. Parcel's codes
for Amazon's stores, such as `amzles` for Amazon Spain, name the shop, not
the carrier: Parcel follows those orders whoever delivers them. When an e-mail
with the same tracking number arrives, it joins that parcel. Parcel lists
each shipment of an Amazon order as a delivery of its own, under the order
number, with Amazon's shipment ID as its extra information. Such a delivery
joins the parcel whose Amazon e-mails give that shipment ID in their **Track
package** link (for a shipment of several packages, Parcel lists one
delivery: it joins the first package, or the only one Parcels knows), and
otherwise the order's parcel when it can only be that one: the order's
parcels of other shipments don't count, and Parcels leaves the delivery out
when the order has several parcels, or when another of the order's shipments
waits for its parcel too. A delivery without a shipment ID joins the order's
parcel only when it's the order's one delivery in your list. Amazon's
tracking also tells which carrier's package carried a shipment, and before
that which of the day's packages it may be in (see
[How the day is counted](#how-the-day-is-counted)). Like
e-mails, a delivery from a shop that Parcels can tell, such as Amazon,
can also join a parcel of that shop without a tracking number, by the
guesses described in [What it does](#what-it-does): marked, with **Undo**,
or asked in **Needs review** when several parcels could match. If a delivery
leaves your Parcel list before it's delivered, its parcel goes after two
reads without it, with any changes you made to it. Turn off **Show
deliveries only in Parcel** and these parcels go at the next read. A parcel
you added yourself, or one with e-mails or 17TRACK news, never goes this way:
it stays, with the news Parcel brought.

**When Parcel switches to the carrier's number.** Parcel may stop following
an Amazon delivery under the order number and follow the carrier's number
instead: the Amazon delivery leaves your list, and the carrier's appears
with the same name, the item's title. That delivery then joins the order's
parcel, as if the number were the parcel's own, marked as merged
automatically ("the Parcel app switched Amazon's tracking to the carrier's
number"), with **Undo**. The parcel takes the carrier, its number and its
date, newer news winning as always, and 17TRACK follows that number. It
joins only when:

- the name is an item's title: not one word, not a shop's or a carrier's
  name, also with words like "order" ("Amazon", "SHEIN", "Amazon.es
  order"), and not the name Parcels sent;
- exactly one parcel open when the carrier's delivery appeared had an Amazon
  delivery with that name: two orders of the same item join neither, even
  once one of them is delivered;
- that parcel has no tracking number, isn't delivered or archived, and has
  more than the Parcel app's deliveries, such as Amazon's e-mails;
- the Amazon delivery left your list at most three days before the carrier's
  appeared, and isn't still in it;
- you haven't kept the two apart.

A carrier's delivery that already showed as a parcel of its own, or joined a
carrier's e-mail by its number, before the Amazon delivery left, joins the
order's parcel at the next read on the same terms. After **Undo** it never
joins again: it shows as a parcel of its own, or not at all with **Show
deliveries only in Parcel** off. The hub's diagnostics count the deliveries
held this way in the last read (`switched`).

**Reading.** Parcels reads your list every 15 minutes, every 10 while a
parcel that Parcel follows is out for delivery or due that day, and never
twice within 10 minutes, restarts and the `parcels.refresh` action included.
Parcel allows 20 reads an hour, which other tools using your key may share,
and answers from its cache: a read doesn't make Parcel check the carrier
([Parcel's API](https://parcelapp.net/help/api-view-deliveries.html)).
Parcel updates Amazon's tracking on your phone, not on its server: when you
open the app, or when iOS lets it refresh in the background
([Parcel's FAQ](https://parcelapp.net/docs/FAQ/EN/)).

**Dates.** Parcel gives events' dates without a time zone; Parcels reads
them in Home Assistant's, unless a time zone or offset follows the time,
such as WET, CET or GMT+1. It reads ISO dates, dates as the app shows them,
and day-first dates such as 16/11/2026, 16-11-2026 or 16.11.2026. A 12-hour
time takes its part of the day in the seven languages, such as pm, "da
tarde", "da madrugada", "de la noche", "du soir", "di sera", "abends" or
"'s nachts": "12:30 da tarde" is 12:30, "12:30 da madrugada" is 00:30. When
words after the time aren't understood, or contradict it, Parcels reads the
day without the time: the event stays on its day, and its details say "time
not known" after the day. An event whose date it can't read, or dated after
tomorrow, never takes the time of the read. It goes on the last day known
before Parcels saw it: the day of the parcel's last dated news, or its
expected day if that's later, and its details say "Date not known". With no
such day, the event has no day either: a parcel delivered then says "Date
not known" and isn't in the calendar. News of the same status from another
source, such as an e-mail, dated no later than the day Parcels first saw the
event, and on the event's day when only that is known, gives it its time.

**Adding.** After each read, Parcels adds the tracking numbers of its open
parcels to your list, the parcels due soonest first, with at most **Parcels
added per day** (10 by default) requests a day, refused ones included. It
skips parcels whose tracking or Amazon order number is already in your list.
Parcel accepts 20 new deliveries a day, refused ones included, refuses
numbers in a format it doesn't know, and shows "No data available" for a new
delivery until its server first updates it
([Parcel's API](https://parcelapp.net/help/api-add-delivery.html)). Parcels
sends a number at most once a day, and not again once it was added or seen
in your list, nor again under the same code once Parcel refused it. It stops
adding for the day when Parcel's limit is reached or the key is refused, and
until the next read after other errors. It adds only parcels:

- of the **Parcel app user**, or everyone's with **Add everyone's parcels**
  on. Without a Parcel app user, parcels without an owner, and none once a
  mailbox has an owner;
- with a tracking number and a carrier whose code in Parcel is known (see
  below);
- for carriers that Parcel follows only with the recipient's postcode, such
  as Paack, when **Delivery postcode** is set;
- that aren't private, archived or without news for three weeks.

**Carrier codes.** Parcel names carriers with its own codes
([list](https://api.parcel.app/external/supported_carriers.json), updated
daily). Parcels knows the codes of carriers such as CTT, CTT Expresso,
Correos Express, SEUR, MRW, Nacex, Paack, UPS and FedEx. GLS, DPD, InPost,
DHL and Amazon have several codes in Parcel, so Parcels learns which one your
parcels get from the deliveries you add to Parcel yourself, once Parcel
finds them and an e-mail names their carrier. Until then, it doesn't add
those carriers' parcels. A DHL parcel whose number is Deutsche Post's, as
RR123456785DE, goes under Deutsche Post's code, which follows it, and
teaches nothing of DHL's. The hub's diagnostics show the codes in use.

**Errors.** After a failed read, Parcels waits 15 minutes, then 30, 60 and
120. When Parcel's limit is reached, it waits an hour, or as long as Parcel
asks. When Parcel refuses the key, a repair says so, and Parcels tries the
key again every 6 hours. It never logs or keeps Parcel's error messages,
only the kind of error.

**With 17TRACK.** Both can be on. They update the same parcels, and the
newest news wins. When they read the same carrier event differently, such
as ready for pickup and in transit, the reading with the later time wins.
For carriers whose clock is ahead of Home Assistant's, Parcel's times can
read later than 17TRACK's for the same event (see **Dates** above).
17TRACK also gets the numbers of the parcels that came from Parcel, like
those of other parcels.

**Turning it off.** Clear the API key in the Parcels options. The parcels
made only of deliveries from Parcel go. The news Parcel brought to other
parcels stays: those from e-mails or 17TRACK, and those you added yourself.
The deliveries Parcels added stay in your Parcel
list. To read without adding, turn off **Add new parcels to Parcel**.

## Local AI

Some e-mails don't match any parser: a new shop, an unusual carrier e-mail.
Parcels can ask a local model to read them. The model runs on your Home
Assistant host through Ollama; e-mails never leave your network.

1. Install Ollama on the Home Assistant host; apps need Home Assistant OS. The
   [Ollama app](https://github.com/fratei/ha-apps) is a minimal app built from
   Ollama's official image: go to **Settings > Apps > App store**, open the ⋮
   menu, choose **Repositories** and add `https://github.com/fratei/ha-apps`.
   Install **Ollama**, turn on **Start on boot** and **Watchdog**, start it, and
   note the **hostname** on its **Info** tab.
2. Add Home Assistant's **Ollama** integration with the URL
   `http://<hostname>:11434` and no API key. Use the app's hostname, not your
   host's IP address: Parcels only accepts an Ollama server on `localhost` or
   on the apps' internal network.
3. On the Ollama entry, select **Add AI task** and choose the model
   `qwen3:4b-instruct`, a context window of 8192, keep alive 300 and thinking
   off. Home Assistant downloads the model, about 2.5 GB. Set keep alive
   explicitly: the default keeps the model in memory all the time.
4. In the Parcels hub options, choose the AI task as **Local AI task** and the
   **AI mode**:
   - **Suggest** (default): every AI result waits in **Needs review**, marked
     "AI", for you to accept or correct.
   - **Automatic**: results from known or trusted senders that pass every
     check are added straight away, still marked "AI" until you confirm them;
     the rest go to review. Only a result with a tracking number or a
     shipment reference from the e-mail, or an order e-mail's order number,
     is added this way: a delivery or shipping e-mail that names only the
     order always waits in **Needs review**, and joins the order's parcel
     (see **Each parcel once** in [What it does](#what-it-does)) once you
     accept it.

Parcels only sends e-mails from senders whose DKIM or DMARC passes, one at a
time and newest first. The refunds and returns that the parsers recognize are
never sent: refunds are dropped, and a return the parsers can't read with
confidence waits in **Needs review**.

**Filling in what a parser missed**: when a parser reads an e-mail but leaves
out the delivery date, the items, or a shipping e-mail's tracking number or
carrier, and the parcel doesn't have them either, such as a parcel that left
its pickup point without a new date, Parcels asks the AI for those details
only, after the e-mails no parser read and for up to 20 e-mails a day. The
parser's values always stay. In Suggest mode the details wait in **Needs
review** as "The local AI found details the parser missed"; accept them to
add them to the parcel. In Automatic mode they're added straight away, and
the parcel shows "AI" until you confirm them in its details. Zara's e-mails
that Parcels reads for certain hold all they give, without items, a carrier
or a tracking number: the AI isn't asked about them.

**Check again**: an open parcel without a date has a **Check again** button in
its details, for administrators. Parcels downloads the parcel's newest e-mails
again (up to 5), reads them with the current parsers and asks the AI for what's
still missing, even past the 20 a day. An e-mail you accepted in
**Needs review**, or that the AI read, keeps that reading: `parcels.reprocess`
reads it again, and asks again in **Needs review** when its sender isn't
trusted. The parcel stays on the page meanwhile, and the details say what
happened. Once, after updating from 0.1.3 or earlier,
Parcels does this by itself when the first mail check ends, for open parcels
that lack a date or items (within the 20 a day). It also reads again the
e-mails held for review with "Authentication results from an unknown server".
After updating to 0.1.16, it reads Amazon's e-mails that the AI read again,
once, with the parsers only (see [Troubleshooting](#troubleshooting)).

**What the AI sees**: the day the e-mail arrived, the sender's name and
domain, the subject and the text a reader sees (text the HTML hides is left
out), with each link reduced to its domain and the numbers in it (or in the
link it forwards to, up to two wrappers deep), up to 6,000 characters. It never sees your address, the
other headers, images or attachments. Parcels calls the AI task directly, not
through an action, so the e-mail isn't written to the recorder. Home Assistant
keeps the conversation in memory for up to 10 minutes, where administrators can
watch it, and Parcels removes the e-mail text from the debug and error logs of
the Ollama, AI task and conversation integrations.

Parcels checks every answer: tracking numbers must appear in the e-mail as
written and match their carrier's format, check digit included where there is
one, and dates must fall between 2 days before and 60 days after the e-mail.
A number the model miscopied by one character becomes the e-mail's own when
exactly one number in it is that close, and so does an order number given as
only a part of a hyphen- or slash-joined number. Parcels' own tracking number
detector always runs as well. The kind, the delivery date, the merchant and
the pickup point are checked against the e-mail's own wording: a date to
collect, pay or return by, or the day the order was placed, is never taken
as a delivery date, nor is the day an order or shipping e-mail arrived, unless
its words give that day for the delivery. An advert's promise to whoever
orders now ("order today and get it tomorrow") and a day that holds only on a
condition ("today only if you're home") don't count as such words. When the
e-mail's words give a kind, a kind they don't support is replaced by it. An
answer that a parcel waits at a pickup point needs the e-mail's words, not an
offer of points to choose from, as in "Prefere receber a sua encomenda num
ponto de recolha? Selecione um ponto": with only such an offer, it becomes
the kind the words give, else shipped, and a point the e-mail only offers is
never the parcel's, whatever the kind. Another sentence saying that the
parcel waits, is ready or available, or can be collected now, wherever it
stands, a point the e-mail names before the offer, or a last day to collect
before it, keeps the parcel waiting there, and a point named in such a
sentence is the parcel's. An offer for the next time isn't one. An answer
that a parcel was returned is then sorted by the e-mail's own wording, as the
parsers' readings are: an item sent back to the shop becomes a return, a
parcel going back to its sender stays one, and a refund is dropped, as is a
refund e-mail that the answer says with confidence isn't about a parcel.
The last day to collect, the next attempt and where a parcel was left are
read from the e-mail's own wording, as for the parsers, never from the
answer. Items that name no product, such as "Item 1" or "Unknown item", are
dropped, and so are those of a carrier's e-mail that only name its sender,
the carrier or the shipper, as "Envios Exemplo" in "your Envios Exemplo
package". A number given both as a tracking number and as an order number
is the tracking number when its format names its carrier, as YunExpress's
`YT…` numbers do, unless the e-mail calls it the order number. Otherwise,
as a shop's order number of digits, it stays the order number. Only a format
with a check digit, such as UPU's (`AB123456785PT`) and UPS's (`1Z…`), makes
a number the AI gives as an order number a tracking number, and so does a
12-digit number whose last digit checks as GLS Germany's do, in an e-mail
from GLS's own addresses: in a shop's, one number in ten passes that check
by chance, so it stays the shop's order number. Other GLS numbers have none, or one that GLS doesn't document
for every country, and a 12-digit number that doesn't check is still a GLS
number: one read as an order number stays one, and its parcel joins the one
with that tracking number as **Each parcel once** in
[What it does](#what-it-does) says. A one-time step after updating to 0.7.1
does the same for the AI's earlier readings; the diagnostics count them
(`ai_order_tracking_moved`). When the AI also read the shop's own
order number in a format the carrier could use, as an 8-digit order number
for GLS, Parcels suggests that join in **Needs review** instead of making it
itself, since the order number may be another package's. A parser's
reading joins as before.
Paack's order IDs are kept as the e-mail writes them, and in Paack's own
e-mails the part before `_`, given alone as the order number, becomes the
shipment reference. [docs/ai-benchmark.md](docs/ai-benchmark.md) lists the
checks. An answer that fails one waits in **Needs review**, which only
administrators see. There, **Checks the AI answer failed** names the checks
it failed, such as `tracking_not_in_email`, each with its meaning and
without any values (see the [list of codes](docs/ai-benchmark.md#check-codes)).
Below it, on any of the local AI's answers there, **Notes on the AI answer**
lists what the checks changed in an answer they let through, such as
`carrier_unproven` when the shop was given as the carrier, each with its
meaning. Notes aren't failed checks: the rest of the answer is used (see the
[list of notes](docs/ai-benchmark.md#notes)).

Limits: 5 minutes per e-mail, one retry, 50 e-mails a day, and only the last
14 days during a mailbox's first sync. An e-mail whose retry fails as well
goes to **Needs review**, marked "The local AI took too long on this e-mail"
when the last try ran out of time; so do e-mails still waiting after a day.
Every list and text in an answer has a length cap well above real values, so
an answer that runs away stops at the cap. On a typical Home Assistant host's
CPU, a short e-mail takes several seconds, and a long one about a minute. The
review card shows how many e-mails are waiting and about how long they'll
take, from the average time of the last 14 days' calls.

In Suggest mode, Parcels also gives the AI up to 5 e-mails a day that a parser
already read, and counts how often the two agree; those answers are never
used. The hub's diagnostics show the counts for the last 14 days, a guide
before you choose Automatic.

Parcels refuses an AI task that isn't Ollama, whose Ollama URL isn't the Home
Assistant host, or whose model is a cloud model, and raises a repair issue
instead. After restoring a backup, check the AI task's settings again.

[docs/ai-benchmark.md](docs/ai-benchmark.md) explains how to measure a model
with made-up e-mails before you rely on it.

### Translated tracking events

17TRACK and the Parcel app pass on what the carrier wrote, often in the
carrier's language, as "Objeto em trânsito". With **Translate tracking
events** on in the hub's options, the local AI task translates that news into
Home Assistant's language, for a parcel's details: the timeline shows the
translation, marked **Translated**, with **Show original** one tap away.
Entities, events, automations, the calendar and Assist keep the original,
since automations may match on it. E-mails give no such text: the page names
their news in Parcels' own words.

- The AI translates only when no e-mail is due for it, a few texts of one
  parcel at a time, at most 30 batches a day, each within 2 minutes.
  Parcels in progress go first; archived ones aren't translated.
- Translations give way to e-mails: when an e-mail only the AI can read
  comes while a batch is translating, the batch stops at once, keeping
  nothing, and comes again later, so the e-mail's Live Activity and
  notifications don't wait.
- Numbers, codes, tracking numbers, dates, times, e-mail addresses and
  links never reach the AI: placeholders stand in for them, and they're put
  back after. A text with braces of its own, or longer than 300
  characters, isn't translated.
- Parcels checks every answer, as Home Assistant doesn't: one translation
  per text, plain text without markup or links, of a sane length, with each
  placeholder kept. Otherwise the original stays.
- After a batch fails, its texts are asked one at a time, so that one the
  model never finishes doesn't hold back the others. A text that fails on
  its own, taking longer than 2 minutes or with an answer that fails the
  checks, waits 6 hours, then a day, then a week, and after that isn't
  asked again until a new release changes the translation's instructions;
  the diagnostics count those, without their words. When the AI task isn't
  available, a text only waits 6 hours.
- Text already in Home Assistant's language isn't sent, when an exact
  carrier phrase or words that only one language uses say so. When they
  don't, the AI gets the text and returns it unchanged if it's already in
  that language.
- Translations are kept in Home Assistant's storage, up to 2,000, the least
  recently used going first, and never logged; the diagnostics count them.
  So are the texts that failed, with when to ask them again. A translation
  no page showed, or a text that last failed, longer ago than **Delete
  delivered parcels after** (90 days by default) is forgotten, as a
  carrier's text may name someone ("Entregue a Maria Silva"), and turning
  **Translate tracking events** off forgets them all.

As with e-mails, the texts stay in Home Assistant's memory in the AI task's
conversation for up to 10 minutes, where administrators can watch it, and
may show in a conversation trace that's running at the time.

## Automations

Parcels adds its own triggers and conditions to Home Assistant's automation
editor, under **Parcels**, with the purpose-specific triggers and
conditions Home Assistant opened to integrations in 2026.7. Parcels aren't
entities, so they have no target.

| Trigger | When it fires |
| --- | --- |
| **Parcel out for delivery** (`parcels.out_for_delivery`) | Its news says it's out for delivery. Not for an order riding along with a package of the day (see [How the day is counted](#how-the-day-is-counted)): the package's own news fires it. |
| **Parcel delivered** (`parcels.delivered`) | Once per delivery report; never for a delivery Parcels only inferred, nor for an order riding along with a package that came. |
| **Parcel ready for pickup** (`parcels.ready_for_pickup`) | It waits at a pickup point, also after a missed delivery the carrier took it to a point it names, without a next attempt: with the point's name and its last day to collect it, the e-mail's or typical. Once per parcel and point: the carrier's ready notice for the point a missed delivery went to doesn't fire it again, and another point does. When the missed delivery's notice says it can be collected only from a later day ("a partir de amanhã"), it fires that day at the start time, 08:00 by default, or with the carrier's ready notice if that comes first. |
| **Parcel delivery day changed** (`parcels.delivery_day_changed`) | Its expected day or time window changed, as `parcels_eta_changed`: at most once every 10 minutes per parcel, the newest change after that. Not while it's out for delivery, which its own news tells, nor while it waits at a pickup point, which has no delivery day; not for a new window on the day it was out for delivery, nor for a day you set. |
| **Parcel needs attention** (`parcels.needs_attention`) | It newly needs attention, for any reason or those you choose: late, delivery window missed, no news, delayed, or a problem (a missed delivery, or a problem other than customs). Once per situation, when an alert would go, whether alerts are on or not: not a late parcel the phones were told of as a missed delivery, a window Parcels first saw once it had ended, or a parcel late on the day of a missed window that was told. |
| **Customs to pay** (`parcels.pay_customs`) | A customs hold starts asking for payment, with the amount and the last day to pay: once per request, and again when a notice changes the amount or the last day to pay, not for one that repeats them. |

They fire at the moments Parcels fires its [events](#events), by the same
rules: once per news, never on a start, for an inferred delivery or for
news more than a day old. A missed delivery the carrier took to a point is
both a problem (**Parcel needs attention**) and **Parcel ready for
pickup**. A delivery day change held back by the 10 minutes is lost if the
Parcels hub reloads meanwhile, as turning on a card sensor does: the next
change is told. A pickup that waits for the day it can be collected from
is told that day also after a reload or a restart; if Home Assistant was
down when its moment came, it's told once Home Assistant runs again, while
less than a day late, and otherwise with the carrier's next ready notice
for it.

| Condition | True when |
| --- | --- |
| **Parcel expected today** (`parcels.expected_today`) | A parcel counts today, as the **Arriving today** sensor counts it. |
| **Parcel waiting for pickup** (`parcels.waiting_for_pickup`) | A parcel waits at a pickup point, as the **Ready for pickup** sensor counts it, but only from the day it can be collected: ready for pickup, or after a missed delivery taken to a point without a next attempt. A missed delivery whose notice says "a partir de amanhã" holds it from tomorrow, the day **Parcel ready for pickup** fires, while the sensor counts it at once. |
| **Customs to pay** (`parcels.customs_to_pay`) | Customs hold a parcel until something is paid. |

Each takes these options, all optional, and each takes several values:

- **People**: their parcels, those they own or that are for them (see
  [Who a parcel is for](#who-a-parcel-is-for)), and those of no one, as the
  Today card's person filter; a private parcel counts only for its owners and
  who it's for.
- **Shops**: a shop's name or website ("amazon.es" and "www.amazon.es" are
  Amazon), whatever the case or accents, and in any script ("Озон"), as
  muting compares shops; on a marketplace, its seller too. A shop needs a
  name, not only "https://", "www" or punctuation, and a private parcel
  never matches one.
- **Carriers**: Parcels' carriers.
- **Reasons**, for **Parcel needs attention** only.

```yaml
triggers:
  - trigger: parcels.out_for_delivery
    options:
      person: person.alex
      carrier: [ctt, dpd]
conditions:
  - condition: parcels.expected_today
    options:
      shop: Zalando
```

`trigger` holds the parcel's ID, status, carrier (`carrier`, its code, and
`carrier_name`), its expected days (`eta_start`, `eta_end`), whether it's
private, its owners, and its shop (`merchant`) and tracking number unless
it's private; `reason` for needs attention; `pickup_point`, `collect_by`
and `collect_by_typical` for a pickup; the window and the earlier days for
a changed day, as `parcels_eta_changed`; `amount`, `currency`, `pay_by` and
`pay_by_typical` for customs. Never item names, PINs or pickup codes, and a
private parcel's neither its shop, its point nor its tracking number. Its
description, which traces and the logbook show to everyone, names a parcel
by its shop, else its carrier, and a private one only "parcel", so that
Home Assistant's "Triggered by the …" reads "Triggered by the Zalando parcel
out for delivery" and "Triggered by the parcel out for delivery".

Home Assistant's triggers and conditions for integrations are young: its
documentation says they still change often, so a later Home Assistant may
need a Parcels update for them. Parcels' [events](#events) stay as they are.

## Blueprints

Blueprints for your speakers and phones, to import into Home Assistant from
this repository: each badge opens Home Assistant's import dialog. Home
Assistant then keeps the address, so **Re-import** brings later versions.
They need Home Assistant 2026.11, and none says item names, tracking
numbers or codes.

- **Morning digest**: at a time you choose, when a parcel is expected
  today, says what arrives today on your speakers, and sends it to your
  phones, as Assist says it, in a language you choose (Home Assistant's by
  default). Optionally for some people's parcels, whose private ones are
  then counted, and on the speakers only when someone is home.

  [![Open your Home Assistant instance and show the blueprint import dialog with this blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Ffratei%2Fha-parcels%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fparcels%2Fmorning_digest.yaml)

- **Announce deliveries on speakers**: says "Out for delivery: Zalando."
  and "Delivered: Zalando." on your speakers, within the hours you choose
  (08:00 to 21:00 by default), only when someone is home if you like. The
  messages are templates with `parcel`, `shop` and `carrier`. Private
  parcels are left out unless you choose otherwise, and then they're "a
  private parcel".

  [![Open your Home Assistant instance and show the blueprint import dialog with this blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Ffratei%2Fha-parcels%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fparcels%2Fannounce_deliveries.yaml)

- **Ready for pickup and new delivery days**: "Ready for pickup: Zalando at
  Loja CTT Exemplo, until Friday 18 December (typical)." and "Now expected
  tomorrow: Zalando (14:00 to 18:00).", on your speakers within the hours
  you choose and when someone is home, and always on your phones. A missed
  delivery the carrier took to a point is ready for pickup there, once,
  and on the day it can be collected from when its notice gives a later
  one. A new day isn't said for a parcel out for delivery or waiting at a
  point, nor for a new window on the same day.

  [![Open your Home Assistant instance and show the blueprint import dialog with this blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Ffratei%2Fha-parcels%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fparcels%2Fpickup_and_delivery_day.yaml)

- **Pickup reminder when leaving home**: when a person leaves home while
  one of their parcels waits for pickup, also after a missed delivery the
  carrier took to a point, their phones say where and until when, as
  "Waiting for pickup: Zalando at Loja CTT Exemplo, until Fri 18 Dec
  (typical).", their private parcels counted. Their parcels are theirs and
  those of no one. A missed delivery that can be collected only from a
  later day, as CTT's "a partir de amanhã", waits from that day: leaving
  home on the day of the miss doesn't send anyone to a counter that
  doesn't have it yet.

  [![Open your Home Assistant instance and show the blueprint import dialog with this blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Ffratei%2Fha-parcels%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fparcels%2Faway_pickup_reminder.yaml)

The speakers speak through `tts.speak`, with the text-to-speech engine you
choose, on any media players: Sonos lowers what's playing and brings it
back, Music Assistant's players announce, and Google Cast stops what's
playing and doesn't resume it. The digest speaks in the engine's voice for
its language, as the engine names it (`pt-PT` on Home Assistant Cloud,
`pt_PT` on Piper, `pt` on Google Translate), or in the engine's default
voice when it doesn't speak the language. The other messages are English
templates you can change, which the engine speaks in its default voice. Phones get it first, through their Home
Assistant app's notifier (`notify.send_message`): plain text, which opens
the app when tapped. A speaker that fails, as an unreachable Sonos, keeps
nothing from the phones.

## Community parcel cards

Cards made for the ha-parcel-integrations parcel contract can show
Parcels' parcels: [HA Parcel Card](https://github.com/jonisnet/ha-parcel-card)
with `type: custom`, [Package Tracker Card](https://github.com/klaptafel/ha-package-tracker-card),
[Paket Card](https://github.com/teddybaerd/ha-paket-card) and
[HausPanel](https://github.com/alpacalabs-de/hauspanel). Parcels gives them
four sensors, off until you turn them on: in **Settings > Devices & services
> Parcels**, open the **Parcels** device, show its disabled entities, select
each sensor, then its settings (the cog), and turn on **Enabled**.

| Sensor | Its parcels |
| --- | --- |
| **Incoming parcels** (`sensor.parcels_incoming_parcels`) | Every parcel on its way or waiting at a pickup point, by when it's expected, those without a day last; a returned one for 7 days. |
| **Delivered parcels** (`sensor.parcels_delivered_parcels`) | Delivered in the last 7 days, newest first. |
| **Awaiting pickup** (`sensor.parcels_awaiting_pickup`) | Waiting at a pickup point. |
| **En route to pickup point** (`sensor.parcels_en_route_to_pickup_point`) | On its way to a pickup point. |

Each state is how many parcels it counts, and its `parcels` attribute lists
them in the contract's shape, which Home Assistant's recorder doesn't keep,
at most 50, the soonest first, or the 30 newest delivered, as every open
dashboard gets the whole attribute on each change:
the carrier, the tracking number (else the order number), the shop as the
sender, the status (`registered`, `in_transit`, `out_for_delivery`,
`at_pickup_point`, `delivered`, `returning` or `problem`), Parcels' own
words for it, as "Pay customs by Fri 18 Dec · €6.75", when it's expected or
was delivered, the pickup point's name, and the carrier's tracking page.
Item names only with **Show item names on the lock screen and in
calendars**; never a PIN, a pickup code, a payment link or the recipient's
name. A customs hold is a problem until its notice says it was paid, or
that nothing is due.

Attributes are visible to every Home Assistant user and can't follow the
Parcels page's per-person visibility, so private parcels are left out,
and so are archived ones, those someone said weren't for the home, and
cancelled orders. There's no contract **Next delivery** sensor, as Parcels'
own has its name, and no contract events: Parcels' own
[events](#events) and [triggers](#automations) cover automations.

```yaml
type: custom:ha-parcel-card
carriers:
  - type: custom
    name: Parcels
    entity_incoming: sensor.parcels_incoming_parcels
    entity_delivered: sensor.parcels_delivered_parcels
```

Paket Card and HKI 7 take the first sensor with a `parcels` list they
find, which can be one of Parcels' own count sensors, such as **Arriving
today**, whose `parcels` has another shape: choose **Incoming parcels**.
Parcels' own sensors keep their `parcels` attribute, which its cards and
your templates may read.

## Entities, actions and events

### Entities

| Entity | What it shows |
| --- | --- |
| `binary_sensor.parcels_delivery_today` | On when a parcel is expected today. |
| `sensor.parcels_arriving_today` | Parcels expected today. An order riding along with a package of the day counts with it (see [How the day is counted](#how-the-day-is-counted)), here and in the two sensors below. |
| `sensor.parcels_in_transit` | Parcels on their way, not those waiting at a pickup point. |
| `sensor.parcels_ready_for_pickup` | Parcels waiting at a pickup point or locker, also after a missed delivery the carrier took to a point, without a next attempt. They're neither in transit nor expected. |
| `sensor.parcels_delivered_today` | Parcels delivered today. |
| `sensor.parcels_next_delivery` | When the next parcel is expected: its time window's start, or its day's. Its `text` attribute reads like "Example Shop, today 13:00–14:00". After a missed delivery, a parcel counts on its next attempt. Private and late parcels don't count, nor one whose time window today was missed or that a delay without a new day put off, and neither do estimates. |
| `sensor.parcels_pickup_deadline` | The last day to collect the parcel whose day comes first, with `days_left`, `pickup_point` and `text`. Private parcels don't count. |
| `sensor.parcels_return_deadline` | The last day to return the delivered parcel whose [return window](#return-windows) closes first, with `days_left`, `typical`, `report` (Vinted's window to report a problem), `count` and `text`, such as "Zalando, returns until Sat 12 Dec (typical)". Private parcels don't count. |
| `sensor.parcels_returns_waiting` | Return pickups still to come, with their day, shop and carrier in `returns`; a private one has only its day. |
| `sensor.parcels_ai_queue` | E-mails waiting for the local AI. |
| `sensor.parcels_incoming_parcels`, `sensor.parcels_delivered_parcels`, `sensor.parcels_awaiting_pickup`, `sensor.parcels_en_route_to_pickup_point` | Off until you turn them on: the lists of the [community parcel cards](#community-parcel-cards). |
| `calendar.parcels` | Expected and actual deliveries, and return pickups. Late parcels stay on their expected days. Parcels archived as not for this home aren't in it. |
| `switch.parcels_live_activities` | Live Activities and phone notifications, including the [reminders to add a tracking number](#shipped-without-a-tracking-number). |
| `switch.parcels_daily_notification` | The persistent notification. |

The count sensors have a `parcels` attribute with each parcel's ID, shop,
carrier, status and dates, and `may_hold_orders`, how many of today's
orders riding along it may hold: 0 for most, so a template can add them
up. None of the sensors' attributes holds PINs, and
only the community cards' lists hold item names, with the option that shows
them on the lock screen. No sensor has a `deliveries` attribute, which a
card would take for another integration's. When what the sensors show changes, Parcels asks the Home Assistant
app on the iPhones and iPads of the people to notify to reload its widgets,
at most every 15 minutes and 24 times a day, also across restarts, while
`switch.parcels_live_activities` is on; iOS decides when it may. Android
widgets follow the states themselves. Each mailbox has a **Last sync** sensor and a
**Problem** sensor, which is on while the mailbox can't be checked, such as
when its sign-in or its mail server fails. One e-mail that can't be
downloaded or read, headers included, doesn't turn it on.

### Actions

| Action | What it does |
| --- | --- |
| `parcels.add` | Adds a parcel by tracking number, or by the shop's order number, of 5 to 40 letters and digits (see **Each parcel once** in [What it does](#what-it-does)), and returns its ID, with `already_tracked` true when the number was already tracked: that parcel stays as it is, and the carrier, shop and `private` given don't apply. |
| `parcels.update` | Corrects a parcel's details, confirms what the AI found, or keeps an automatic merge or inferred delivery. **Add tracking number** and replies to the [reminders](#shipped-without-a-tracking-number) set the number the same way. `return_reminder` turns the [return reminder](#return-windows) on or off. |
| `parcels.mark_delivered` | Marks a parcel delivered now. `parcels.undo_delivery` takes that back. |
| `parcels.archive` | Archives a parcel. News of a parcel that isn't finished brings it back, unless it was archived with a notification's **Not mine** button. |
| `parcels.unarchive` | Brings an archived parcel back, also one archived with **Not mine** (see [Buttons on notifications](#buttons-on-notifications)). Its delivery codes don't come back. |
| `parcels.merge` | Merges parcels that are the same delivery. |
| `parcels.split` | Moves e-mails or entries of a parcel to a new parcel. |
| `parcels.undo_merge` | Splits a parcel that Parcels merged automatically, or takes out the parcels you merged into it (`by_hand`); without `by_hand`, the automatic merge first. With `origins`, IDs of e-mails or entries from the parcel's details, only the orders or parcels that hold them leave. The parcels are then kept apart. |
| `parcels.undo_delivery` | Takes back a delivery marked by hand or kept, and the parcel's earlier status comes back. A parcel that only the mark was left of, after a re-read found that its e-mails weren't about a parcel, shows no owner or shop, and taking the mark back removes it. Or takes back a delivery that only a shop's news of its order reported, as Zara's "delivered" can, and the shop's news doesn't close the package again. Or takes back a delivery that Parcels inferred, from another parcel of the same shop, from another package of the same shipment, from a return of its items or from three weeks without news, and doesn't infer it again. Any other delivery that a carrier, a shop, 17TRACK or the Parcel app reported can't be taken back. |
| `parcels.mark_return_picked_up` | Marks a return picked up now (see [Return pickups](#return-pickups)). Its `return_id` is in the return's details on the Parcels page. |
| `parcels.undo_return_picked_up` | Takes back marking a return picked up. |
| `parcels.export` | Returns the parcels the caller may see, as the page's export does, as JSON rows or CSV text, a page at a time (see [Search and export](#search-and-export)). Called without a user, as from an automation, it leaves out private parcels. |
| `parcels.get_statistics` | Returns the delivery statistics of the last `months` (1 to 24, 12 by default) by carrier and by shop, as the page's statistics, with the latest promises too (see [Delivery statistics](#delivery-statistics)). |
| `parcels.get_deliveries` | Returns what arrives `today` or `tomorrow`, or every parcel still to come (`upcoming`, the default), as the caller may see them on the Parcels page: private parcels are only counted. `person` gives what some people own or is for them, or what no one owns, `speech` says it as Assist does, in `language`, and with `tts_engine`, `voice_language` is that engine's code for the language. See [Assist](#assist). |
| `parcels.refresh` | Checks all mailboxes, and 17TRACK and the Parcel app when they're on, now. The Parcel app is read at most every 10 minutes. |
| `parcels.reprocess` | Reads a parcel's or review item's e-mails again with the current parsers, optionally with the AI. The parcel stays the same one: its ID, privacy, merges and kept-apart parcels stay, and it isn't announced again. While a new reading waits under **Needs review** or for the AI, the parcel stays as it was; dismissing it there keeps the parcel. Administrators only. |
| `parcels.trust_sender` | Trusts a sender's domain, so its e-mails are read as shipping e-mails. Give the domain, or the ID of an e-mail under review from a sender Parcels doesn't know. A sender that was ignored isn't any more, and its e-mails are read again as with `parcels.unignore_sender`. Administrators only. |
| `parcels.ignore_sender` | Stops reading a sender's e-mails. Give the domain, or the ID of an e-mail under review from a sender Parcels doesn't know. Administrators only. |
| `parcels.unignore_sender` | Stops ignoring a sender's domain. The e-mails of the last 30 days that Parcels ignored are read again, at most 50, and every mailbox looks over its lookback period again on its next check, even after a restart. The sender isn't trusted again. Returns the domain and how many e-mails are being read again. Administrators only. |
| `parcels.test_live_activity` | Sends a one-minute demo Live Activity to an iPhone, or a two-minute one that shows the made-up PIN 4826 when delivery PINs show on the lock screen. Administrators only. |

### Events

`parcels_parcel_added`, `parcels_status_changed` (with `previous_status`),
`parcels_delivered` and `parcels_eta_changed` carry `parcel_id`, `status`,
`carrier`, `eta_start`, `eta_end`, `private` and `owners`, and for shared
parcels also `merchant` and `tracking_number`. They never carry item names.
`parcels_parcel_added`, `parcels_status_changed` and `parcels_delivered`
also carry `rides_with`: the IDs of the packages of the day an order rides
along with (see [How the day is counted](#how-the-day-is-counted)), or an
empty list, as for a private order, which rides along with nothing there.
They fire for each order as before, while Parcels' **Parcel out for
delivery** and **Parcel delivered** triggers don't fire for one riding
along.
`parcels_eta_changed` fires when news changes a parcel's expected date or
time window, or when a split, an automatic merge or its Undo changes it,
while the parcel's news is recent, with `window_start` and `window_end`, and the date and window
it had before as `previous_eta_start`, `previous_eta_end`,
`previous_window_start` and `previous_window_end`. A parcel's changes fire it
at most every 10 minutes: the first at once, then the newest. A new
parcel's first date doesn't (`parcels_parcel_added` tells it), and neither
do estimates or parcels delivered, returned, cancelled or archived. Since
0.6.0, neither does a parcel out for delivery, whose own news tells its day
and window, or one waiting at a pickup point, which has no delivery day; a
new window on the day the parcel was out for delivery; or a day you set.
Returns fire no events, and
neither do deliveries that Parcels only inferred, taking them back, archived
parcels, or news more than a day old, such as old e-mails read in a mailbox's
first sync. Neither do the changes Parcels makes once as it starts after an
update, such as the statuses that came back when 17TRACK's news without a
time became news without a date, or the parcels whose e-mails a release's
new rules place again (see [Troubleshooting](#troubleshooting)).
When the carrier reports an inferred delivery later, or you mark
it delivered or keep it, `parcels_status_changed`, with the status the news
gave before as `previous_status`, and `parcels_delivered` fire. News read
together with an inferred delivery fires if that delivery is taken back.
Taking back a delivery marked by hand or kept fires
`parcels_status_changed`, with `delivered` as `previous_status`, however old
the status it goes back to, unless that's a delivery Parcels inferred. So
does a delivery that a new reading of its e-mail takes back, with
`parcels.reprocess`, **Check again**, **Accept** in **Needs review** or the
local AI, or one whose e-mail you remove with **Remove from Parcels** while
the parcel stays: automations told of the delivery hear it was taken back.
News without a date that Parcels can read, such as some events from the
Parcel app, goes on the parcel's last known day (see
[Parcel app](#parcel-app)). When that day is more than a day back, or isn't
known, its event waits until dated news, such as an e-mail, gives it a time,
and fires only if that time is less than a day old. 17TRACK's news without
a time, or timed after Parcels read it, goes on when Parcels read it, so it
fires when it's read. News with its day but no time Parcels can read fires
until a day after that day ends.
While Parcels checks the mailboxes, events wait until every mailbox's
check has ended, so that a package read before the parcel it joins isn't
news of its own. A delivery read in one mailbox reaches automations only
when the other mailboxes' checks have ended too, which can be later than
the devices were told.
`parcels_delivered` fires once per delivery, restarts included. A shop's
parcel and the carrier's package that Parcels joins as the shop's relay
(see [What it does](#what-it-does)) are two deliveries until they join, so
each fires it when it's told before then. Parcels may
place a delivery's e-mail again: a release's new rules, a join, a split or
an undone guess. The parcels whose status that changes fire
`parcels_parcel_added` or `parcels_status_changed`, but the delivery
doesn't fire `parcels_delivered` again. A shop's order that Parcels takes
back from a package, when another of the shop's orders turns up, fires
neither: the package keeps its ID and status, and the order isn't a new
parcel. A merge you make, with **Merge** or
on a suggestion, and its **Undo**, fire nothing for the parcel that stays: a
merge isn't news. A parcel that the Undo takes out has a new ID, and fires
`parcels_parcel_added` while its news is recent. What you do never fires
`parcels_delivered` again: a split, a merge, **Merge** on a suggestion, or
**Undo** on a guess, even when the parcel that leaves stays delivered on
its own news.
What Parcels does fires it again in one case only: when it moves a shop's
delivery to the package it belongs to, as when the order's other package
turns up, while the package the delivery leaves stays delivered on its
carrier's news. That's another delivery. To announce deliveries,
trigger on `parcels_delivered`, as below, or use Parcels' own
[triggers](#automations), which fire with these events. Marking a parcel delivered again
after taking the mark back is a new delivery. A parcel placed again may get a
new ID, so a notification sent before then opens the page without its
details. For example:

```yaml
triggers:
  - trigger: event
    event_type: parcels_delivered
actions:
  - action: persistent_notification.create
    data:
      message: "{{ trigger.event.data.merchant or 'A parcel' }} was delivered."
```

## Troubleshooting

- **A shipping e-mail is missing.** Check **Needs review** and **Filtered** on
  the Parcels page. If the sender isn't known, trust it there, or run
  `parcels.reprocess`. An e-mail that couldn't be downloaded or read is tried
  again for almost four days (see [Add your mailboxes](#5-add-your-mailboxes)).
  Then **Needs review** says "Couldn't read 1 e-mail" or how many, with their
  senders' domains where known: **Try again** downloads and reads them now, and
  **Dismiss** leaves them unread. The hub's diagnostics count the e-mails
  still tried and those given up on (`failed_emails`).
- **A parcel shows twice.** Check **Needs review** for a merge suggestion, or
  select the parcel and merge it. Packages of one shipment that arrive on
  different days have a box each.
- **A parcel mixes up packages or e-mails.** Open **E-mails** in its details
  to see what each e-mail added. **Move to a new parcel** splits off an
  e-mail about another package. An e-mail that isn't about any parcel, such
  as a survey or an ad, can be removed by an administrator with **Remove from
  Parcels**; **Restore** under **Filtered** brings it back.
- **A delivery PIN is missing.** Parcels doesn't read the e-mails it read
  before version 0.1.2 again by itself. Select the parcel, copy its
  **Parcel ID** from the details, and run `parcels.reprocess` with that
  `parcel_id`.
- **A parcel shows as delivered but hasn't arrived.** If its details say the
  delivery was inferred or marked by hand, select **Undo**. A parcel without
  news for three weeks shows as delivered in a past week, on its last
  expected day or the day of its last news, whichever is later. So does a
  parcel whose items you send back, never later than the day the return
  started, and a package whose shipment's other package was delivered, on
  that one's day. If it really was delivered elsewhere, **Not received?** in
  its details gives you a message for the shop or the carrier (see
  [Pickup points, sharing and e-mails](#pickup-points-sharing-and-e-mails)).
- **A parcel has no date yet.** Shops and carriers often give the day only in
  a later e-mail. With the [local AI](#local-ai), Parcels asks it for a date
  a parser missed, and administrators can select **Check again** in the
  parcel's details. For UPS parcels,
  [UPS My Choice](https://www.ups.com/pt/en/track/ups-my-choice) is free and
  e-mails the delivery day, which Parcels reads. UPS's and FedEx's tracking
  pages can also e-mail you updates about one shipment. FedEx Delivery
  Manager works only when the shop turns it on; in Portugal, recipients can't
  sign up for it
  ([FedEx](https://www.fedex.com/en-pt/shipping-tools/deliverymanager.html)).
- **A return shows on the wrong day.** Its details say how the day was
  worked out. Public holidays count only when Home Assistant's country is set
  and the `holidays` package is available, or the country is Portugal, whose
  national holidays Parcels knows itself; the hub's diagnostics show which
  (`working_days`). An administrator can remove the return: its e-mails
  aren't read again, and a delivery that Parcels inferred only from it is
  undone.
- **A refund isn't on the page.** That's by design: refund e-mails are
  ignored. The hub's diagnostics count them (`refunds_dropped`).
- **Assist doesn't answer about parcels.** Parcels answers the questions in
  [Assist](#assist), and similar wordings, in Assist's language; other
  wordings go to your conversation agent. If Home Assistant's log says
  "Assist sentences are unavailable in this Home Assistant", it changed how
  integrations add sentences: the AI tool and `parcels.get_deliveries` still
  work.
- **The phone's calendar is empty or doesn't update.** Open the link in the
  phone's browser, or for Google, Outlook and iCloud on mobile data: it
  should download `parcels.ics`. When the address can't be reached, set
  Home Assistant's external URL. "Not found" means the link was replaced or
  stopped, or its user was removed or deactivated: make a new link and
  subscribe again.
- **After updating to 0.1.5**, Parcels checks once for returns that earlier
  versions missed, when its first mail check ends. It downloads again, at
  most 100 and newest first, the e-mails it filed as returned, then, from the
  last 30 days, the ones it set aside (in **Filtered**, cleared, under review
  or found not to be about a parcel) from known or trusted senders and the
  ones it couldn't download, from any sender. Refunds are dropped and returns
  become returns; the rest stays as it was, except the e-mails it couldn't
  download, which are read as new. E-mails from ignored senders are skipped.
  Each mailbox also reads its first-sync period again on its next check,
  which finds the e-mails the earlier filter skipped; e-mails read before are
  skipped, and as in a first sync, the local AI only gets the last 14 days.
  The hub's diagnostics show the result (`returns_check`).
- **Paack's e-mails wait in review.** Earlier versions couldn't read Paack's
  order IDs. After the update, Parcels reads once more the Paack e-mails whose
  local AI reading was rejected, and adds the ones it now understands. Accept
  the others in **Needs review**, where Paack's order IDs can be typed as
  written.
- **Leroy Merlin's e-mails wait in review.** Earlier versions had no parser
  for them. After the update, Parcels reads once more the Leroy Merlin
  e-mails whose local AI reading was rejected, and adds the ones it now
  understands. The others stay in **Needs review**.
- **A Leroy Merlin order is missing, and its e-mail isn't in Needs review or
  Filtered.** Before 0.1.25, Parcels took every e-mail from
  mailing.leroymerlin.pt for a newsletter, also news about an order such as
  "A encomenda … foi expedida do nosso armazém". After the update, when its
  first mail check ends, Parcels downloads once more the e-mails from
  leroymerlin.pt and its subdomains of the last 30 days that it took for no
  parcel, at most 50 and newest first, and reads them with its parsers,
  never the local AI. Current news, whose expected day hasn't passed or,
  without one, from the last 7 days, adds its parcel or updates it. Older
  news only joins the parcel it's about, such as one you added by hand with
  the order number (see **Each parcel once** in
  [What it does](#what-it-does)), and never reopens a parcel that was
  delivered or archived. As in a first sync, news more than a day old fires
  no events. An e-mail the parsers can't read waits in **Needs review** when
  it looks like shipping news (see
  [Trusted and ignored senders](#trusted-and-ignored-senders)). E-mails from
  ignored senders are skipped. The hub's diagnostics count the e-mails read,
  those that now add to a parcel, those waiting in review, the older ones
  that found no parcel, those left as they were, those deleted since, those
  that couldn't be downloaded or read and those over the limit
  (`leroymerlin_mailing_check`).
- **A carrier's or a shop's parcels stopped updating.** Before 0.1.26,
  **Needs review** offered **Ignore this sender** in one click also for an
  e-mail from a sender Parcels knows, such as a carrier, and Parcels then
  stopped reading every e-mail from it, also news about parcels already
  added. Since 0.1.26, such an e-mail offers only **Dismiss**, and ignoring
  another sender asks first. Look under **Filtered** → **Ignored senders**
  and choose **Stop ignoring** for a sender ignored by mistake (see
  [Trusted and ignored senders](#trusted-and-ignored-senders)). Review
  requests, surveys, invoices and newsletters from known senders that
  Parcels can't read no longer wait in **Needs review**; those already there
  stay until you dismiss them.
- **A parcel added by its order number shows twice.** Before 0.1.26, a
  parcel added by the shop's order number stayed apart from the order's
  parcel when that one had the carrier's tracking number, and a number typed
  in a parcel's details never joined the order's parcel. After the update,
  as Parcels starts, it joins such a parcel to the order's only open parcel,
  marked so you can undo it, or suggests the merge in **Needs review** when
  the order has several (see **Each parcel once** in
  [What it does](#what-it-does)). Since 0.1.27, that join fires no events;
  the hub's diagnostics count such joins (`typed_join`).
- **A survey or an invoice marked a parcel delivered, added one, or waits
  in Needs review.** Before 0.1.27, Parcels read a carrier's or a shop's
  survey, review request, receipt for a parcel you handed in or invoice as
  news about the parcel it names (see
  [Trusted and ignored senders](#trusted-and-ignored-senders)). After the
  update, when its first mail check ends, Parcels downloads once more the
  e-mails waiting in **Needs review**, at most 50 and newest first, reads
  them with its parsers, never the local AI, and takes those it now reads
  as no parcel out of review. The others stay. It doesn't read again the
  e-mails that already changed a parcel, since a survey usually follows a
  real delivery: open **E-mails** in the parcel's details and select
  **Remove from Parcels** on one that isn't about it. The hub's diagnostics
  count the e-mails read, those taken out of review, those left as they
  were, those deleted since, those that couldn't be downloaded or read and
  those over the limit (`topic_check`).
- **A delivery that asked for a review was missed, or a survey changed a
  parcel or waited in Needs review.** In 0.1.27, Parcels knew surveys and
  review requests by a fixed list of subject phrases. It took a delivery
  whose subject also asked for a review, such as "Entrega concluída: avalie
  a sua experiência", for no parcel, read some surveys, such as "Ajude-nos
  a melhorar", "Tem um minuto?" or "A sua entrega de 4 de novembro", as
  news, and left others, such as "Como classificaria …?", in
  **Needs review**. After the update, when its first mail check ends,
  Parcels downloads once more the e-mails of the last 30 days that 0.1.27
  first read and took for no parcel, at most 50 and newest first, and reads
  them with its parsers, never the local AI. Current news, whose expected
  day hasn't passed or, without one, from the last 7 days, adds its parcel
  or updates it. Older news only joins the parcel it's about, and never
  reopens a parcel that was delivered or archived. As in a first sync, news
  more than a day old fires no events. An e-mail the parsers can't read
  waits in **Needs review** when it looks like shipping news. Then Parcels
  reads once more the e-mails waiting in **Needs review**, as after the
  update to 0.1.27. It doesn't undo what a survey already changed, nor read
  again the e-mails that 0.1.27 took out of review: open **E-mails** in the
  parcel's details and select **Remove from Parcels** on one that isn't
  about it. E-mails from ignored senders are skipped. The hub's diagnostics
  count the first check's e-mails as for Leroy Merlin's (`survey_check`)
  and the second's as for 0.1.27's (`topic_recheck`).
- **A marketplace's notice of a seller's message, or a carrier's receipt,
  waited in Needs review.** Before 0.1.28, Parcels read a marketplace's
  notice that a seller sent you a message about an order, or a prompt to
  open a complaint about one, as in "Recebeu uma mensagem referente à
  encomenda nº …", as shipping news it couldn't read well, and a carrier's
  receipt for a parcel you handed in, as in "Recibo do seu envio" or "Your
  shipment receipt", as news that the parcel is in transit: it waited in
  **Needs review**, or the local AI read it. After the update, Parcels takes
  such e-mails for no parcel, and the second check in the item above
  (`topic_recheck`) takes those waiting in **Needs review** out. It doesn't
  undo what one already changed.
- **A delivery e-mail that asked for a rating or invited you to a survey
  was missed, or a survey asking whether you'd recommend the carrier marked
  a parcel delivered.** In 0.1.28, Parcels took a delivery or pickup e-mail
  whose subject gave no status for a survey when its text asked for a
  rating in its footer or closing line, as in "Let us know how we did" or
  "Diga-nos como correu", or invited you to a survey, as in "Take our short
  survey". It did the same when the subject gave a pickup or a completed
  delivery and asked for a review, as in "Encomenda levantada: avalie a sua
  experiência" or "Zustellung abgeschlossen: bewerten Sie uns", and with
  "Tell us about your delivery preferences" or "Your parcel is waiting –
  got a minute?". The parcel stayed on its way, and nothing
  showed in **Needs review** or under **Filtered**. It also read a survey
  asking whether you'd recommend the carrier, as in "How likely are you to
  recommend us?", as a delivery. After the update, when its first mail
  check ends, Parcels downloads once more the e-mails of the last 30 days
  that 0.1.28 first read and took for no parcel, at most 50 and newest
  first, and reads them with its parsers, never the local AI, by the rules
  in [Trusted and ignored senders](#trusted-and-ignored-senders). Current
  news, whose expected day hasn't passed or, without one, from the last 7
  days, adds its parcel or updates it. Older news only joins the parcel
  it's about, and never reopens a parcel that was delivered or archived.
  The parcel then shows what it would have shown had the e-mail been read
  when it came: a delivered parcel can gain the pickup point it was
  collected from and the days it was expected. News more than a day old
  fires no events. An e-mail the parsers can't
  read waits in **Needs review** when it looks like shipping news. It
  doesn't undo what a survey already changed: open **E-mails** in the
  parcel's details and select **Remove from Parcels** on one that isn't
  about it. E-mails from ignored senders are skipped. After an update from
  0.1.27, the first check in **A delivery that asked for a review was
  missed** above reads 0.1.27's e-mails by these rules instead. The hub's
  diagnostics count the e-mails as for Leroy Merlin's (`survey_recheck`).
- **A delivery e-mail naming only the order marked the wrong package
  delivered, or showed apart.** Before 0.1.28, when two of the order's
  packages were on their way, a delivery e-mail that named only the order,
  such as a shop's, marked one of them delivered, which one depending on
  the order Parcels read the e-mails in. 0.1.28 still did so once one
  package's carrier said that day that it was out for delivery. When
  Parcels read a later package's e-mails first, a delivery of the order's
  only package open when it was sent showed as a parcel of its own. After
  the update, as Parcels starts, it places such e-mails again by the rules
  in **Each parcel once** in [What it does](#what-it-does): the first gets
  a parcel of its own, suggested for each package in **Needs review**, and
  the second joins its package as a guess you can undo. That fires no
  events, and devices that showed the packages that day update without a
  sound (see [Live Activities](#live-activities)). The hub's diagnostics
  count the parcels changed (`release`).
- **A delivery e-mail naming the order and an item marked the wrong package
  delivered.** Before 0.1.29, when two of the order's packages on their way
  held the same item, a delivery e-mail that named only the order and that
  item, such as a shop's, marked the package last heard of delivered and
  told every device; the other package stayed on its way. After the update,
  Parcels reads such an e-mail as one naming no item, by the rules in
  **Each parcel once** in [What it does](#what-it-does): it gets a parcel of
  its own, suggested for each package in **Needs review**, and no push goes
  to the phones, though `parcels_delivered` fires for that parcel. A
  delivery whose items only one package holds still joins that one.
  Parcels doesn't move such e-mails read before the update: in the package's
  **E-mails**, select **Move to a new parcel** on the delivery's row. The
  package shows its own news again, and the delivery stays apart, suggested
  for the order's other packages in **Needs review**.
- **A shop's delivery marked a package delivered that was still on its
  way.** Before 0.1.30, when Parcels read a shop's delivery e-mail that
  named only the order before a package's shipping e-mail, and the
  package's carrier said that day that it was out for delivery, the
  delivery could join that package as a guess by the shop and the day, and
  mark it delivered, though the package's shipping e-mail, read later,
  listed other items. After the update, as Parcels starts and then at
  every mail check, it takes such guesses back when the package's e-mails
  list other items than the delivery, or when another package of the order
  was on its way when the delivery was sent, also when the package's own
  e-mails don't name the order, and places the delivery by the rules in
  **Each parcel once** in [What it does](#what-it-does): **Needs review**
  may then at once suggest it with that same package, when its items fit
  none of the order's packages. The
  start fires no events, and devices that showed the package that day
  update without a sound; a later check fires `parcels_status_changed` for
  the package. When those rules put the delivery with another package of
  the order, that package shows delivered but fires no
  `parcels_delivered`, as the delivery was told with the package it was
  first guessed onto: automations hear `parcels_status_changed` for that
  one, and `parcels_parcel_added` or `parcels_status_changed` for the
  other. The hub's diagnostics count the parcels changed at the start
  (`release`). Parcels still makes such a guess when it reads the shop's
  delivery before the e-mail that shows it wrong, such as the package's
  shipping e-mail: until the mail check that reads that e-mail, the package
  shows as delivered on the page and on devices, counts in
  `sensor.parcels_delivered_today`, and fires `parcels_delivered`.
- **A shop's delivery that named its item otherwise showed apart.** In
  0.1.29, a shop's delivery e-mail that named the order and its item
  worded otherwise than the order's e-mails, shorter ("Vela" for "Vela -
  Azul") or in the local AI's words, could get a parcel of its own while
  the order's only package stayed on its way. Once the carrier said it
  delivered the package, the page showed two delivered parcels, one
  without a tracking number. After the update, as Parcels starts, it
  places such e-mails again by the rules in **Each parcel once** in
  [What it does](#what-it-does): the delivery joins the order's package
  when that package holds each of its items by their words and no other
  package may hold them; otherwise it's suggested with the
  package in **Needs review**, unless one of its items may be another
  package's.
  That fires no events, and devices that showed the parcels that day
  update without a sound. The hub's diagnostics count the parcels changed
  (`release`).
- **A shop's news and the carrier's showed as two parcels.** Before 0.1.29,
  when a shop told its carrier's news in its own e-mails without the
  tracking number, and the carrier's e-mails, 17TRACK and the Parcel app
  named no shop, the package showed twice: once with the shop's name and
  once with the carrier's number. After the update, as Parcels starts, it
  joins such parcels with news from the last 30 days, or suggests them in
  **Needs review**, by the rules in **Each parcel once** in
  [What it does](#what-it-does). That fires no events, and devices that
  showed the parcels that day update without a sound. Parcels you merged
  by hand stay as they are. The hub's diagnostics count the joins made
  since and the suggestions at the last check (`relay_links`).
- **A shop's parcel joined the wrong package, or Needs review suggested
  packages unrelated to a shop's delivery.** In 0.1.29, a shop's parcel
  joined a carrier's package whenever their times fitted: also when the
  carrier's e-mails named another shop, when the package's agent sent it
  for another shop, when the shop's own package wasn't in Parcels yet, and
  when either was archived. A delivery that named only the order, apart
  from the order's packages, was suggested for any package naming no shop
  delivered up to 4 hours before it that day, and a suggestion could pair
  a private parcel with someone else's. `parcels_delivered` could fire
  twice for a delivery that both the shop and the carrier told. After the
  update, Parcels joins and suggests by the rules in **Each parcel once**
  in [What it does](#what-it-does), and **Needs review** shows only the
  suggestions those rules make. It doesn't take back a join 0.1.29 made:
  select **Undo** on it in the parcel's details. Through an agent tied to
  the shop, another package of that agent can still take the shop's parcel
  when the shop's own package isn't in Parcels; select **Undo** on it too.
- **A German e-mail about a delivery to come marked its parcel
  delivered.** Before 0.1.30, Parcels took the full stop of a German date
  or of an abbreviation for the end of a sentence, so it read "wird am 30.
  November zugestellt", "wird am Montag, 30. November geliefert", "wird
  voraussichtlich am 30.11. zugestellt", "wird am Mi., 02.12. zugestellt"
  or "wird vsl. morgen zugestellt" as a delivery, and fired
  `parcels_delivered`; so too a Dutch "wordt op wo. 2 dec. bezorgd". After
  the update, such an e-mail gives the parcel its expected day, or waits
  in **Needs review** when Parcels isn't sure, with that day when Parcels
  reads it: a day written with a dash after "ca.", as in "wordt ca. 02-12
  bezorgd", isn't. After a German sentence about a delivery to come that
  ends in a date, as in "…wird am Mi., 02.12.", a next sentence on the
  same line that starts with a noun and has no past verb may still be read
  as part of it, so a delivery it tells may show in transit. Parcels doesn't
  read the e-mails it read before again by itself: select the parcel, copy
  its **Parcel ID** from the details, and run `parcels.reprocess` with
  that `parcel_id`. The parcel goes back to in transit with its expected
  day; when Parcels isn't sure, the e-mail waits in **Needs review** and
  the parcel stays delivered until you select **Accept** there. Either
  way, `parcels_status_changed` fires, however old the parcel's news.
- **A delivery to come, told with who brings it, showed as delivered.**
  Before 0.4.0, Parcels read a delivery told with who makes it and a
  weekday or "today", with no time and no "was" before it, as a delivery
  on that day, and fired `parcels_delivered`: "Delivered by DPD on
  Monday." in an e-mail sent before Monday, "Today's the day! Delivered by
  DPD on Thursday." and "Delivered by DPD on Thursday, your driver Sam
  arrives 10:49–11:49." in Thursday's e-mail, "Delivered by DPD on Monday.
  Want it on another day?", "Entregue pela DPD na segunda-feira.",
  "Entregado por SEUR el lunes.", a table's "Status: Delivered by DPD on
  Monday", and a table whose cells say "Delivered by", "DPD", "Delivery
  day" and "Monday". Since 0.4.0, the parcel stays on its way, expected
  that day, in its time window when the e-mail gives one: in doubt, Parcels
  doesn't mark a parcel delivered, as the next news corrects a delivery to
  come, while nothing corrects a false delivery. A guess at its time is a
  forecast too, as in "ETA 14:00", "depois das 14:00", "después de las
  14:00", "às 14:00 aproximadamente", "at 2 o'clock or later" or "über
  Mittag". A delivery with a time, also in words, as in "Delivered by DPD
  on Monday at 14:32", "… at noon" or "às 14 horas", after "was" or
  another past word, as in "was delivered", "foi entregue" or "wurde
  zugestellt", yesterday, a date before the e-mail's, or a weekday
  the e-mail places in the past, as in "last Monday", "segunda-feira
  passada" or "lundi dernier", but not "the last Monday before
  Christmas", is still one, unless its time is later than the e-mail was
  sent that day, also with a time window
  nearby, as in "Delivered by DPD yesterday between 10:49 and 11:49", as
  long as the day is the delivery's own, not another event's, as in
  "(shipped yesterday)". So is one that says who took it in its own
  sentence, as in "… and signed for by Alex" or "… received by Alex", or
  the user's neighbour on another day than today, as in "… on Monday, left
  with your neighbour" or "Entregue pela DPD na segunda-feira ao seu
  vizinho", when nothing in the e-mail says the parcel is still to come:
  not "to you or your neighbour", "if you're out, …" or "bei Abwesenheit
  an einen Nachbarn", not a rule or a choice, as "signed for by an adult
  only", "upon delivery" or "the neighbour you chose", not in quotes, as
  an instruction, and not with "on its way", a time window or a delivery
  tomorrow anywhere in the e-mail, unless that's about another parcel, as
  "Your other parcel is on its way". A safe place, a photo or a proof of
  delivery doesn't count, as forecasts name them too. Told for today
  without a time, a delivery that names who took it, a neighbour, a place
  it was left at, a safe place or a photo, or whose next sentence says its
  proof of delivery is attached, but reads as to come, waits in **Needs
  review** instead of starting a Live Activity, as in "Delivered by DPD
  today to your neighbour", "Entregue pela DPD hoje ao vizinho",
  "Delivered by DPD today, left at the door" or "Delivered by DPD today.
  Photo proof of delivery attached.". A proof only promised, as in "You'll
  receive the delivery photo by e-mail", is a forecast's. A delivery
  without a day followed by a service's hours, as in "Delivered by DPD.
  Customer service: 9:00 - 18:00.", reads as on its way. A delivery an
  e-mail tells only that way, as in "Delivered by our partner on Sunday"
  sent the Friday after, now waits for the next news: if the parcel came,
  select **Mark delivered** in its details. For a parcel read before the
  update, run `parcels.reprocess` with its `parcel_id`.
- **An e-mail about a parcel on its way marked it delivered.** Before
  0.1.31, Parcels read these as a delivery, and fired `parcels_delivered`:
  - the steps of a tracking bar laid out one per line, which list every
    step, done or to come, as in "Shipment information received / In
    transit / Out for delivery / Delivered" or "Elektronisch angekündigt ✓
    / In Transport ✓ / Zustellung / Zugestellt";
  - a hand-over to a partner or a country worded as a delivery, as in "has
    been delivered to our delivery partner in Portugal", "The shipment was
    delivered to the destination country", "wurde an unseren
    Zustellpartner in Portugal zugestellt" or "wurde nach Portugal
    zugestellt";
  - a delivery to come, told with who will make it and no verb before, as
    in "It is expected to arrive in 4-5 business days delivered by our
    local delivery partner" or "Sie wird voraussichtlich in 4-5 Werktagen
    zugestellt von unserem lokalen Zustellpartner".

  After the update, a bar's steps don't give the status, a hand-over keeps
  the parcel in transit, and a delivery to come gives its expected days. A
  delivery by a partner, as in "was delivered by our partner", or in a
  country, as in "wurde in Portugal zugestellt", is still one. When such an
  e-mail is still read as a delivery and 17TRACK or the Parcel app follows
  its number, a later scan takes it back (see **Statuses** in
  [What it does](#what-it-does)), also in parcels read before the update,
  as Parcels starts, which fires no events: if the parcel did come, select
  **Mark delivered** in its details. Otherwise, as Parcels doesn't read the
  e-mails it read before again by itself, run `parcels.reprocess` with the
  parcel's `parcel_id`, as in the item above.

  Before 0.1.33, Parcels also read these as a delivery: a delivery to come,
  with who will make it, after "due to arrive", "Estimated delivery:",
  "Voraussichtliche Zustellung", "kommt … an", "Previsão de entrega",
  "Deve chegar", "Deverá chegar", "Chegará", "Se prevé", "Debería" or
  "Llegará"; a "Delivered by DHL eCommerce" footer under news of a parcel
  on its way; a hand-over in Spanish, French, Italian or Dutch, as in
  "entregado a nuestro socio local", "livré à notre partenaire local",
  "consegnata al nostro partner locale" or "bezorgd bij onze lokale
  partner"; a hand-over to a depot, a hub, the destination's post or a
  local carrier, as in "delivered to the GLS depot in Lisbon today at
  14:32", "an die Post in Portugal zugestellt", "entregue ao operador
  postal de destino" or "livré au transporteur local"; a delivery in a
  country that someone still brings, as in "entregue em Portugal hoje às
  14:32. A entrega final é feita pelos CTT"; and a delivery by someone on
  a day after the e-mail's, as in "Zugestellt durch DPD: 05.12.", or, with
  no "was" before it, on a weekday other than the e-mail's or the day
  before, as in "Your order has been dispatched. Delivered by DPD on
  Tuesday.". A partner the parcel is left with for you to collect, as in
  "entregado a nuestro socio Tabacos Sol, donde puedes recogerlo hasta el
  10/12", now has it ready for pickup.
- **A delivery showed in transit or out for delivery.** In 0.1.31 and
  0.1.32, Parcels read these deliveries as a hand-over or a delivery to
  come: "was delivered to Spain today at 14:32", "… and signed for by
  Alex", "… and left at your front door", "was expected on Monday and
  delivered by our partner today at 14:32", "Expected: Monday 30 November ·
  Delivered by DPD: today at 14:32", "Erwartet am 03.12., zugestellt von DPD
  am 04.12. um 08:10 Uhr" and "foi entregue ao nosso parceiro local, que a
  entregou hoje às 14:32". Since 0.1.33 they're deliveries, unless the next sentences
  say it goes on, as in "… today at 14:32. Our local delivery partner CTT
  will deliver it within 2 days.", "It is now on its way to the local
  delivery depot." or "Track it on Correos' website". Someone who signed
  for it, as in "… and signed for by Alex", keeps it delivered. For a
  parcel read before the update, select **Mark delivered**, or run
  `parcels.reprocess` with its `parcel_id`.

  In 0.1.33, Parcels also read these deliveries as to come: a delivery by
  someone on a weekday other than the e-mail's or the day before, with no
  "was" before it, as in "Delivered by DPD on Monday at 14:32" or
  "Zugestellt durch unseren Partner am Dienstag"; and a delivery in a
  country whose last delivery the next sentence tells as done, as in "…
  today at 14:32. Our partner CTT handled the final delivery." or "A
  entrega final foi feita pelos CTT". Since 0.2.0, such a weekday with a
  time, as in "Delivered by DPD on Monday at 14:32", is the last one,
  unless the e-mail says the parcel is still to come, as in "Your order has
  been dispatched", "is in transit" or "will arrive on Monday", or that
  it's expected; an invoice, a refund or another order named by its number
  doesn't count, as in "Your invoice will arrive by e-mail" or "Your order
  #5502 is still on its way". Since 0.4.0, without a time, as in
  "Zugestellt durch unseren Partner am Dienstag", it's the coming one,
  today's included (see the item **A delivery to come, told with who brings
  it, showed as delivered**). A last delivery told as done ends the
  parcel's journey.
- **A hand-over showed as out for delivery.** Before 0.2.0, a hand-over
  dated today, as in "delivered to the GLS depot in Lisbon today at 14:32",
  "delivered to the local delivery depot today at 14:32", "handed over to
  our local delivery partner today at 14:32" or "entregado a nuestro socio
  local hoy a las 14:32", made today the parcel's expected day: it showed
  out for delivery, started a Live Activity, and was late the next day. So
  did "arrived at the delivery station today" and "arrived at our delivery
  partner today". Since 0.2.0, it
  stays in transit until news gives it a date, and "delivered to the
  delivery station", which every release read as a delivery, is a hand-over
  too. For a parcel read before the update, run `parcels.reprocess` with its
  `parcel_id`.
- **A hand-over or a delivery to come showed as delivered.** Before 0.2.0,
  Parcels read these as a delivery: a delivery to a country followed by when
  the parcel is expected, as in "… was delivered to Portugal today at 14:32.
  Expected delivery: 14 December.", "Delivery window: 14–15 December" or
  "Entrega prevista: 14/12"; a delivery to a local depot, as in "an den
  Zustellstützpunkt zugestellt", "entregue no centro de distribuição local",
  "entregado en la delegación local", "livré à l'agence locale",
  "consegnata al centro di distribuzione" or "bezorgd in het
  distributiecentrum"; and a delivery in a country whose final delivery
  someone takes on, as in "Die Zustellung übernimmt unser Partner CTT.".
  Since 0.2.0, the parcel stays on its way, expected on the day the e-mail
  gives, if it gives one. For a parcel read before the update, run
  `parcels.reprocess` with its `parcel_id`.
- **A parcel waiting at a post office showed as delivered.** Before 0.2.0,
  "Your parcel … was delivered to the post office. You can collect it until
  …", and the same at a parcel station, an "estação de correios" or a
  "delegación", read as a delivery. Since 0.2.0, the parcel is ready for
  pickup there when the same sentence or the next says you collect it or
  gives a pickup PIN or code; "delivered to the post office" alone, or to
  your office, a post office box or a mailroom, stays a delivery. For a
  parcel read before the update, run `parcels.reprocess` with its
  `parcel_id`.
- **A reminder of a cart showed as an order.** Before 0.1.33, a shop's
  reminder of a cart or checkout you left unfinished, as in "Complete your
  purchase", could be read as an order, by the local AI too. After the
  update, Parcels doesn't read such reminders, in the seven languages it
  reads. Remove one already added with **Remove from Parcels** in its
  **E-mails**, or **Dismiss** it in **Needs review**.
- **A parcel's items were the shipper's name, or its order numbers held its
  tracking number.** Before 0.1.33, the local AI's reading of a carrier's
  e-mail could replace the shop's items with the shipper's name, as
  "Envios Exemplo" for DHL's "your Envios Exemplo package", and give the
  tracking number as an order number too. After the update, the shop's
  items show, and an order number that is the parcel's tracking number
  isn't shown, though it still joins the order's e-mails. The local AI's
  new readings leave out both.
- **A Correos Express parcel showed twice.** Before 0.1.31, the 16-digit
  number in Correos Express's e-mails and the 23-digit one on its label,
  which 17TRACK or the Parcel app may follow, counted as two parcels, each
  with its own Live Activity. After the update, they count as one (see
  **Each parcel once** in [What it does](#what-it-does)), and Parcels
  joins such parcels when it next reads news of either number. For a
  parcel with no news to come, select **Merge with…** in its details.
- **A parcel's timeline showed each scan twice.** Before 0.1.31, a parcel
  that both 17TRACK and the Parcel app followed, as after a merge, showed
  their news of each scan twice: same time, status and words. After the
  update, its details show it once. Rows that differ in status or words,
  and an e-mail's news at the same time as a scan, still show apart.
- **A delivery "yesterday at 18:40" showed as today's.** Before 0.1.30, an
  e-mail sent after 18:40 that said a parcel was delivered "ontem às
  18:40", "yesterday at 18:40" or the like marked it delivered today at
  18:40, and a survey about such a delivery counted as news of a delivery
  today. After the update, the delivery shows yesterday at 18:40, also
  when the e-mail names the part of the day or puts the time first, as in
  "ontem à tarde, às 18:40", "às 18:40 de ontem", "ayer por la tarde a
  las 18:40", "yesterday evening at 6:40 pm" or "gestern Abend um 18:40
  Uhr", and such a survey waits in **Needs review**, where **Accept** puts
  the delivery yesterday at 18:40. Only the delivery's own sentence or
  clause, or a line that a label such as "Delivered:" opens, dates it so:
  in "Tentámos entregar ontem às 18:40. O objeto … foi entregue hoje",
  18:40 is the attempt's. Yesterday is the day
  before the e-mail's day on the carrier's calendar, as **Statuses** in
  [What it does](#what-it-does) says. Parcels doesn't read "anoche" or
  "last night" that way yet, nor a time written with a dot and without
  "Uhr", as in "gestern um 18.40": such a delivery still shows today.
  Deliveries read before keep the day they showed.
- **A pickup e-mail that asked for your opinion left its parcel waiting
  for pickup.** From 0.1.27 to 0.1.29, Parcels took "Levantou a sua
  encomenda – diga-nos o que achou", "Recolheu a sua encomenda…",
  "Recogiste tu pedido…", "Retiraste tu paquete…", "Vous avez retiré votre
  colis : donnez votre avis" or "Votre colis a bien été retiré…" for a
  survey. After the update, such an e-mail marks its parcel delivered,
  unless its text gives the parcel another status (see **A pickup survey
  marked a parcel on its way delivered** below). The Portuguese
  "Levantou…" and "Recolheu…" do so only over a text that tells
  the pickup, as in "O objeto … foi levantado hoje": Parcels doesn't read
  them as a pickup by themselves, so over a text without a status such an
  e-mail waits in **Needs review**, where you can select **Dismiss**, and
  over one that recalls the delivery to the point or says the parcel
  waited there, the parcel stays waiting for pickup. Then select **Mark
  delivered** in the parcel's details. A subject that only asks, as in "Se
  já levantou a sua encomenda, diga-nos o que achou", "Si vous avez retiré
  votre colis, donnez votre avis", one ending in a question mark, or one
  that opens with its verb and asks about the pickup or the delivery
  itself, before any comma, as in "Haben Sie Ihr Paket abgeholt, dann
  bewerten Sie uns", "Heeft u uw pakket opgehaald, beoordeel ons dan" or
  "Have you collected your parcel, then rate us", doesn't by itself. A
  subject or text that opens with its verb and tells its news after a
  comma, as in "Haben Sie vielen Dank, Ihre Sendung … wurde zugestellt",
  "Heeft u vragen, je pakket … is bezorgd" or "Have your ID ready, your
  package … is waiting at the UPS Access Point", keeps that news. No
  pickup subject marks the parcel delivered over a text that says this
  parcel still waits or is ready to collect, apart from some wordings
  below. A text that names it, as "your package" or the like or by its
  number, reminders included, keeps it waiting for pickup, as in "A sua
  encomenda continua à sua espera", "Tu envío sigue esperándote", "Your
  package is still waiting at the UPS Access Point", "Ihre Sendung wartet
  noch in der Packstation … auf Sie", "Je pakket ligt nog klaar" or "Votre
  colis est disponible au Relais Colis". Under a subject that says you
  collected the parcel, as in "Levantou a sua encomenda – diga-nos o que
  achou", "Encomenda levantada", "You collected your parcel – rate us",
  "Parcel collected" or "Paket abgeholt", a waiting line that names
  neither the parcel nor its number, or calls it only "it", contradicts
  the subject, even when it names the pickup point or gives the last day
  to collect, as in "Aguarda levantamento no Ponto CTT … até 24/11",
  "Continua à sua espera. Levante-a até 05/12.", "Está à sua espera.", "Te
  está esperando.", "It is still waiting at the UPS Access Point …", "Sie
  wartet noch in der Packstation 123 auf Sie.", "Il vous attend.", "Ti
  aspetta. Ritiralo entro il 5 dicembre." or "Het ligt nog klaar bij het
  DHL ServicePoint …". So does a waiting line that opens with a date and
  time, as in "30/11/2026 10:00 Ready for pickup.", or with a status
  label, as in "Status: Abholbereit"; under some subjects, as "Levantou a
  sua encomenda – diga-nos o que achou" over "Estado: Aguarda
  levantamento", a label keeps the parcel waiting for pickup instead. Such
  an e-mail waits in **Needs review**, suggesting ready for pickup: select
  **Accept** there if the parcel still waits; if you collected it, select
  **Dismiss**, then **Mark delivered** in the parcel's details. This also
  asks about e-mails 0.1.27 read as waiting, as "Colis retiré" over "Il
  vous attend.", or as delivered, as "Hai ritirato il tuo pacco – dicci la
  tua" over "Ti aspetta.". A history with one step per line that ends with
  the pickup, as "Shipped", "Ready for pickup" and "Collected" on three
  lines under "You collected your parcel – rate us", marks the parcel
  delivered; steps written on one line, as "Ready for pickup. Collected.",
  may wait in **Needs review**. Under a subject that only asks, as "Já
  levantou a sua encomenda? Diga-nos o que achou", a waiting line that
  names neither the parcel nor its number keeps the parcel waiting when
  its wording is one Parcels read before 0.1.30, as "Aguarda
  levantamento", "Está à sua espera", "Ready for pickup", "Te está
  esperando" or "Ti aspetta", or when it's one Parcels reads since 0.1.30
  and names a pickup point Parcels knows, as in "It is still waiting at
  the UPS Access Point …" or "Sie wartet noch in der Packstation 123 auf
  Sie.". Otherwise, or when Parcels doesn't read the line as waiting, the
  e-mail waits in **Needs review**, suggesting in transit, with or without
  a last day to collect, as in "Continua à sua espera.", "Continua à sua
  espera até 05/12.", "It is still waiting for you", "Sigue esperándote",
  "It is waiting until 5 December at the UPS Access Point …" or "Het ligt
  nog klaar bij het DHL ServicePoint …" (Parcels knows that point as
  "Servicepunt" or "Service Point", not as "ServicePoint"). Under a
  subject about something else, such a line does the same, as in 0.1.27.
  If the parcel waits there, select **Edit**, set **Type** to **Ready for
  pickup**, then select **Accept with changes**; if it was in transit,
  select **Accept**; if you collected it, select **Dismiss**, then **Mark
  delivered** in the parcel's details. The French "Avez-vous retiré votre
  colis ? Donnez votre avis" still counts as a survey and changes no
  parcel, as in 0.1.27, even when its text tells the pickup or says the
  parcel waits at its point, as in "Il vous attend." or "Votre colis est
  disponible au Relais Colis …". News in its text counts, as in any
  survey, so a last day to collect, as in "Votre colis vous attend au
  Relais Colis … jusqu'au 5 décembre", can send it to **Needs review**.
  When you collected the parcel, select **Mark delivered** in its details.
  The waiting wordings Parcels reads since 0.1.30, such as "continua à sua
  espera", "sigue esperándote", "is still waiting for you", "wartet noch
  auf Sie", "ligt nog klaar" or "disponible au relais", count only in a
  sentence about this parcel or naming a pickup point, and never with a
  discount, a voucher or a coupon, about another parcel or on the line of
  a delivery: "Your 10% discount is still waiting for you", "Ihr Gutschein
  wartet noch auf Sie" and "Another package is still waiting for you at
  the UPS Access Point" don't make a parcel ready for pickup. Those that
  Parcels read before 0.1.30 still can, as in "Your 10% discount is
  waiting for you", "Ihr Gutschein wartet auf Sie" or "Un altro pacco ti
  aspetta presso il punto GLS". A text that only says the parcel waited
  there, as in "était disponible en relais", "a été disponible", "was
  ready for pickup", "had been ready", "era disponibile", "è stato
  disponibile", "ha estado disponible" or "ficou disponível", that recalls
  its delivery to the point, as in "was delivered to the UPS Access Point
  on 28 November" or "foi entregue no Cacifo CTT … a 28 de novembro", or
  that speaks of all parcels or of a next time, as in "Good to know:
  parcels are ready for pickup at any UPS Access Point for 7 days" or "La
  prossima volta scegli un punto GLS: il tuo pacco ti aspetta", leaves the
  subject's pickup standing. Portuguese and Italian ask in the order they
  tell, so a subject such as "Já levantou a sua encomenda, diga-nos o que
  achou" or "Hai ritirato il pacco, valutaci", without a question mark,
  still marks the parcel delivered over a text that gives no status. Under
  a subject that says you collected the parcel, a waiting line that
  Parcels doesn't read as waiting can mark the parcel delivered too, as in
  "It is waiting until 5 December at the UPS Access Point …", "Still
  waiting. Thanks.", "Sie liegt in der Packstation 123 für Sie bereit",
  "Sie wartet noch bis 05.12. in der Packstation 123 auf Sie", "Il est
  disponible jusqu'au 5 décembre au Relais Colis …", "È ancora disponibile
  al punto GLS … fino al 5 dicembre", "Hij ligt tot 5 december klaar bij
  het DHL ServicePoint …" or, under "Encomenda levantada", "Continua à
  espera.". So can a waiting line that Parcels takes for a step of a
  history: one without a full stop, as "Aguarda levantamento" or "Ready
  for pickup", or next to another short line, as "Ready for pickup." over
  "Thank you." or "Enviada." over "Aguarda levantamento."; under "Levantou
  a sua encomenda – diga-nos o que achou", which Parcels doesn't read as a
  pickup by itself, such a line leaves the parcel waiting for pickup
  instead. When the parcel still waits, open **E-mails** in the parcel's
  details and select **Remove from Parcels** on that e-mail. A history
  whose last step Parcels doesn't read as a pickup under the e-mail's
  subject leaves the parcel waiting, as "Levantada" under "Levantou a sua
  encomenda – diga-nos o que achou" or "Collected" under "Parcel
  collected": select **Mark delivered** in the parcel's details. After an
  update from 0.1.27 or 0.1.28, the one-time check in **A delivery that
  asked for a review was missed** or in **A delivery e-mail that asked for
  a rating or invited you to a survey was missed** above reads such
  e-mails again by these rules, with the other e-mails of the last 30 days
  that release took for no parcel. Parcels doesn't read again those 0.1.29
  took for surveys: select **Mark delivered** in the parcel's details.
- **A pickup survey marked a waiting parcel delivered.** In 0.1.29, an
  e-mail whose subject asked whether you had collected the parcel, as in
  "Se já levantou a sua encomenda, diga-nos o que achou", marked it
  delivered and fired `parcels_delivered`, although its text said that
  the parcel still waited. After the update, such an e-mail leaves the
  parcel waiting. For a parcel it marked delivered, select the parcel,
  copy its **Parcel ID** from the details, and run `parcels.reprocess`
  with that `parcel_id`: the parcel goes back to ready for pickup, and
  `parcels_status_changed` fires.
- **A pickup survey marked a parcel on its way delivered.** In 0.1.29, an
  e-mail whose subject said you had collected the parcel and asked for
  your opinion, as "A sua encomenda foi levantada – diga-nos o que achou",
  "Your parcel was collected – rate us" or "Ihr Paket wurde abgeholt –
  bewerten Sie uns", marked it delivered and fired `parcels_delivered`,
  even when its text gave the parcel another status, as "It is on its way
  to you.", "O estafeta tentou entregar a sua encomenda hoje.", "We tried
  to deliver your package today but no one was home." or "Your package was
  returned to the sender.". 0.1.27 and 0.1.28 took most of these for no
  parcel, but marked the parcel delivered under some subjects, as "Je
  pakket is opgehaald – laat ons weten hoe het ging". Under "Recogiste tu
  pedido – danos tu opinión", 0.1.29 gave the parcel the text's status.
  After the update, such an e-mail waits in **Needs review**, suggesting
  the text's status: select **Accept** if that's where the parcel is; if
  you collected it, select **Dismiss**, then **Mark delivered** in the
  parcel's details. A text that tells of a delivery the carrier tried
  before you collected the parcel, as "Our driver tried to deliver your
  package on Monday, so we left it at the UPS Access Point for you.",
  waits there too: select **Dismiss**, then **Mark delivered**. A text
  that tells the pickup, as "Your package … was collected today at
  14:25.", marks the parcel delivered. Parcels still marks it delivered,
  as 0.1.29 did, under such a subject over a text that opens with thanks,
  as "Thank you for choosing us, your package is on its way." or "Obrigado
  por escolher os CTT, a sua encomenda está a caminho.", or over "Je
  pakket wordt teruggestuurd naar de afzender.". As 0.1.27 did, it also
  marks it delivered over a text that says the parcel is on its way, late,
  missed or returned under "Il tuo pacco è stato ritirato – dicci la tua",
  which it doesn't read as asking for your opinion, or under a subject
  that only says the parcel was collected or delivered, as "Encomenda
  levantada" or "Encomenda entregue". After an update from 0.1.27 or
  0.1.28, the one-time check in **A delivery that asked for a review was
  missed** or in **A delivery e-mail that asked for a rating or invited
  you to a survey was missed** above reads again, by this rule, those that
  release took for no parcel. For a parcel such an e-mail marked
  delivered, copy its **Parcel ID** from the details and run
  `parcels.reprocess` with that `parcel_id`: the e-mail waits in **Needs
  review**, and the parcel stays delivered until you select **Accept**
  there, which takes it back with `parcels_status_changed`; **Dismiss**
  keeps it delivered.
- **A pickup e-mail about two parcels marked both delivered.** In 0.1.27
  to 0.1.29, an e-mail that told one parcel collected and named another,
  by its number, as still waiting, as in "Your package 1Z… was collected
  today at 14:25 at the UPS Access Point … Your package 1Z… is still
  waiting for you at the same Access Point", marked both delivered and
  fired `parcels_delivered`, or, in some French and Italian e-mails, both
  waiting for pickup, under many pickup subjects, as "Encomenda
  levantada", "Pedido recogido", "Parcel collected", "Paket abgeholt",
  "Pacco ritirato", "Pakket opgehaald" or "Je hebt je pakket opgehaald –
  laat ons weten hoe het ging". Under pickup surveys, as "Levantou a sua
  encomenda – diga-nos o que achou", "Recogiste tu pedido – danos tu
  opinión" or "Vous avez retiré votre colis : donnez votre avis", these
  releases took it for no parcel, and 0.1.29 marked both delivered under
  more of them than 0.1.27, as "Sie haben Ihr Paket abgeholt – bewerten
  Sie uns" or "Have you collected your parcel? Rate us". After the update,
  under a subject that says or asks whether you collected a parcel in
  words Parcels reads, such an e-mail waits in **Needs review** with only
  the waiting parcel, suggesting ready for pickup, so **Accept** marks
  neither delivered: then select **Mark delivered** in the details of the
  one you collected. A survey's subject can still make it change no
  parcel, as "Did you collect your parcel? Tell us how it went" or
  "Avez-vous retiré votre colis ? Donnez votre avis" does, and under other
  subjects, as "Informação sobre a sua encomenda", "Encomenda entregue",
  "Collect your parcel" or "Did you collect your parcel?", it still gives
  both parcels one status, as in 0.1.27. After an update from 0.1.27 or
  0.1.28, the one-time check in **A delivery that asked for a review was
  missed** or in **A delivery e-mail that asked for a rating or invited
  you to a survey was missed** above reads again, within the limits given
  there, those that release took for no parcel, by these rules. Parcels
  doesn't read again those 0.1.29 took for no parcel, nor undo what such
  an e-mail did before. For one that marked both parcels delivered, copy
  either parcel's **Parcel ID** from the details and run
  `parcels.reprocess` with that `parcel_id`: the e-mail waits in **Needs
  review**, and both parcels stay as they are until you select **Accept**
  there, which puts the waiting one back to ready for pickup and the other
  to what its other e-mails say, with `parcels_status_changed`. An
  administrator can instead open **E-mails** in either parcel's details
  and select **Remove from Parcels** on it: both parcels are worked out
  again without it, and one that nothing else made is deleted. After
  either, or for one taken for no parcel, select **Mark delivered** in the
  details of the one you collected.
- **A survey or a carrier's receipt added a parcel, or waited in Needs
  review.** Before 0.1.30, a survey asking for a grade, as in "Que nota de
  0 a 10 dá à entrega?", about a delivery on an earlier day whose tracking
  number Parcels didn't know, added a parcel delivered today, with
  `parcels_parcel_added` and `parcels_delivered`. A survey naming a later
  day, such as a prize draw's, waited in **Needs review**. A carrier's
  receipt for a parcel you handed in whose subject gave a status, as in
  "Recibo do seu envio – em trânsito", added a parcel on its way. After the
  update, such a survey waits in **Needs review**, where **Accept** dates
  the delivery on the day its text names, up to 30 days back; a survey
  naming a later day for something else is taken for no parcel; and such
  a receipt waits in **Needs review**. A survey that asks for the grade
  only in its subject, about a delivery more than 30 days back, still adds
  a parcel delivered today, with those events. Parcels doesn't undo what
  these e-mails did before: open **E-mails** in the parcel's details and
  select **Remove from Parcels** on the survey or the receipt; a parcel
  left without e-mails goes. Select **Dismiss** on a survey waiting in
  **Needs review**.
- **A code you typed for a pickup point showed as the delivery PIN, or
  disappeared.** Before 0.1.27, a code or a pickup point you typed while
  Parcels showed the parcel ready for pickup showed as its delivery PIN when
  Parcels read the news that it went out for delivery after you typed it,
  though that news was sent before. A code you typed before the parcel got
  to its pickup point no longer showed once the news that it got there came
  without one. After the update, Parcels keeps the status it showed when
  you typed a code or a point, and uses it as **Statuses** in
  [What it does](#what-it-does) says. Codes and points you typed before the
  update keep the old rules.
- **A dismissed iPhone didn't hear that a parcel was out for delivery
  again.** Before 0.1.27, once you had dismissed a Live Activity that showed
  a parcel out for delivery, the iPhone heard nothing when the parcel went
  out for delivery again after a missed delivery, and its last notification
  still said it was missed. After the update, news an activity showed comes
  again once the parcel's status has changed since (see
  [Live Activities](#live-activities)).
- **A device added to the people to notify got a parcel's news without a
  sound.** Before 0.1.27, while a parcel flipped back and forth, a device
  that hadn't heard of it yet that day got its news as a passive
  notification, and a parcel made public joined a shared activity silently.
  After the update, the first news a device gets of a parcel that day
  alerts; later flips come quietly to it as to the others.
- **Undoing a delivery alerted an iPad, an Android phone or a dismissed
  iPhone.** Before 0.1.28, undoing a delivery marked by hand sent the
  parcel's earlier status to iPads and Android phones with a sound, and in
  0.1.27 also to iPhones whose activity you dismissed. After the update, it
  comes without a sound and replaces the notification that said "Delivered"
  (see [Live Activities](#live-activities)).
- **A parcel that flipped back alerted some devices.** Before 0.1.28, news
  that a parcel flipped back, read while Parcels was still sending an
  earlier change to the devices, came with a sound to those it hadn't
  reached yet. After the update, it comes to every device without a sound,
  at the latest about 10 seconds after the sending ends.
- **A parcel back at its pickup point showed under No date yet.** Before
  0.1.27, when newer news took a parcel from its pickup point to in transit
  and then said it was back there, without an expected date, as 17TRACK's
  news does, its days to collect from before didn't come back as its
  expected date. After the update, they do, unless news gave it a date
  since it left (see **Statuses** in [What it does](#what-it-does)).
- **A Paack parcel shows only "Paack" as its shop.** Versions before 0.1.7
  couldn't read the shop Paack's e-mails name. After the update, when its
  first mail check ends, Parcels downloads once more the Paack e-mails of the
  last 14 days whose parcels it added without a shop, at most 50 and newest
  first, and reads them with its parsers, never the local AI. Only the shop
  is filled in, where the e-mail's own reading named none or named Paack:
  what you typed, merged or split stays, and a parcel can then pair with its
  shop's order. E-mails from ignored senders are skipped. The hub's
  diagnostics count the e-mails read, those whose shop was filled in or
  kept, those deleted since, those that couldn't be downloaded or read and
  those over the limit (`paack_shop_check`).
- **An Amazon order showed as in transit before it shipped, or its order
  e-mail waited in review.** Before 0.1.16, Parcels couldn't read Amazon's
  Portuguese order e-mails titled "Pedido efetuado", so the local AI read
  them. After the update, when its first mail check ends, Parcels downloads
  once more the Amazon e-mails of the last 30 days that the local AI read,
  or that wait in review or for the local AI, at most 100 and newest first,
  and reads them with its parsers, never the local AI. Where they read one
  from a verified sender with confidence, their reading replaces the AI's
  and the e-mail leaves **Needs review**, without reopening a parcel that
  was delivered or archived. What you typed, merged or split stays.
  E-mails from ignored senders are skipped. The hub's diagnostics count the
  e-mails read, those whose reading was replaced or kept, those deleted
  since, those that couldn't be downloaded or read and those over the limit
  (`amazon_ai_check`).
- **An old order showed again as ordered, without items or a date.** Before
  0.1.16, an order e-mail about an order whose parcels were all archived
  made a new parcel. After the update, Parcels folds once each parcel that
  only such e-mails made, and that you left alone, into the order's earlier
  parcel, which stays as it was, archived included. The hub's diagnostics
  count them (`order_fold`).
- **An Amazon order whose AI answer you accepted showed as in transit, or a
  cancelled one stayed on its way.** The check after 0.1.16 left alone the
  local AI's answers that you had accepted in **Needs review**, where every
  answer waits in AI mode **Suggest**, so their parcels kept the AI's reading,
  and a later cancellation was taken for a partial one. After the update to
  0.1.18, when its first mail check ends, Parcels downloads once more the
  Amazon e-mails of the last 30 days whose only reading is an AI answer you
  accepted, at most 100 and newest first, and reads them with its parsers,
  never the local AI. Where they read an order from a verified sender with
  confidence, their reading replaces the AI's and the parcel stays accepted,
  without reopening a parcel that was delivered or archived; not where the
  answer you accepted has a tracking number or a shipment, typed in or not.
  Other corrections you typed while accepting it are part of the answer and
  are replaced with it; what you changed on the parcel, merged or split
  stays. E-mails from ignored senders are skipped. Then Amazon's
  cancellations of the last 30 days that were taken for partial ones cancel
  their parcel, where no news says that it shipped (see
  [What it does](#what-it-does)). The hub's diagnostics count the e-mails
  read, those whose reading was replaced or kept, those deleted since, those
  that couldn't be downloaded or read, those over the limit and the
  cancellations applied (`amazon_accepted_check`).
- **A carrier's package shows apart from its Amazon order.** Amazon's
  e-mails rarely name the carrier's number. With the Parcel app, Parcels
  links a shipment to its package by the times in Amazon's tracking (see
  [How the day is counted](#how-the-day-is-counted)); otherwise, or when
  several packages fit, select one and merge them. Before 0.1.31, only
  Amazon's delivery linked them, so the shipment and its package showed
  apart while on their way, even when they repeated the same scans; after
  the update, two scans in common link them, or suggest the package, also
  for the parcels Parcels already has. Also before 0.1.31, Amazon's
  tracking in Portuguese, "Entrega em curso", read as in transit; it's out
  for delivery now. The hub's diagnostics count the last 30 days' Amazon
  e-mails by site and by whether they gave a shipment ID, with each ID's
  length and kinds of characters only, without the package's number
  (`amazon_shipment_ids`, such as `len9:Aa0` for nine capitals, small
  letters and digits), and the links Amazon's tracking made
  (`amazon_links`).
- **A parcel was merged into the wrong package.** Select **Undo** on the
  merge in the parcel's details, whether Parcels or you made it, or
  **Split…** to move single e-mails. With the Parcel app, Parcels
  undoes by itself a guess about an Amazon shipment that Amazon's tracking
  proves wrong (see [How the day is counted](#how-the-day-is-counted)).
  Before you merge, check
  **Merge with…**: for an Amazon shipment that the Parcel app follows, it
  shows when, and where if known, Amazon's tracking says the shipment was
  delivered, such as "Amazon's tracking: delivered Wed 10 Jun at 10:27 ·
  Vila Exemplo"; **Needs review** shows the same line on its suggestions.
  It moves the parcels delivered at another time to the end of its lists,
  marked "Amazon's tracking rules this out: delivered at another time",
  and, when some packages repeat the shipment's times, the others, marked
  "Amazon's tracking points to another package". You can still merge them
  if you know better.
- **A delivery from Parcel shows apart from its parcel, or doesn't update
  it.** Select both and merge them, or select **Undo** on a pairing Parcels
  made. Parcels leaves a delivery out when your Parcel list has two
  deliveries with its tracking number, when it can't tell which of an Amazon
  order's parcels it is (see [Parcel app](#parcel-app)), and once you've
  typed another tracking number on its parcel. The hub's diagnostics count
  Amazon's deliveries by how they found their parcel (`amazon`).
- **The same parcel shows twice: an Amazon order and a carrier's number.**
  The Parcel app may switch an Amazon delivery to the carrier's number, and
  the carrier's delivery joins the order's parcel by its name in Parcel (see
  [Parcel app](#parcel-app)). Before 0.1.20 it showed as a parcel of its
  own; it joins at the next read when the Amazon delivery left your list at
  most three days before it appeared. When Parcels can't tell which order it
  is, such as when two open orders had the same item, or its name in Parcel
  isn't an item's title, select both and merge them. The hub's diagnostics
  count the deliveries joined this way (`switched`).
- **A parcel isn't added to Parcel.** See which parcels Parcels adds in
  [Parcel app](#parcel-app). A carrier with several codes in Parcel, such as
  GLS or DPD, is added only once Parcels has learned its code from a delivery
  you added to Parcel yourself. The hub's diagnostics show today's adds and
  the codes in use (`parcelapp`).
- **A Parcel app event says "Date not known".** Parcel gave it no date that
  Parcels can read, so it's on the parcel's last known day (see
  [Parcel app](#parcel-app)). The hub's diagnostics show the forms of the
  dates of the last read that Parcels couldn't use (`event_dates`). Version
  0.1.6 gave such events the time of the read, so a parcel could show as
  delivered on the wrong day. After the update, Parcels places them again
  once, and the next read checks them (`parcel_app_dates_repaired` counts
  the parcels that changed).
- **A Parcel app event says "time not known".** Its date had words after
  the time that Parcels doesn't understand, so it kept only the day (see
  [Parcel app](#parcel-app)). The hub's diagnostics show the forms of such
  dates (`day_only_shapes` in `event_dates`), with a short last word as
  written. Before 0.1.10, Parcels couldn't read a date with words such as
  "da tarde" or a time zone after the time ("3:15 da tarde", "15:20 WET"),
  and put its event on the parcel's last known day, which could be days
  early. The first read after the update dates such events again, for the
  deliveries still in your Parcel list.
- **Repair: "The Parcel app refused the API key".** The key may have been
  replaced, or the Parcel account may no longer have Premium. Enter the key
  from web.parcelapp.net again in the Parcels options, or clear it. Parcels
  tries the key again every 6 hours.
- **Repair: "Shipping e-mails from … aren't understood".** A known sender
  may have changed its e-mails: two of its e-mails from the last 7 days that
  Parcels couldn't read turned out to be about a parcel, as you accepted
  them in **Needs review** or the local AI added them in Automatic mode.
  Check for an update of Parcels. The repair goes away once Parcels reads
  one of the sender's e-mails again. Before 0.1.26, every such e-mail
  counted, also review requests, surveys, invoices and newsletters, so the
  update clears the counts and the repairs once.
- **Repair: "The local AI isn't available"** or **"The chosen AI task isn't
  local".** Check that the Ollama app and integration are running, and that
  the chosen AI task is an Ollama task on this host.
- **A mailbox needs to sign in again.** Its client secret may have expired
  (Microsoft) or the app may still be in testing (Google).
- **No Live Activity.** Check the iPhone's Live Activities setting for the
  Home Assistant app, remote access, the **Live Activities** switch, test mode,
  the people to notify and the **Muted shops** and **Muted carriers**
  options, then try `parcels.test_live_activity`.
- **A notification came only in the morning.** It waited for the end of
  [quiet hours](#quiet-hours), from the cut-off to the start time unless you
  set them. Live Activities don't wait for them.
- **A notification's button did nothing.** A button works for a day, once,
  for its user, on any of their phones, while they may still see the
  parcel. A tap that changes nothing says why in the notification's place,
  except during quiet hours and for the same tap within two minutes. Mark
  delivered, Not mine and Mute this shop need the phone unlocked, and an
  Apple Watch shows the buttons with the Home Assistant Watch app (see
  [Buttons on notifications](#buttons-on-notifications)).
- **The doorbell didn't ask whether a parcel arrived.** It asks only about
  parcels without carrier tracking that the ring counts for (see
  [At the door](#at-the-door)), once per parcel a day. During quiet hours
  the question waits for their end.
- **No nobody-home alert.** Check the states of the people who count in
  **Settings > People**: anyone unknown or unavailable may be home. The
  alert comes as a parcel goes out for delivery or its time window starts,
  not for a parcel only expected today, and once per parcel a day.
- **No reminder to collect a parcel.** It needs a last day: the carrier's
  e-mail's, or a typical one, which only the carriers in
  [Pickups](#pickups) have, and the parcel's details show it. Check that
  **Remind of pickups and customs** is on, and that the parcel's shop and
  carrier aren't muted. The evening reminder goes at the heads-up time, and
  not when that falls in quiet hours; the last day's goes at the start
  time. A last day that its e-mail gave only after those times has no
  reminder that evening or day.
- **No Pay customs link.** Parcels links only to CTT's portal, for CTT and
  CTT Expresso, and to the payment page of a DHL or FedEx notice on the
  host they document, when its words speak of paying. For other carriers,
  pay through their official site or app, as the parcel's details say;
  never through a link in a text message or an e-mail you aren't sure of
  (see [Customs and import fees](#customs-and-import-fees)). On the
  phones, DHL's and FedEx's **Pay customs** opens the parcel's details,
  where the link is.
- **A GLS e-mail asking for customs fees waits in Needs review.** GLS says
  it never asks for payment online, so Parcels doesn't take such an e-mail
  as a customs notice: its reason says so, with a warning that it may be a
  scam. Check with GLS through its own site before paying anything.
  **Dismiss** removes it; **Accept** adds only its tracking number, and
  the parcel's status stays as it is.
- **A parcel says Pay customs, but it was paid.** A carrier's notice that
  it was paid, or that nothing is due from you, ends the request, and the
  parcel says "Customs paid", or "No customs to pay"; until one comes, or
  other news of the parcel, it says Pay customs. In doubt Parcels keeps
  asking: a notice that only says what happens once you pay, or to ignore
  it if you already did, ends nothing, nor does a receipt for another
  parcel, the shipping or the order, and a receipt of part of it asks for
  what's left. The carrier's site shows a payment made. Mark it delivered
  once it arrives.
- **No Open the e-mail link.** It shows on an e-mail's row to the mailbox's
  owner, or to administrators when the mailbox has none, for 120 days after
  Parcels read the e-mail. A mailbox removed from Parcels has none. An Outlook.com link may not open a message
  moved to another folder since Parcels read it: look for it in Outlook.
- **A notification came without a sound or a banner.** It came with another:
  in the first 2 minutes after quiet hours end, what they held comes quietly
  after a phone's first alert, and the doorbell's questions, the
  nobody-home alerts, the heads-up and the reminders to collect and to pay
  come quietly within 2 minutes of another alert (see
  [Quiet hours](#quiet-hours), [Nobody home](#nobody-home) and
  [Reminders to collect and to pay](#reminders-to-collect-and-to-pay)). It's in the
  phone's notification list; on Android, on the **Parcels (quiet)** channel.
  If those sound on an Android phone, lower that channel's importance in the
  phone's notification settings for the Home Assistant app: Parcels creates
  it with low importance, and only the phone's settings change it after
  that. If nothing alerted, the push relay may have refused the notification
  that should have, as when it's busy. Home Assistant only logs that, as
  "Error sending notification to …", or a timeout or a rate limit, so
  Parcels counts it as sent: as the phone's alert, and it isn't sent again.
- **A return pickup has no Live Activity.** One set for today before the
  start time starts only within 15 minutes of it, not after a restart or an
  update later that day, nor from an older e-mail read late (see
  [Return pickups](#return-pickups)). To start it, select **Mark picked up**
  and then **Undo** in its details.
- **A delivery PIN doesn't show on the lock screen.** Check that **Show
  delivery PINs on the lock screen** is on, that the parcel's details show a
  PIN or pickup code, and that it's out for delivery or ready for pickup. A
  private parcel's PIN shows only on its owner's iPhones. A shared activity
  shows only the PIN of the package it names next, or the pickup code of its
  only package ready for pickup (see [Live Activities](#live-activities)).
  The PIN comes a few seconds after the activity starts;
  `parcels.test_live_activity` shows a made-up one.
- **Tapping a Live Activity or notification shows the week, not the
  parcel.** The page at the link needs the week or list card. A parcel merged
  into another one or deleted since then, or a return removed since then,
  has no details to open.
- **Live Activities count fewer parcels than the page.** Orders that one of
  the day's packages may hold ride along with it, and its text ends with how
  many, such as "may hold 8 Amazon orders" (see
  [How the day is counted](#how-the-day-is-counted)). The notifications part
  of the hub's diagnostics counts today's (`orders_in_a_box`).
- **A Live Activity or notification says "Possibly: …" for an order the
  package didn't hold.** That's a guess (see
  [How the day is counted](#how-the-day-is-counted)). For an Amazon shipment
  that the Parcel app follows, Amazon's tracking narrows it once a package
  repeats the shipment's times, or once the Parcel app has shown a package
  delivered while the shipment was still on its way. Until then, and for
  other shops, the shop and the carrier decide. Merge the order with the
  package that holds it or, when the package's details suggest the order,
  select **Not this one** there.
- **A missed delivery says "reported 11:50".** The e-mail didn't say when
  the carrier came, so the time is when the e-mail was sent, not the
  attempt's. 17TRACK or the Parcel app may give the attempt's time later.
- **No collect-by day, next attempt or place it was left.** Parcels shows
  them only when an e-mail, 17TRACK or the Parcel app says them clearly, and
  only for the parcel's current status: a new status clears them, apart from
  the last day to collect, which stays while the parcel waits to be
  collected. Without the carrier's day, the details show a typical one for
  the carriers in [Pickups](#pickups), and "Collect it soon" for the
  others; the Live Activities, notifications, sensors and the persistent
  notification show only the e-mail's.
- **A parcel showed as ready for pickup while it was out for delivery.**
  Before 0.1.13, 17TRACK's "ready to be picked up" was always a pickup,
  though 17TRACK also uses it for out for delivery, and the carrier's own
  e-mails couldn't move the parcel on from there. After the update, Parcels
  takes back once the pickups that the carrier's wording doesn't confirm
  (see [17TRACK](#17track)). The hub's diagnostics count the parcels that
  changed (`seventeentrack_pickups_repaired`).
- **A parcel waiting in a locker or at a pickup point showed as in
  transit.** 0.1.13 also took back 17TRACK's pickups whose wording named
  the place, such as "Entregue no cacifo" or "Delivered to parcel locker",
  without collect wording. After the update, Parcels gives them back once,
  for the latest news of each package that 17TRACK still has as ready to be
  picked up. The hub's diagnostics count the parcels that changed
  (`seventeentrack_pickups_restored`).
- **A parcel showed as ready for pickup, though it was on its way.** 0.1.14
  took 17TRACK's wording that names a pickup place for a pickup even when
  it said the parcel would be delivered there today, which is out for
  delivery, or that the carrier took it from there, which is in transit.
  0.1.15 still did so for some wordings saying the parcel would be left
  there later, or wouldn't be, such as "won't be delivered to the locker".
  After the update to 0.1.15, and again after 0.1.16, Parcels reads the
  stored pickups again once. The hub's diagnostics count the parcels that
  the latest re-read changed (`seventeentrack_pickups_reread`).
- **A parcel showed as out for delivery, though the carrier said it wouldn't
  come today.** Before 0.1.17, 17TRACK's wording that denied a delivery
  today, such as "não será entregue hoje no cacifo", read as out for
  delivery. Parcels doesn't read that news again: the carrier's next news
  replaces it.
- **A parcel stayed out for delivery or at a pickup point after newer
  news.** Before 0.1.21, a parcel out for delivery didn't go back to in
  transit, nor one ready for pickup to in transit, out for delivery or a
  failed attempt, whatever the news, such as "nova entrega amanhã" or the
  Parcel app's later failed attempt. After the update, those parcels take
  the status of their newest news.
- **A shop's e-mail took a parcel out of its pickup point.** In 0.1.21, a
  shop's e-mail sent after the carrier's news, such as the Shop app's "on
  its way", took a parcel waiting at a pickup point back to in transit or
  out for delivery, dropping its last day to collect, and one out for
  delivery back to in transit. After the update, only the carrier's news
  takes these steps (see **Statuses** in [What it does](#what-it-does)),
  and those parcels show their status again.
- **A parcel taken from a locker showed the locker's code as its PIN.** In
  0.1.21, a parcel that newer news took from its pickup point to in transit
  or out for delivery kept the pickup point and its code, so its Live
  Activity could show the locker's code as the delivery PIN. After the
  update, they no longer show once the parcel has left (see **Statuses** in
  [What it does](#what-it-does)).
- **A shop's late e-mail moved a parcel to another day or dropped its time
  window.** Before 0.1.23, a shop's e-mail sent after the carrier's news set
  the parcel's expected date even when it couldn't change its status: the
  Shop app's "on its way" with a later date moved a parcel out for delivery
  today to that day, and a delay notice gave a parcel waiting in a locker a
  new date. A shop's "out for delivery" without a time also dropped the
  carrier's time window. After the update, a shop's estimate doesn't
  replace the carrier's (see **Statuses** in [What it does](#what-it-does)),
  and those parcels show the carrier's date and window again.
- **A shop's code replaced the locker's code.** Before 0.1.23, a shop's
  e-mail with a delivery code, such as Amazon's "out for delivery" with
  "Código de entrega", sent while the carrier's locker held the parcel,
  replaced the locker's code, and its Live Activity showed the shop's code
  as the PIN. After the update, such an e-mail changes nothing at the
  pickup point, and the locker's code shows again.
- **A parcel at a new pickup point showed the code of the one before.**
  Before 0.1.23, a parcel taken from a locker that then went to another
  pickup point, such as the carrier's shop after a missed delivery, showed
  the locker's code with the new place's name when the new place's e-mail
  gave no code. After the update, the code comes only from the news that
  named the new point or said the parcel was there, or later news. The PIN
  of a missed delivery no longer shows as the code of the pickup point the
  parcel then went to either.
- **A code you typed for a pickup point showed as the delivery PIN.**
  Before 0.1.23, a code you typed in a parcel's details while it waited at
  a pickup point stayed its PIN once it left, such as when it went out for
  delivery home. After the update, it no longer shows once the parcel
  leaves that point. A code you type while the parcel is out for delivery
  stays its delivery PIN.
- **Back at its pickup point, a parcel showed no last day to collect.**
  Before 0.1.23, a parcel that newer news took from a locker to in transit
  and then back to ready for pickup showed the locker and its code again,
  but not the last day to collect it. After the update, that day shows
  again too.
- **A parcel that left its pickup point showed as late.** Before 0.1.23,
  when newer news without an expected date took a parcel from a pickup
  point back to in transit, the days to collect it stayed its expected
  date, so once the last of them had passed, the parcel showed as late.
  After the update, those days stop being its expected date when it leaves.
- **A parcel Amazon delivers itself stayed at its pickup point after
  Amazon's "out for delivery".** Before 0.1.23, Amazon's e-mails counted as
  the carrier's only with an Amazon Logistics tracking number, which
  Amazon's e-mails in Europe don't give, so Amazon's newer news couldn't
  take a parcel from an Amazon Locker. After the update, while no carrier
  is known and none has sent news, a shop with its own delivery service
  counts as the carrier, so Amazon's newer news, a delay notice included,
  takes the parcel from the locker.
- **An iPad or Android phone still said "Out for delivery" after newer
  news.** In 0.1.21, when the carrier's newer news took a parcel out for
  delivery or ready for pickup back to in transit, iPads and Android phones
  kept the old notification, and so did an iPhone whose Live Activity you
  had dismissed. Such an iPhone also heard nothing more of a parcel moved to
  a later day, such as after a missed delivery. After the update, a new
  notification replaces the old one with what holds now, such as "Expected
  tomorrow · CTT" (see [Live Activities](#live-activities)).
- **An iPhone repeated news after its Live Activity was dismissed.** In
  0.1.22, after you dismissed a shared Live Activity, the iPhone could get
  notifications repeating news the activity had already shown, such as a
  missed delivery, for a parcel moved to a later day, without saying it had
  moved. After the update, news one of the iPhone's activities already
  showed that day isn't sent again, and the move alone isn't news (see
  [Live Activities](#live-activities)).
- **Every device alerted each time a parcel went back and forth.** Before
  0.1.23, a parcel whose news went back and forth, such as between out for
  delivery and in transit when the carrier's e-mails and 17TRACK disagreed,
  alerted every iPhone, iPad and Android phone at each change. After the
  update, only its first change alerts: a status the parcel left less than
  15 minutes before comes back silently. The status counts together with
  whether the parcel is expected today or on a later day (see
  [Live Activities](#live-activities)).
- **17TRACK's news without a time took a parcel back on its delivery day.**
  In 0.1.21, 17TRACK's news without a time counted as news from when
  Parcels read it, so on the day a parcel went out for delivery or reached
  a pickup point, such news took it back to in transit. After the update,
  it's news without a date Parcels can read (see **Statuses** in
  [What it does](#what-it-does)). Parcels changes the stored news once, so
  those parcels show their status again, silently: no
  `parcels_status_changed` event fires (see [Events](#events)), and the
  news's details say "Date not known". The hub's diagnostics count the
  parcels whose news it changed, including those whose status stayed
  (`seventeentrack_timeless_repaired`).
- **17TRACK's news showed again at every refresh.** Before 0.1.23,
  17TRACK's news timed after the moment Parcels read it was stored again at
  each refresh, as new news, so its copies pushed the parcel's older
  17TRACK news out of its details, and the latest copy could keep the
  parcel from showing the carrier's newer news, such as out for delivery.
  After the update, such news counts as news without a time, first read
  when it came, and reading it again isn't new news (see
  [17TRACK](#17track)). Parcels may store it once more after the update,
  then no more. Copies stored before stay in the parcel's details, and
  newer news sets its status as usual.
- **17TRACK stopped updating every parcel.** In 0.1.21, a 17TRACK time at
  the very start or end of the calendar stopped 17TRACK's news for every
  parcel, and `parcels.refresh` failed, until 17TRACK's time changed. After
  the update, such a time makes news without a time, and a package Parcels
  can't read doesn't stop the others (see [17TRACK](#17track)).
- **17TRACK stopped following a package marked as probably delivered.** In
  0.1.21, a package marked as probably delivered, for example because
  another package of its shipment was delivered, was archived in 17TRACK,
  so 17TRACK's later news couldn't take the delivery back. After the
  update, 17TRACK goes on following such packages (see
  [17TRACK](#17track)). A number 0.1.21 archived there stays archived;
  e-mails and the Parcel app can still take the delivery back.
- **An e-mail that failed to download was never read.** Before 0.1.21, an
  e-mail that failed to download on three checks in a row, minutes apart, was
  skipped for good, also when the mail server failed for every e-mail. After
  the update, Parcels tries such e-mails again, as it now does with every
  e-mail it can't download or read (see
  [Add your mailboxes](#5-add-your-mailboxes)).
- **A Gmail e-mail whose headers failed to download was skipped.** In
  0.1.21, when a Gmail e-mail's headers failed to download, the whole check
  failed and turned the mailbox's **Problem** sensor on. After three such
  checks, the e-mail was skipped for good, with the warning "Skipping an
  e-mail whose headers failed to download". After the update, the check
  reads the other e-mails, and Parcels tries that e-mail again like any
  other (see [Add your mailboxes](#5-add-your-mailboxes)). An e-mail skipped
  before the update stays unread: if its parcel is missing, add it with
  `parcels.add`.
- **A delivery read by the local AI showed as a parcel of its own.** Before
  0.1.24, the local AI's placeholders for items it couldn't name, such as
  "item 1", counted as items, so its reading of a delivery looked like
  another package of the order, and the order's parcel stayed out for
  delivery. After the update, Parcels drops them once, also from the answers
  waiting in **Needs review**, and a delivery they kept apart joins its
  order's parcel that is still open, marked so you can undo it (see **Each
  parcel once** in [What it does](#what-it-does)). What you typed stays. The
  hub's diagnostics count the parcels and answers that changed
  (`placeholder_items_repaired`).
- **A shop's order showed twice, one with odd items.** Before 0.1.31, the
  local AI could take pieces of a shop's promotions and footer for items,
  such as "Recomende" or "e ganhe", and those items kept the shop's
  shipping e-mail apart from its order's parcel. After the update, the
  AI's checks drop such pieces (the note `item_fragment` under **Notes on
  the AI answer**), and items only the local AI read no longer keep an
  order's news apart from its only parcel, if open and without a tracking
  number or shipment (see **Each parcel once** in
  [What it does](#what-it-does)). As it first starts after the update,
  Parcels drops the pieces it stored, also from the answers waiting in
  **Needs review**. Where those pieces were the only items that kept a
  shipment with a tracking number apart from its order's parcel, it joins
  the two, marked so you can undo it. For parcels that stay apart, select
  **Merge with…** in either one's details.
  What you typed stays. The hub's diagnostics count the parcels and
  answers that changed (`fragment_items_repaired`).
- **Amazon shows as the carrier, but didn't deliver.** Before 0.1.8, Amazon
  became the carrier whenever the local AI, the Parcel app or 17TRACK named
  it, which kept Amazon's orders apart from their carrier's deliveries. After
  the update, Parcels drops that carrier once wherever no Amazon Logistics
  number proves it, also from the carriers learned for senders and the
  answers waiting in **Needs review**, and pairs the parcels again. What a
  parser read and your own edits stay. The hub's diagnostics count what it
  changed (`amazon_carrier_repaired`).
- **Diagnostics.** **Download diagnostics** on the hub or a mailbox gives
  counts and states, without addresses, tokens or parcel details. The hub's
  include the last 14 days' e-mails counted by day, sender and state, with
  senders other than known or trusted ones counted as "other"
  (`recent_emails`), where working days come from (`working_days`), the
  refunds ignored (`refunds_dropped`), when the newest e-mail Parcels
  forgot arrived (`forgotten_before`) and the older e-mails it skipped since
  Home Assistant started (`old_emails_skipped`), the e-mails that couldn't be
  downloaded or read that Parcels still tries, when it tries next and those it
  gave up on (`failed_emails`), the check after updating to
  0.1.5 (`returns_check`), the check that named the shops of Paack's parcels
  after updating to 0.1.11 (`paack_shop_check`), the check that read Amazon's
  e-mails again after updating to 0.1.16 (`amazon_ai_check`) and the one
  that read again those whose AI answer you accepted after updating to
  0.1.18 (`amazon_accepted_check`), the one that read again Leroy Merlin's
  e-mails taken for no parcel after updating to 0.1.25
  (`leroymerlin_mailing_check`), the one that read again the e-mails
  waiting in review after updating to 0.1.27 (`topic_check`), the ones
  that read again, after updating to 0.1.28, the e-mails 0.1.27 took for no
  parcel (`survey_check`) and those waiting in review (`topic_recheck`), the
  one that read again, after updating to 0.1.29, the e-mails 0.1.28 took
  for no parcel (`survey_recheck`), the shapes of
  Amazon's shipment IDs (`amazon_shipment_ids`), the Amazon shipments that
  Amazon's tracking linked to a carrier's package since 0.1.13 (`made`) and
  the guesses it undid since 0.1.16 (`undone`), and at the last
  check those that fit several packages (`ambiguous`) and the packages of
  their day it ruled out (`contradicted`, in `amazon_links`), the parcels
  whose Parcel app events the update to 0.1.7 placed again
  (`parcel_app_dates_repaired`) and the sources, senders and answers whose
  unproven Amazon carrier the update to 0.1.8 dropped
  (`amazon_carrier_repaired`), the parcels whose 17TRACK pickups the
  update to 0.1.13 took back (`seventeentrack_pickups_repaired`), those
  whose pickups at a named place the update to 0.1.14 gave back
  (`seventeentrack_pickups_restored`), those whose pickups the latest
  re-read, after the update to 0.1.15 or 0.1.16, changed
  (`seventeentrack_pickups_reread`), those whose 17TRACK news without a time
  the update to 0.1.22 made news without a date
  (`seventeentrack_timeless_repaired`), the parcels and the answers in
  **Needs review** whose placeholder items the update to 0.1.24 dropped
  (`placeholder_items_repaired`), those whose pieces of promotions and
  footers the update to 0.1.31 dropped (`fragment_items_repaired`), the
  parcels of late order e-mails
  that the update to 0.1.16 folded into their order's parcel
  (`order_fold`), the parcels typed under an order's number that Parcels
  joined to the order's parcel as it first started after the update to
  0.1.27 (`typed_join`), the shops' parcels joined to the carrier's package
  whose news they relayed since 0.1.29 (`made`) and those suggested at the
  last check (`suggested`, in `relay_links`, absent until Parcels first
  finds a shop's parcel and a carrier's package to compare), how many of
  the names carriers give as who sent a package are tied to a shop
  (`relay_ties`, a count, never the names), the release that last started,
  with the parcels whose e-mails it placed again as it first started, or
  where placing them failed, which the next start tries again (`release`),
  and where reconciling the parcels last failed since Home Assistant
  started, when and how many times, never the error's message
  (`reconcile_failed`); its
  notifications part says whether delivery PINs show on the lock screen
  (`pin_on_lock_screen`) and counts today's running activities that show
  one (`showing_pin`), never the PINs, today's orders that ride along
  with a package (`orders_in_a_box`) and today's return pickups
  (`return_pickups`); its 17TRACK part counts the numbers
  17TRACK can't
  find, by carrier (`not_found_by_carrier`), and the last refresh's times
  and packages Parcels couldn't read (`unreadable_times`,
  `unreadable_packages`) and its times after the refresh (`future_times`);
  its Parcel app part
  (`parcelapp`) counts the deliveries read, matched, shown on their own and
  left out, with Amazon's by how they found their parcel: by shipment ID, by
  order number, as a parcel of their own, another way such as a guess, or
  not at all (`amazon`), the carriers' deliveries held in the Amazon order's
  parcel they continue (`switched`), and today's adds, lists the carrier
  codes in use,
  and counts the last read's event dates that Parcels couldn't read or that
  were after tomorrow, and those it read without their time, with the forms
  of both and of those read with a part of the day or a time zone
  (`event_dates`): digits as 9, other words as x but for date words, and a
  last word of up to six letters and dots as written, all without tracking
  numbers or event text.

## Roadmap

What is planned after the 0.1 bug-fix releases, by milestone, is in
[ROADMAP.md](ROADMAP.md), with an issue for each item.

## Development

```bash
python3.14 -m venv .venv
.venv/bin/pip install -r requirements_test.txt
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/pytest -q

cd frontend
npm ci && npm run typecheck && npm run lint && npm test && npm run build
```

The cards' sources are in `frontend/`; `npm run build` writes the bundle in
`custom_components/parcels/frontend/`, which is committed. Test e-mails in
`tests/fixtures` are made up. Put real e-mails for local tests only in
`fixtures-private/`, which git ignores.

## License

[MIT](LICENSE)
