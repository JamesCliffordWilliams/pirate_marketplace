# Pirate Market - Buyer and seller security tests
# Added by Aniya Hopson 12/2/26
# 1. Controllers must get the user from the login session, never from X-User-Id / X-User-Role headers.
# 2. Messages can only be about a listing that the sender or the receiver sells.
# Uses fakes, so no real database is needed.

import os
import sys
import unittest
from unittest.mock import patch

BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path += [os.path.dirname(BACKEND_ROOT), BACKEND_ROOT]
os.environ.setdefault("SECRET_KEY", "pirate-market-test-key")  # the app won't start without one

from flask import session
from app import create_app
from utils.current_user import get_session_user
from services.message_service import MessageService
import controllers.storefront_controller as storefront_controller
import controllers.listing_controller as listing_controller
import controllers.wishlist_controller as wishlist_controller
import controllers.purchase_controller as purchase_controller
import controllers.return_controller as return_controller

CONTROLLERS = [storefront_controller, listing_controller, wishlist_controller,
               purchase_controller, return_controller]
FAKE_HEADERS = {"X-User-Id": "99", "X-User-Role": "admin"}



# ---------------------------------------------------------------------------
# Who is making the request
# ---------------------------------------------------------------------------
class TestSessionUser(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True

    def test_nobody_logged_in_returns_none(self):
        with self.app.test_request_context("/"):
            self.assertIsNone(get_session_user())

    def test_logged_in_user_comes_from_session(self):
        with self.app.test_request_context("/"):
            session["user_id"] = 5
            session["role"] = "user"
            self.assertEqual(get_session_user(), {"id": 5, "role": "user"})

    def test_fake_headers_alone_do_not_log_anyone_in(self):
        for controller in CONTROLLERS:
            with self.app.test_request_context("/", headers=FAKE_HEADERS):
                self.assertIsNone(controller.get_current_user(), controller.__name__)

    def test_fake_headers_cannot_switch_to_another_user(self):
        for controller in CONTROLLERS:
            with self.app.test_request_context("/", headers=FAKE_HEADERS):
                session["user_id"] = 5
                self.assertEqual(controller.get_current_user()["id"], 5, controller.__name__)

    def test_fake_headers_cannot_make_someone_admin(self):
        for controller in CONTROLLERS:
            with self.app.test_request_context("/", headers=FAKE_HEADERS):
                session["user_id"] = 5
                session["role"] = "user"
                self.assertEqual(controller.get_current_user()["role"], "user", controller.__name__)

    def test_purchase_history_needs_a_real_login(self):
        client = self.app.test_client()
        response = client.get("/api/purchases", headers=FAKE_HEADERS)
        self.assertEqual(response.status_code, 401)

    def test_wishlist_needs_a_real_login(self):
        client = self.app.test_client()
        response = client.get("/api/wishlist", headers=FAKE_HEADERS)
        self.assertEqual(response.status_code, 401)



# ---------------------------------------------------------------------------
# Messages about a listing
# ---------------------------------------------------------------------------
BUYER, SELLER, STRANGER = 1, 2, 3

class TestMessageListing(unittest.TestCase):

    def setUp(self):
        self.service = MessageService()
        base = "services.message_service."
        patch(base + "user_exists", return_value=True).start()
        self.mock_owner = patch(base + "listing_owner_id").start()
        self.mock_insert = patch(base + "insert_message", return_value={"id": 10}).start()

    def tearDown(self):
        patch.stopall()

    def test_buyer_can_message_seller_about_sellers_listing(self):
        self.mock_owner.return_value = SELLER
        ok, msg, _ = self.service.send(BUYER, SELLER, "Is this still available?", 50)
        self.assertTrue(ok)
        self.mock_insert.assert_called_once_with(BUYER, SELLER, "Is this still available?", 50)

    def test_seller_can_reply_about_their_own_listing(self):
        self.mock_owner.return_value = SELLER
        ok, _, _ = self.service.send(SELLER, BUYER, "Yes it is!", 50)
        self.assertTrue(ok)

    def test_listing_from_someone_else_is_rejected(self):
        self.mock_owner.return_value = STRANGER
        ok, msg, _ = self.service.send(BUYER, SELLER, "Look at this", 50)
        self.assertFalse(ok)
        self.assertIn("isn't part of this conversation", msg)
        self.mock_insert.assert_not_called()

    def test_listing_that_does_not_exist_is_rejected(self):
        self.mock_owner.return_value = None
        ok, _, _ = self.service.send(BUYER, SELLER, "Hi", 999)
        self.assertFalse(ok)
        self.mock_insert.assert_not_called()

    def test_message_without_a_listing_still_works(self):
        ok, _, _ = self.service.send(BUYER, SELLER, "Hi", None)
        self.assertTrue(ok)
        self.mock_owner.assert_not_called()

    def test_conversation_adds_listing_titles(self):
        messages = [{"id": 1, "listing_id": 50}, {"id": 2, "listing_id": None}]
        with patch("services.message_service.mark_conversation_read"), \
             patch("services.message_service.get_conversation", return_value=messages), \
             patch("services.message_service.get_listing_titles", return_value={50: "Hampton hoodie"}) as titles:
            result = self.service.conversation(BUYER, SELLER)
        titles.assert_called_once_with({50})
        self.assertEqual(result[0]["listing_title"], "Hampton hoodie")
        self.assertIsNone(result[1]["listing_title"])


class TestMessageController(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True

    def setUp(self):
        self.client = self.app.test_client()
        with self.client.session_transaction() as sess:
            sess["user"] = "buyer1"
            sess["user_id"] = BUYER

    def test_listing_id_must_be_a_number(self):
        for bad in ["50", True, 5.5, [50]]:
            response = self.client.post("/api/messages",
                                        json={"receiver_id": SELLER, "body": "Hi", "listing_id": bad})
            self.assertEqual(response.status_code, 400, bad)



# ---------------------------------------------------------------------------
# Message seller button on the product page
# ---------------------------------------------------------------------------
class TestMessageSellerButton(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True

    def setUp(self):
        listing = {"id": 50, "storefront_id": 8, "title": "Hampton hoodie", "description": "",
                   "price": 25, "status": "ACTIVE", "quantity_on_hand": 3, "is_made_to_order": False,
                   "image_url": None, "category": None}
        storefront = {"id": 8, "owner_id": SELLER, "brand_name": "Pirate Threads",
                      "logo_url": None, "is_active": True}
        patch("models.listing_model.get_listing_by_id", return_value=listing).start()
        patch("models.listing_model.get_images_for_listing", return_value=[]).start()
        patch("models.listing_model.get_sizes_for_listing", return_value=[]).start()
        patch("controllers.storefront_controller.get_storefront_by_id", return_value=storefront).start()
        patch("controllers.storefront_controller.get_review_summary",
              return_value={"count": 0, "average": None, "reviews": []}).start()
        patch("controllers.storefront_controller.has_completed_purchase", return_value=False).start()
        self.client = self.app.test_client()

    def tearDown(self):
        patch.stopall()

    def view_as(self, user_id):
        with self.client.session_transaction() as sess:
            sess["user"] = f"user{user_id}"
            sess["user_id"] = user_id
        return self.client.get("/listings/50")

    def test_buyer_sees_message_seller_link_with_listing(self):
        response = self.view_as(BUYER)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Message seller", response.data)
        self.assertIn(f"to={SELLER}".encode(), response.data)
        self.assertIn(b"listing=50", response.data)

    def test_seller_does_not_see_button_on_own_listing(self):
        response = self.view_as(SELLER)
        self.assertNotIn(b"Message seller", response.data)


if __name__ == "__main__":
    unittest.main()