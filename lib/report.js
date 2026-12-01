// Report: what a reader event may say to the webhook, and whether it may say
// anything at all. Everything that is sent is made here, field by field; nothing
// of an event is passed on as it came.
var Report = (function () {
    "use strict";

    // The open book's {id, title}, from book.opened: book.closed carries no
    // title. Kept in memory only, and only of a book that may be told of.
    let held = null;

    // Only an event that says in so many words that the book isn't private.
    // Omabook before 0.8.1 says nothing of it, so nothing is sent there.
    function may(event) { return !!event && event.private === false; }

    function body(name, title) {
        const said = {event: name, time: new Date().toISOString(), computer: Settings.computer()};
        if (title && Settings.title())
            said.title = title;
        return said;
    }

    // What to send for a book.opened, or null for nothing.
    function opened(event) {
        held = null;
        if (!may(event))
            return null;
        const title = event.book && typeof event.book.title === "string" ? event.book.title : "";
        held = {id: event.id, title: title};
        return body("book.opened", title);
    }

    // What to send for a book.closed, or null for nothing. The title is the one
    // the same book was opened with, never one looked up now: by then the
    // number may name a book of another library.
    function closed(event) {
        const was = held;
        held = null;
        if (!may(event))
            return null;
        return body("book.closed", was && was.id === event.id ? was.title : "");
    }

    return {opened: opened, closed: closed};
})();
