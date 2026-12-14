<?php
/**
 * Export one page of dated memberships at the current minimum fee.
 * Never send constituent names or payment credentials to the analyst.
 */
function civicrm_api3_duesledger_export($params) {
  if (!CRM_Core_Permission::check('administer CiviCRM') && PHP_SAPI !== 'cli') {
    throw new API_Exception('Administrator permission required.');
  }
  $limit = max(1, min(500, (int) ($params['limit'] ?? 100)));
  $offset = max(0, (int) ($params['offset'] ?? 0));
  $records = \Civi\Api4\Membership::get(FALSE)
    ->addSelect('id', 'start_date', 'end_date', 'membership_type_id.minimum_fee')
    ->addWhere('end_date', 'IS NOT NULL')
    ->addWhere('start_date', 'IS NOT NULL')
    ->addWhere('is_test', '=', FALSE)
    ->addOrderBy('id', 'ASC')
    ->setLimit($limit)->setOffset($offset)->execute();
  $rows = [];
  foreach ($records as $record) {
    $fee = (int) round(100 * (float) $record['membership_type_id.minimum_fee']);
    $rows[] = [
      'id' => (string) $record['id'], 'start' => substr($record['start_date'],0,10),
      'end' => substr($record['end_date'],0,10), 'pence' => $fee,
      'instalments' => 1, 'basis' => 'type minimum fee, verify against agreement'
    ];
  }
  return civicrm_api3_create_success($rows, $params, 'Duesledger', 'export');
}
