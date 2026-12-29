$(function() {
    function ETAModel() {
        var self = this;
        self.ETA = ko.observable("-");
        self.onBeforeBinding = function() {
            var element = $("#state").find(".accordion-inner .progress, .accordion-inner [data-bind*='progressbar']").first();
            if (element.length) {
                element.before(gettext("ETA") + ": <strong id='ETA_string' data-bind=\"text: ETA\"></strong><br>");
            }
        };
        self.onDataUpdaterPluginMessage = function(plugin, data) {
            if (plugin === "display_eta") {
                self.ETA(data.eta_string);
            }
        };
    }

    OCTOPRINT_VIEWMODELS.push({
        construct: ETAModel,
        // Depend on printerStateViewModel so it binds #state_wrapper (and initializes
        // its progressbar element) before ETAModel inserts and binds #ETA_string.
        dependencies: ["printerStateViewModel"],
        elements: ["#ETA_string"]
    });
});


