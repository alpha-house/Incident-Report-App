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
