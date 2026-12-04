"""
Created by Madison Rickman with the help of AI - 12/3/26
"""

"""
Comprehensive pytest suite for the Wishlist Tagging System.
Covers:
  1. WishlistService unit tests (normalization, validation, model contracts, DB error handling)
  2. Flask wishlist_bp route integration tests (auth, status codes, JSON payloads, URL encoding)
"""

"""
Comprehensive unittest suite for the Wishlist Tagging System (zero external test dependencies).
Run with: python -m unittest -v test_wishlist_tags.py
"""

import sys
import unittest
from pathlib import Path
from unittest.mock import call, patch
from flask import Flask

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

# ============================================================================
# UPDATE THESE TWO MODULE PATHS TO MATCH YOUR REPO STRUCTURE
# ============================================================================
import services.wishlist_service as service_module
import routes.wishlist as routes_module

from services.wishlist_service import WishlistService
from routes.wishlist import wishlist_bp


# ============================================================================
# 1. SERVICE LAYER UNIT TESTS (WishlistService)
# ============================================================================

class TestWishlistService(unittest.TestCase):
    def setUp(self):
        self.service = WishlistService()

    # --- add_new_tag_to_item ---
    def test_add_tag_normalizes_whitespace_and_case(self):
        with patch.object(
            service_module,
            "add_tag_to_item",
            return_value={"user_id": 1, "listing_id": 42, "tags": ["winter fits"]},
        ) as mock_model:
            success, msg = self.service.add_new_tag_to_item(1, 42, "  Winter Fits  ")

        self.assertTrue(success)
        self.assertIsInstance(msg, str)
        mock_model.assert_called_once_with(1, 42, "winter fits")

    def test_add_tag_rejects_invalid_inputs(self):
        invalid_cases = [
            (None, 42, "gift"),
            (0, 42, "gift"),
            (1, None, "gift"),
            (1, 0, "gift"),
            (1, 42, ""),
            (1, 42, "   "),
            (1, 42, None),
            (1, 42, 123),
            (1, 42, "a" * 51),
        ]
        with patch.object(service_module, "add_tag_to_item") as mock_model:
            for user_id, listing_id, tag in invalid_cases:
                with self.subTest(user_id=user_id, listing_id=listing_id, tag=tag):
                    success, msg = self.service.add_new_tag_to_item(user_id, listing_id, tag)
                    self.assertFalse(success)
                    self.assertIsInstance(msg, str)
            mock_model.assert_not_called()

    def test_add_tag_returns_not_found_when_model_returns_none(self):
        with patch.object(service_module, "add_tag_to_item", return_value=None):
            success, msg = self.service.add_new_tag_to_item(1, 999, "gift")

        self.assertFalse(success)
        self.assertEqual(msg, "Item is not in the user wishlist")

    def test_add_tag_catches_db_exception(self):
        with patch.object(
            service_module, "add_tag_to_item", side_effect=RuntimeError("DB connection lost")
        ):
            success, msg = self.service.add_new_tag_to_item(1, 42, "gift")

        self.assertFalse(success)
        self.assertEqual(msg, "An unexpected error occurred while adding tag")

    # --- get_user_taglist ---
    def test_get_user_taglist_returns_tags_and_empty_list(self):
        with patch.object(
            service_module, "get_all_tags", return_value=["gift", "urgent", "winter fits"]
        ) as mock_model:
            success, result = self.service.get_user_taglist(1)

        self.assertTrue(success)
        self.assertEqual(result, ["gift", "urgent", "winter fits"])
        mock_model.assert_called_once_with(1)

        with patch.object(service_module, "get_all_tags", return_value=[]):
            success_empty, result_empty = self.service.get_user_taglist(1)

        self.assertTrue(success_empty)
        self.assertEqual(result_empty, [])

    def test_get_user_taglist_rejects_missing_user_and_handles_db_error(self):
        with patch.object(service_module, "get_all_tags") as mock_model:
            success, msg = self.service.get_user_taglist(None)
            self.assertFalse(success)
            mock_model.assert_not_called()

        with patch.object(service_module, "get_all_tags", side_effect=Exception("DB timeout")):
            success, msg = self.service.get_user_taglist(1)
            self.assertFalse(success)

    # --- get_tagged_item_list ---
    def test_get_tagged_item_list_normalizes_tag(self):
        expected_items = [{"user_id": 1, "listing_id": 42, "tags": ["winter fits"]}]
        with patch.object(
            service_module, "get_tagged_items", return_value=expected_items
        ) as mock_model:
            success, result = self.service.get_tagged_item_list(1, "  Winter Fits  ")

        self.assertTrue(success)
        self.assertEqual(result, expected_items)
        mock_model.assert_called_once_with(1, "winter fits")

    def test_get_tagged_item_list_rejects_bad_tags(self):
        with patch.object(service_module, "get_tagged_items") as mock_model:
            s1, _ = self.service.get_tagged_item_list(1, "   ")
            s2, _ = self.service.get_tagged_item_list(1, "x" * 51)
            self.assertFalse(s1)
            self.assertFalse(s2)
            mock_model.assert_not_called()

    # --- remove_one_tag_from_item ---
    def test_remove_one_tag_from_item(self):
        with patch.object(
            service_module, "remove_tag_from_item", return_value=True
        ) as mock_model:
            success, _ = self.service.remove_one_tag_from_item(1, 42, "  Gift ")
            self.assertTrue(success)
            mock_model.assert_called_once_with(1, 42, "gift")

        with patch.object(service_module, "remove_tag_from_item", return_value=False):
            success, msg = self.service.remove_one_tag_from_item(1, 42, "gift")
            self.assertFalse(success)
            self.assertIn("not found", msg.lower())

    # --- update_tag ---
    def test_update_tag_normalizes_and_validates(self):
        with patch.object(
            service_module, "update_tag_on_item", return_value=True
        ) as mock_model:
            success, msg = self.service.update_tag(1, "  Old Tag ", "  NEW TAG  ")

        self.assertTrue(success)
        self.assertEqual(msg, "Successfully updated tag")
        mock_model.assert_called_once_with(1, "old tag", "new tag")

        with patch.object(service_module, "update_tag_on_item") as mock_model:
            s_noop, _ = self.service.update_tag(1, "Gift", "  gift  ")
            s_empty, _ = self.service.update_tag(1, "", "new")
            s_long, _ = self.service.update_tag(1, "a" * 51, "new")
            self.assertFalse(s_noop)
            self.assertFalse(s_empty)
            self.assertFalse(s_long)
            mock_model.assert_not_called()

        with patch.object(service_module, "update_tag_on_item", return_value=False):
            success, msg = self.service.update_tag(1, "missing", "new")
            self.assertFalse(success)
            self.assertEqual(msg, "No wishlist items found with that tag")

    # --- remove_tag ---
    def test_remove_tag_globally_iterates_items(self):
        matching_items = [
            {"user_id": 1, "listing_id": 10, "tags": ["sale"]},
            {"user_id": 1, "listing_id": 20, "tags": ["sale", "gift"]},
        ]
        with patch.object(
            service_module, "get_tagged_items", return_value=matching_items
        ) as mock_get, patch.object(
            service_module, "remove_tag_from_item", return_value=True
        ) as mock_remove:
            success, msg = self.service.remove_tag(1, "  SALE ")

        self.assertTrue(success)
        self.assertEqual(msg, "Tag was successfully deleted")
        mock_get.assert_called_once_with(1, "sale")
        mock_remove.assert_has_calls([call(1, 10, "sale"), call(1, 20, "sale")])

        with patch.object(service_module, "get_tagged_items", return_value=[]):
            success, msg = self.service.remove_tag(1, "nonexistent")
            self.assertFalse(success)
            self.assertEqual(msg, "Tag was not found in the list")


# ============================================================================
# 2. FLASK ROUTE INTEGRATION TESTS (wishlist_bp)
# ============================================================================

class TestWishlistRoutes(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.secret_key = "test-secret-key"
        self.app.register_blueprint(wishlist_bp)
        self.client = self.app.test_client()

    def test_all_routes_return_401_when_unauthenticated(self):
        endpoints = [
            ("GET", "/wishlist/tags", None),
            ("POST", "/wishlist/42/tags", {"tag": "gift"}),
            ("PATCH", "/wishlist/tags", {"old_tag": "a", "new_tag": "b"}),
            ("DELETE", "/wishlist/tags/gift", None),
            ("DELETE", "/wishlist/42/tags/gift", None),
            ("GET", "/wishlist/tags/gift/items", None),
        ]
        with patch.object(routes_module, "get_current_user", return_value=None):
            for method, url, payload in endpoints:
                with self.subTest(method=method, url=url):
                    kwargs = {"json": payload} if payload is not None else {}
                    res = self.client.open(url, method=method, **kwargs)
                    self.assertEqual(res.status_code, 401)
                    self.assertIn("Unauthorized", res.get_json()["error"])

    def test_get_wishlist_tags_200_and_500(self):
        with patch.object(routes_module, "get_current_user", return_value={"id": 101}):
            with patch.object(
                routes_module.wishlist_service,
                "get_user_taglist",
                return_value=(True, ["gift", "urgent"]),
            ) as mock_svc:
                res = self.client.get("/wishlist/tags")
                self.assertEqual(res.status_code, 200)
                self.assertEqual(res.get_json(), {"taglist": ["gift", "urgent"]})
                mock_svc.assert_called_once_with(101)

            with patch.object(
                routes_module.wishlist_service,
                "get_user_taglist",
                return_value=(False, "Failed to retrieve taglist for user."),
            ):
                res = self.client.get("/wishlist/tags")
                self.assertEqual(res.status_code, 500)

    def test_create_tag_201_400_404_500(self):
        with patch.object(routes_module, "get_current_user", return_value={"id": 101}):
            with self.client.session_transaction() as sess:
                sess["user_id"] = 101

            with patch.object(
                routes_module.wishlist_service,
                "add_new_tag_to_item",
                return_value=(True, "Tag added successfully"),
            ) as mock_svc, patch.object(routes_module, "track_interest") as mock_track:
                res = self.client.post("/wishlist/42/tags", json={"tag": "gift"})
                self.assertEqual(res.status_code, 201)
                mock_svc.assert_called_once_with(101, 42, "gift")
                mock_track.assert_called_once_with(42, 101, "wishlist")

            # 400 invalid JSON / missing tag
            for bad_kwargs in [
                {"data": "not-json", "content_type": "text/plain"},
                {"json": {}},
                {"json": {"tag": "   "}},
            ]:
                res = self.client.post("/wishlist/42/tags", **bad_kwargs)
                self.assertEqual(res.status_code, 400)

            # 404 item not in wishlist
            with patch.object(
                routes_module.wishlist_service,
                "add_new_tag_to_item",
                return_value=(False, "Item is not in the user wishlist"),
            ):
                res = self.client.post("/wishlist/999/tags", json={"tag": "gift"})
                self.assertEqual(res.status_code, 404)

            # 500 service failure
            with patch.object(
                routes_module.wishlist_service,
                "add_new_tag_to_item",
                return_value=(False, "An unexpected error occurred while adding tag"),
            ):
                res = self.client.post("/wishlist/42/tags", json={"tag": "gift"})
                self.assertEqual(res.status_code, 500)

    def test_rename_tag_200_400_404_500(self):
        with patch.object(routes_module, "get_current_user", return_value={"id": 101}):
            with patch.object(
                routes_module.wishlist_service,
                "update_tag",
                return_value=(True, "Successfully updated tag"),
            ) as mock_svc:
                res = self.client.patch("/wishlist/tags", json={"old_tag": "a", "new_tag": "b"})
                self.assertEqual(res.status_code, 200)
                mock_svc.assert_called_once_with(101, "a", "b")

            res = self.client.patch("/wishlist/tags", json={"old_tag": "a"})
            self.assertEqual(res.status_code, 400)

            with patch.object(
                routes_module.wishlist_service,
                "update_tag",
                return_value=(False, "No wishlist items found with that tag"),
            ):
                res = self.client.patch("/wishlist/tags", json={"old_tag": "x", "new_tag": "y"})
                self.assertEqual(res.status_code, 404)

            with patch.object(
                routes_module.wishlist_service,
                "update_tag",
                return_value=(False, "Failed to update tag."),
            ):
                res = self.client.patch("/wishlist/tags", json={"old_tag": "x", "new_tag": "y"})
                self.assertEqual(res.status_code, 500)

    def test_delete_tag_globally_200_400_404_500(self):
        with patch.object(routes_module, "get_current_user", return_value={"id": 101}):
            with patch.object(
                routes_module.wishlist_service,
                "remove_tag",
                return_value=(True, "Tag was successfully deleted"),
            ) as mock_svc:
                res = self.client.delete("/wishlist/tags/winter%20fits")
                self.assertEqual(res.status_code, 200)
                mock_svc.assert_called_once_with(101, "winter fits")

            with patch.object(
                routes_module.wishlist_service,
                "remove_tag",
                return_value=(False, "Tag was not found in the list"),
            ):
                res = self.client.delete("/wishlist/tags/unknown")
                self.assertEqual(res.status_code, 404)

            with patch.object(
                routes_module.wishlist_service,
                "remove_tag",
                return_value=(False, "tag cannot be empty"),
            ):
                res = self.client.delete("/wishlist/tags/%20%20%20")
                self.assertEqual(res.status_code, 400)

            with patch.object(
                routes_module.wishlist_service,
                "remove_tag",
                return_value=(False, "Failed to remove tag."),
            ):
                res = self.client.delete("/wishlist/tags/sale")
                self.assertEqual(res.status_code, 500)

    def test_remove_tag_from_item_200_400_404_500(self):
        with patch.object(routes_module, "get_current_user", return_value={"id": 101}):
            with patch.object(
                routes_module.wishlist_service,
                "remove_one_tag_from_item",
                return_value=(True, "Tag removed from item"),
            ) as mock_svc:
                res = self.client.delete("/wishlist/42/tags/winter%20fits")
                self.assertEqual(res.status_code, 200)
                mock_svc.assert_called_once_with(101, 42, "winter fits")

            with patch.object(
                routes_module.wishlist_service,
                "remove_one_tag_from_item",
                return_value=(False, "Tag not found on this item"),
            ):
                res = self.client.delete("/wishlist/42/tags/missing")
                self.assertEqual(res.status_code, 404)

            with patch.object(
                routes_module.wishlist_service,
                "remove_one_tag_from_item",
                return_value=(False, "tag cannot be empty"),
            ):
                res = self.client.delete("/wishlist/42/tags/%20%20")
                self.assertEqual(res.status_code, 400)

            with patch.object(
                routes_module.wishlist_service,
                "remove_one_tag_from_item",
                return_value=(False, "Failed to remove tag from item"),
            ):
                res = self.client.delete("/wishlist/42/tags/gift")
                self.assertEqual(res.status_code, 500)

    def test_get_items_by_tag_200_400_500(self):
        sample_items = [{"user_id": 101, "listing_id": 42, "tags": ["winter fits"]}]
        with patch.object(routes_module, "get_current_user", return_value={"id": 101}):
            with patch.object(
                routes_module.wishlist_service,
                "get_tagged_item_list",
                return_value=(True, sample_items),
            ) as mock_svc:
                res = self.client.get("/wishlist/tags/winter%20fits/items")
                self.assertEqual(res.status_code, 200)
                self.assertEqual(res.get_json(), {"items": sample_items})
                mock_svc.assert_called_once_with(101, "winter fits")

            with patch.object(
                routes_module.wishlist_service,
                "get_tagged_item_list",
                return_value=(True, []),
            ):
                res = self.client.get("/wishlist/tags/unmatched/items")
                self.assertEqual(res.status_code, 200)
                self.assertEqual(res.get_json(), {"items": []})

            res = self.client.get("/wishlist/tags/%20%20%20/items")
            self.assertEqual(res.status_code, 400)

            with patch.object(
                routes_module.wishlist_service,
                "get_tagged_item_list",
                return_value=(False, "Failed to retrieve tagged item list."),
            ):
                res = self.client.get("/wishlist/tags/gift/items")
                self.assertEqual(res.status_code, 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)