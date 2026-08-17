function saveAndNew(executionContext) {
  var formContext = executionContext.getFormContext
    ? executionContext.getFormContext()
    : Xrm.Page; // fallback for older libs

  // 59 = Save & New
  formContext.data.entity.save("saveandnew");
}





// cp_/js/incident.ribbontools.js
function refreshRibbon(executionContext){
  var formContext = executionContext.getFormContext();
  formContext.ui.refreshRibbon(); // forces reevaluation of rules
}


function onSaveAdditionalClients(executionContext) {
  var fc = executionContext.getFormContext();
  var args = executionContext.getEventArgs();

  // 59 = Save & New
  if (args.getSaveMode() !== 59) return;



  // Save current record, then open new with cp_reportingreference only
  fc.data.save().then(function () {
    var reportingRef = null;
    var attr = fc.getAttribute("cp_reportingreference");
    if (attr) reportingRef = attr.getValue();

    var formParams = {};
    if (reportingRef) formParams["cp_multipleclientsreference"] = reportingRef;

    Xrm.Navigation.openForm({ entityName: "cp_incidentreport" }, formParams);
  });
}




