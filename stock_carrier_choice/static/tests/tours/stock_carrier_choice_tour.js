import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("stock_carrier_choice_barcode_tour", {
    steps: () => [
        // Point 1: the transfer is open on the barcode terminal and can be validated.
        { trigger: ".o_barcode_client_action .o_validate_page:enabled", run: "click" },
        // Point 2: validating without carrier opens the carrier choice wizard.
        { trigger: ".modal .modal-title:contains('Choose the carrier')" },
        { trigger: ".modal .o_data_row td[name='carrier_id']", run: "click" },
        { trigger: ".modal .o_data_row [name='carrier_id'] input", run: "edit Carrier FR" },
        // Point 3: only the carriers allowed for the transfer are proposed.
        {
            trigger: ".o-autocomplete--dropdown-menu:not(:has(a:contains('Carrier BE only')))",
        },
        { trigger: ".o-autocomplete--dropdown-item a:contains('Carrier FR')", run: "click" },
        { trigger: ".modal button[name='action_confirm']", run: "click" },
        // Point 4: validation resumes and succeeds on the terminal.
        { trigger: ".o_notification_bar.bg-success" },
    ],
});
