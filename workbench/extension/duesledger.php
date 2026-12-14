<?php
/** Restrict financial exports to administrators. */
function duesledger_civicrm_alterAPIPermissions($entity, $action, &$params, &$permissions) {
  if (strtolower($entity) === 'duesledger') {
    $permissions[$entity][$action] = ['administer CiviCRM'];
  }
}

function duesledger_civicrm_config(&$config) {
  if (!in_array(__DIR__, explode(PATH_SEPARATOR, get_include_path()), TRUE)) {
    set_include_path(__DIR__ . PATH_SEPARATOR . get_include_path());
  }
}
