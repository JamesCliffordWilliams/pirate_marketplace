# Pirate Market - a buyer can only request a return on their own order
# Added by James Williams 12/3/26
# Uses mocks, so it never touches a database.

import os
import sys
import unittest
from unittest.mock import patch

BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path += [os.path.dirname(BACKEND_ROOT), BACKEND_ROOT]

from services import return_service

BUYER = {"id": 7, "role": "user"}
FORM = {"order_number": "pm-261203-ab12cd", "reason": "Wrong size", "has_damage": "no"}


class ReturnOwnershipTests(unittest.TestCase):

    @patch.object(return_service, "create_return_record", side_effect=lambda **kw: kw)
    @patch.object(return_service, "find_buyer_order_number", return_value="PM-261203-AB12CD")
    def test_own_order_is_saved_with_stored_order_number(self, find_order, create_record):
        saved = return_service.create_return_service(BUYER, FORM)
        find_order.assert_called_once_with(7, "pm-261203-ab12cd")
        self.assertEqual(saved["order_number"], "PM-261203-AB12CD")
        self.assertEqual(saved["user_id"], 7)

    @patch.object(return_service, "create_return_record")
    @patch.object(return_service, "find_buyer_order_number", return_value=None)
    def test_someone_elses_or_made_up_order_is_rejected(self, find_order, create_record):
        with self.assertRaises(Exception) as ctx:
            return_service.create_return_service(BUYER, FORM)
        self.assertEqual(str(ctx.exception), return_service.ORDER_NOT_FOUND_MESSAGE)
        create_record.assert_not_called()

    @patch.object(return_service, "find_buyer_order_number")
    def test_logged_out_user_is_rejected_before_any_lookup(self, find_order):
        with self.assertRaises(Exception):
            return_service.check_return_order(None, FORM)
        find_order.assert_not_called()


if __name__ == "__main__":
    unittest.main()
