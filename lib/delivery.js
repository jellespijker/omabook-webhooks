// Delivery: the one request. It is made once: no retry and no queue, since an
// automation that fires late is worse than one that doesn't fire.
//
// Nothing logged here names the address, and what omabook.http rejects with is
// never passed on: its words can carry the whole address.
var Delivery = (function () {
    "use strict";

    function failed(name, how) { console.warn("Webhooks: " + name + " was not delivered: " + how); }

    // Sends what Report made; null means there is nothing to send. Answers a
    // promise that never rejects.
    function send(body) {
        if (!body)
            return Promise.resolve();
        const target = Settings.address();
        if (!target) {
            if (Settings.broken())
                failed(body.event, "the saved webhook address isn't an http or https address.");
            return Promise.resolve();
        }
        return omabook.http.post(target, body).then(function (answer) {
            if (!answer.ok)
                failed(body.event, "the webhook answered " + Number(answer.status) + ".");
        }, function () {
            failed(body.event, "the webhook couldn't be reached.");
        });
    }

    return {send: send};
})();
