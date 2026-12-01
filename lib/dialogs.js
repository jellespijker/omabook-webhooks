// Dialogs: the settings form of the command "Webhooks: settings".
var Dialogs = (function () {
    "use strict";

    // The saved address is never filled in: the form shows its fields in the
    // clear, so an empty field means "keep what is saved".
    function form() {
        const now = Settings.shown();
        const saved = now.address !== "" || Settings.broken();
        const fields = [{
            id: "url", label: saved ? "New webhook address" : "Webhook address", type: "text",
            placeholder: "https://…", value: "",
            help: "Where to send. Anyone who has it can set your automation off, so treat it like a password."
        }];
        if (saved)
            fields.push({id: "forget", label: "Forget the saved address", type: "toggle", value: false});
        fields.push({
            id: "computer", label: "This computer's name", type: "text", value: now.computer,
            help: "Sent with each event, so an automation can tell your computers apart. May be left empty."
        }, {
            id: "title", label: "Send the book's title", type: "toggle", value: now.title,
            help: "Off: only that a book was opened or closed. Private books are never told of, either way."
        });
        let intro = "No address is saved, so nothing is sent.";
        if (now.address)
            intro = "An address at " + now.address + " is saved and isn't shown again. Leave the field empty to keep it.";
        else if (saved)
            intro = "What is saved isn't a webhook address, so nothing is sent.";
        return {title: "Webhooks", intro: intro, accept: "Save", fields: fields};
    }

    // What a filled-in form changes: a typed address replaces the saved one,
    // and without one it is kept, or forgotten when asked.
    function changes(answer) {
        const changed = {computer: answer.computer, title: answer.title};
        const typed = String(answer.url || "").trim();
        if (typed || answer.forget === true)
            changed.url = typed;
        return changed;
    }

    // Keeps a filled-in form; null is a form that was left, which changes nothing.
    function save(answer) {
        if (!answer)
            return;
        try {
            Settings.change(changes(answer));
        } catch (error) {
            omabook.say("Nothing was saved. " + error.message);
            return;
        }
        omabook.say("Webhooks: saved.");
    }

    function settings() { return omabook.ui.form(form()).then(save); }

    return {form: form, save: save, settings: settings};
})();
