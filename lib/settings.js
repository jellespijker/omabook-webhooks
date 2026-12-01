// Settings: what the person chose: where to send, what this computer is
// called, and whether a book's title goes along.
//
// The address is a secret of sorts (whoever has it can set the automation
// off). Omabook has no secret store and no hidden form field for plugins, so
// it is kept in data/settings.json, which stays on this computer. What can be
// done is not to show it again: nothing here answers with it but address(),
// for Delivery, and no message quotes what was typed.
var Settings = (function () {
    "use strict";

    const longestName = 100;
    // A scheme, a host, and no spaces, control characters or backslashes.
    const web = /^https?:\/\/[^\s\u0000-\u001f\u007f\\\/?#][^\s\u0000-\u001f\u007f\\]*$/i;

    function text(value) { return typeof value === "string" ? value.trim() : ""; }

    // The scheme and the host of an address: no user name, path or query, which
    // is where a webhook keeps its secret.
    function place(address) {
        const parts = /^(https?:\/\/)([^\/?#]*)/i.exec(address);
        return parts ? parts[1].toLowerCase() + parts[2].slice(parts[2].lastIndexOf("@") + 1) : "";
    }

    function valid(address) { return web.test(address) && /^https?:\/\/[^:]/i.test(place(address)); }

    // The saved address: "" when there is none, or what is saved isn't one.
    function address() {
        const saved = text(omabook.settings.get("url", ""));
        return valid(saved) ? saved : "";
    }

    // Whether something is saved that can't be used (a file edited by hand).
    function broken() { return omabook.settings.get("url", "") !== "" && address() === ""; }

    function computer() { return text(omabook.settings.get("computer", "")).slice(0, longestName); }

    // Off unless it was switched on: nothing that is merely truthy counts.
    function title() { return omabook.settings.get("title", false) === true; }

    // What may be shown or printed.
    function shown() { return {address: place(address()), computer: computer(), title: title()}; }

    const checks = {
        url: function (value) {
            if (typeof value !== "string" || (value.trim() !== "" && !valid(value.trim())))
                throw new Error("The webhook address starts with http:// or https:// and has no spaces.");
            return value.trim();
        },
        computer: function (value) {
            if (typeof value !== "string" || value.trim().length > longestName)
                throw new Error("The computer's name is text of at most " + longestName + " characters.");
            return value.trim();
        },
        title: function (value) {
            if (typeof value !== "boolean")
                throw new Error("\"title\" is true or false.");
            return value;
        }
    };

    // Keeps what `changes` says of {url, computer, title}: all of it, or, when
    // any of it is wrong, none.
    function change(changes) {
        if (!changes || typeof changes !== "object" || Array.isArray(changes))
            throw new Error("The settings are an object with url, computer or title.");
        const checked = Object.keys(changes).map(function (key) {
            if (!Object.prototype.hasOwnProperty.call(checks, key))
                throw new Error("The settings are url, computer and title.");
            return [key, checks[key](changes[key])];
        });
        checked.forEach(function (one) { omabook.settings.set(one[0], one[1]); });
        return shown();
    }

    return {address: address, broken: broken, computer: computer, title: title, shown: shown, change: change};
})();
