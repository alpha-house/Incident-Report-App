/* This function checks the value of cp_arethereadditionalclientsinvolved and uses the form context UI to show/hide the Save buttons. In a model-driven form, 
the standard Save buttons can be controlled via the Ribbon. We will use the Client API to set their visibility if possible, 
or design Ribbon Enable/Display Rules that call this function to determine visibility. 
(In Ribbon Workbench, you can tie a command’s enable rule to a JS function returning true/false.)
*/


function show_save_and_new(executionContext) {
    var formContext = executionContext.getFormContext();
    var fieldValue = formContext.getAttribute("cp_arethereadditionalclientsinvolved").getValue();
    if (fieldValue === 121570000) { // "Yes" selected
        // Hide standard Save and Save&Close, Show Save&New
        Xrm.Page.ui.controls.get("save").setVisible(false);
        Xrm.Page.ui.controls.get("saveandclose").setVisible(false);
        Xrm.Page.ui.controls.get("saveandnew").setVisible(true);
    } else if (fieldValue === 121570001) { // "No" selected
        // Show Save and Save&Close, Hide Save&New
        Xrm.Page.ui.controls.get("save").setVisible(true);
        Xrm.Page.ui.controls.get("saveandclose").setVisible(true);
        Xrm.Page.ui.controls.get("saveandnew").setVisible(false);
    }
}

/* Sets any number of fields to the "required" business-requirement level when the form loads.
Accepts a variable number of field logical names after executionContext, e.g.:
    set_fields_required_on_load(executionContext, "cp_dateofincident", "cp_incidentrecordedby")
or a single array of names, e.g.:
    set_fields_required_on_load(executionContext, ["cp_dateofincident", "cp_incidentrecordedby"])
A field missing from the current form (e.g. a field that only exists on some business-unit
variants) is skipped with a console warning rather than throwing.
*/
function set_fields_required_on_load(executionContext) {
    var formContext = executionContext.getFormContext();

    var fieldNames = Array.prototype.slice.call(arguments, 1);
    if (fieldNames.length === 1 && Array.isArray(fieldNames[0])) {
        fieldNames = fieldNames[0];
    }

    fieldNames.forEach(function (fieldName) {
        var attribute = formContext.getAttribute(fieldName);
        if (attribute) {
            attribute.setRequiredLevel("required");
        } else {
            console.warn("set_fields_required_on_load: '" + fieldName + "' is not a field on this form; skipped.");
        }
    });
}

/* Shows/hides a tab based on whether another field currently equals a given value, and keeps
any fields that only make sense while that tab is visible from silently blocking Save when
they're required but hidden (Dataverse still enforces "required" on a hidden field, with no
visible control for the user to fill in).

Wire this up on BOTH:
  - OnLoad  -> sets the correct initial state when a record is opened
  - OnChange of the condition field -> keeps the tab/required-fields in sync live as the user changes it
Both events should call this function with the exact same parameters.

Parameters (after executionContext):
  tabName            - the tab's name, e.g. "vehicle_incident"
  conditionFieldName - logical name of the field that controls visibility, e.g. "cp_vehicleincident"
  expectedValue      - the value that means "show the tab", e.g. true for a Two Options field,
                        or a choice's numeric value (e.g. 121570000)
  ...requiredFieldNames (optional) - any number of field logical names, or a single array of
                        them, that should switch to "required" when the tab is shown and back
                        to "none" (not required) when it's hidden. Omit entirely if the tab has
                        no required fields.

Example (typed into the form designer's Parameters box, comma-separated, each token quoted
except expectedValue and any bare numbers):
    "vehicle_incident","cp_vehicleincident",true,"cp_vehicle","cp_licenseplate","cp_vin"

A tab, condition field, or required field missing from the current form is skipped with a
console warning rather than throwing.
*/
function set_tab_visibility_by_field(executionContext, tabName, conditionFieldName, expectedValue) {
    var formContext = executionContext.getFormContext();

    var requiredFieldNames = Array.prototype.slice.call(arguments, 4);
    if (requiredFieldNames.length === 1 && Array.isArray(requiredFieldNames[0])) {
        requiredFieldNames = requiredFieldNames[0];
    }

    var tab = formContext.ui.tabs.get(tabName);
    if (!tab) {
        console.warn("set_tab_visibility_by_field: no tab named '" + tabName + "' on this form.");
        return;
    }

    var conditionAttribute = formContext.getAttribute(conditionFieldName);
    if (!conditionAttribute) {
        console.warn("set_tab_visibility_by_field: no field named '" + conditionFieldName + "' on this form.");
        return;
    }

    var shouldShow = (conditionAttribute.getValue() === expectedValue);
    tab.setVisible(shouldShow);

    requiredFieldNames.forEach(function (fieldName) {
        var attribute = formContext.getAttribute(fieldName);
        if (attribute) {
            attribute.setRequiredLevel(shouldShow ? "required" : "none");
        } else {
            console.warn("set_tab_visibility_by_field: '" + fieldName + "' is not a field on this form; skipped.");
        }
    });
}
