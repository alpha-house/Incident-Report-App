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
