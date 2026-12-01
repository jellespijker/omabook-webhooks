// Webhooks: tells a webhook, such as a Home Assistant automation, when a book
// is opened or closed. Nothing else is sent, and nothing of a private book.
//
// This file is the plugin's front door: it includes the parts, listens to the
// reader, adds one command, and defines the top-level functions
// (`omabook plugin run webhooks <function> '<json>'`).

// 1. The parts, lowest first: each file makes one global and may use the
//    ones above it.
omabook.include("lib/settings.js");  // Settings: the address, the computer's name, the title switch
omabook.include("lib/report.js");    // Report: what an event may say, and whether anything at all
omabook.include("lib/delivery.js");  // Delivery: the one request, made once
omabook.include("lib/dialogs.js");   // Dialogs: the settings form

// 2. What the plugin adds to Omabook. These two events are all it listens to.
//    The promise is handed to omabook.wait, so a command line run, and a
//    quitting window, give the request its time.

omabook.on("book.opened", function (event) { omabook.wait(Delivery.send(Report.opened(event))); });
omabook.on("book.closed", function (event) { omabook.wait(Delivery.send(Report.closed(event))); });

omabook.commands.register({
    id: "settings", title: "Webhooks: settings", place: "global",
    run: function () { return Dialogs.settings(); }
});

// 3. The functions, for the command line. Neither answers with the address.

function settings() { return Settings.shown(); }

// Keeps what `changes` says of {url, computer, title}. An empty url forgets it.
function configure(changes) { return Settings.change(changes); }
