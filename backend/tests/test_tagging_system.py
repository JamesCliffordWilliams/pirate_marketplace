"""
Created by Madison Rickman with the help of AI - 12/3/26
"""

"""
Comprehensive pytest suite for the Wishlist Tagging System.
Covers:
  1. WishlistService unit tests (normalization, validation, model contracts, DB error handling)
  2. Flask wishlist_bp route integration tests (auth, status codes, JSON payloads, URL encoding)
"""

from unittest.mock import call, patch
import pytest
from flask import Flask

# ============================================================================
# UPDATE THESE TWO MODULE PATHS TO MATCH YOUR REPO STRUCTURE
# ============================================================================
import services.wishlist_service as service_module
import routes.wishlist as routes_module

from services.wishlist_service import WishlistService
from routes.wishlist import wishlist_bp


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def service():
    """Returns a fresh WishlistService instance."""
    return WishlistService()


@pytest.fixture
def app():
    """Creates a minimal Flask test application with wishlist_bp registered."""
    flask_app = Flask(__name__)
    flask_app.config["TESTING"] = True
    flask_app.secret_key = "test-secret-key"
    flask_app.register_blueprint(wishlist_bp)
    return flask_app


@pytest.fixture
def client(app):
    """Returns a Flask test client."""
    return app.test_client()


@pytest.fixture
def mock_auth():
    """Mocks get_current_user() on the routes module to authenticate user_id=101."""
    with patch.object(routes_module, "get_current_user", return_value={"id": 101}) as mocked:
        yield mocked


@pytest.fixture
def mock_unauth():
    """Mocks get_current_user() to return None (missing/invalid X-User-Id)."""
    with patch.object(routes_module, "get_current_user", return_value=None) as mocked:
        yield mocked


# ============================================================================
# 1. SERVICE LAYER UNIT TESTS (WishlistService)
# ============================================================================

class TestAddNewTagToItem:
    def test_normalizes_whitespace_and_case_on_success(self, service):
        with patch.object(
            service_module,
            "add_tag_to_item",
            return_value={"user_id": 1, "listing_id": 42, "tags": ["winter fits"]},
        ) as mock_model:
            success, msg = service.add_new_tag_to_item(1, 42, "  Winter Fits  ")

        assert success is True
        assert isinstance(msg, str)
        mock_model.assert_called_once_with(1, 42, "winter fits")

    @pytest.mark.parametrize("bad_user_id", [None, 0, ""])
    def test_rejects_missing_user_id(self, service, bad_user_id):
        with patch.object(service_module, "add_tag_to_item") as mock_model:
            success, msg = service.add_new_tag_to_item(bad_user_id, 42, "gift")

        assert success is False
        assert "user" in msg.lower()
        mock_model.assert_not_called()

    @pytest.mark.parametrize("bad_listing_id", [None, 0, ""])
    def test_rejects_missing_listing_id(self, service, bad_listing_id):
        with patch.object(service_module, "add_tag_to_item") as mock_model:
            success, msg = service.add_new_tag_to_item(1, bad_listing_id, "gift")

        assert success is False
        assert "listing" in msg.lower()
        mock_model.assert_not_called()

    @pytest.mark.parametrize("bad_tag", ["", "   ", "\t\n", None, 123])
    def test_rejects_empty_or_non_string_tags(self, service, bad_tag):
        with patch.object(service_module, "add_tag_to_item") as mock_model:
            success, msg = service.add_new_tag_to_item(1, 42, bad_tag)

        assert success is False
        assert "empty" in msg.lower() or "string" in msg.lower()
        mock_model.assert_not_called()

    def test_rejects_tag_over_50_characters(self, service):
        long_tag = "a" * 51
        with patch.object(service_module, "add_tag_to_item") as mock_model:
            success, msg = service.add_new_tag_to_item(1, 42, long_tag)

        assert success is False
        assert "50" in msg
        mock_model.assert_not_called()

    def test_returns_not_found_when_model_returns_none(self, service):
        with patch.object(service_module, "add_tag_to_item", return_value=None):
            success, msg = service.add_new_tag_to_item(1, 999, "gift")

        assert success is False
        assert msg == "Item is not in the user wishlist"

    def test_catches_db_exception_cleanly(self, service):
        with patch.object(
            service_module, "add_tag_to_item", side_effect=RuntimeError("DB connection lost")
        ):
            success, msg = service.add_new_tag_to_item(1, 42, "gift")

        assert success is False
        assert msg == "An unexpected error occurred while adding tag"


class TestGetUserTaglist:
    def test_returns_sorted_tags_on_success(self, service):
        with patch.object(
            service_module, "get_all_tags", return_value=["gift", "urgent", "winter fits"]
        ) as mock_model:
            success, result = service.get_user_taglist(1)

        assert success is True
        assert result == ["gift", "urgent", "winter fits"]
        mock_model.assert_called_once_with(1)

    def test_returns_empty_list_when_user_has_no_tags(self, service):
        with patch.object(service_module, "get_all_tags", return_value=[]):
            success, result = service.get_user_taglist(1)

        assert success is True
        assert result == []

    def test_rejects_missing_user_id(self, service):
        with patch.object(service_module, "get_all_tags") as mock_model:
            success, msg = service.get_user_taglist(None)

        assert success is False
        assert "required" in msg.lower()
        mock_model.assert_not_called()

    def test_catches_db_exception_cleanly(self, service):
        with patch.object(service_module, "get_all_tags", side_effect=Exception("DB timeout")):
            success, msg = service.get_user_taglist(1)

        assert success is False
        assert isinstance(msg, str)


class TestGetTaggedItemList:
    def test_normalizes_tag_and_returns_matching_items(self, service):
        expected_items = [{"user_id": 1, "listing_id": 42, "tags": ["winter fits"]}]
        with patch.object(
            service_module, "get_tagged_items", return_value=expected_items
        ) as mock_model:
            success, result = service.get_tagged_item_list(1, "  Winter Fits  ")

        assert success is True
        assert result == expected_items
        mock_model.assert_called_once_with(1, "winter fits")

    def test_returns_empty_list_when_no_items_match(self, service):
        with patch.object(service_module, "get_tagged_items", return_value=[]):
            success, result = service.get_tagged_item_list(1, "nonexistent")

        assert success is True
        assert result == []

    def test_rejects_empty_and_oversized_tags(self, service):
        with patch.object(service_module, "get_tagged_items") as mock_model:
            s1, _ = service.get_tagged_item_list(1, "   ")
            s2, _ = service.get_tagged_item_list(1, "x" * 51)

        assert s1 is False
        assert s2 is False
        mock_model.assert_not_called()


class TestRemoveOneTagFromItem:
    def test_removes_tag_successfully(self, service):
        with patch.object(
            service_module, "remove_tag_from_item", return_value=True
        ) as mock_model:
            success, msg = service.remove_one_tag_from_item(1, 42, "  Gift ")

        assert success is True
        assert isinstance(msg, str)
        mock_model.assert_called_once_with(1, 42, "gift")

    def test_returns_false_when_tag_or_item_not_found(self, service):
        with patch.object(service_module, "remove_tag_from_item", return_value=False):
            success, msg = service.remove_one_tag_from_item(1, 42, "gift")

        assert success is False
        assert "not found" in msg.lower()

    def test_validates_inputs_before_calling_model(self, service):
        with patch.object(service_module, "remove_tag_from_item") as mock_model:
            s1, _ = service.remove_one_tag_from_item(None, 42, "gift")
            s2, _ = service.remove_one_tag_from_item(1, None, "gift")
            s3, _ = service.remove_one_tag_from_item(1, 42, "   ")

        assert s1 is False and s2 is False and s3 is False
        mock_model.assert_not_called()


class TestUpdateTag:
    def test_normalizes_both_tags_and_updates(self, service):
        with patch.object(
            service_module, "update_tag_on_item", return_value=True
        ) as mock_model:
            success, msg = service.update_tag(1, "  Old Tag ", "  NEW TAG  ")

        assert success is True
        assert msg == "Successfully updated tag"
        mock_model.assert_called_once_with(1, "old tag", "new tag")

    def test_rejects_noop_update_after_normalization(self, service):
        with patch.object(service_module, "update_tag_on_item") as mock_model:
            success, msg = service.update_tag(1, "Gift", "  gift  ")

        assert success is False
        assert "different" in msg.lower()
        mock_model.assert_not_called()

    def test_rejects_empty_or_oversized_tags(self, service):
        with patch.object(service_module, "update_tag_on_item") as mock_model:
            s1, _ = service.update_tag(1, "", "new")
            s2, _ = service.update_tag(1, "old", "   ")
            s3, m3 = service.update_tag(1, "a" * 51, "new")

        assert s1 is False and s2 is False and s3 is False
        assert "50" in m3
        mock_model.assert_not_called()

    def test_returns_not_found_message_when_model_returns_false(self, service):
        with patch.object(service_module, "update_tag_on_item", return_value=False):
            success, msg = service.update_tag(1, "missing", "new")

        assert success is False
        assert msg == "No wishlist items found with that tag"


class TestRemoveTagGlobally:
    def test_iterates_tagged_items_and_removes_tag_from_each(self, service):
        matching_items = [
            {"user_id": 1, "listing_id": 10, "tags": ["sale"]},
            {"user_id": 1, "listing_id": 20, "tags": ["sale", "gift"]},
        ]
        with patch.object(
            service_module, "get_tagged_items", return_value=matching_items
        ) as mock_get, patch.object(
            service_module, "remove_tag_from_item", return_value=True
        ) as mock_remove:
            success, msg = service.remove_tag(1, "  SALE ")

        assert success is True
        assert msg == "Tag was successfully deleted"
        mock_get.assert_called_once_with(1, "sale")
        mock_remove.assert_has_calls([call(1, 10, "sale"), call(1, 20, "sale")])
        assert mock_remove.call_count == 2

    def test_returns_not_found_when_no_items_have_tag(self, service):
        with patch.object(
            service_module, "get_tagged_items", return_value=[]
        ), patch.object(service_module, "remove_tag_from_item") as mock_remove:
            success, msg = service.remove_tag(1, "nonexistent")

        assert success is False
        assert msg == "Tag was not found in the list"
        mock_remove.assert_not_called()


# ============================================================================
# 2. FLASK ROUTE INTEGRATION TESTS (wishlist_bp)
# ============================================================================

class TestRouteAuthentication:
    @pytest.mark.parametrize(
        "method,url,payload",
        [
            ("GET", "/wishlist/tags", None),
            ("POST", "/wishlist/42/tags", {"tag": "gift"}),
            ("PATCH", "/wishlist/tags", {"old_tag": "a", "new_tag": "b"}),
            ("DELETE", "/wishlist/tags/gift", None),
            ("DELETE", "/wishlist/42/tags/gift", None),
            ("GET", "/wishlist/tags/gift/items", None),
        ],
    )
    def test_all_routes_return_401_when_unauthenticated(
        self, client, mock_unauth, method, url, payload
    ):
        kwargs = {"json": payload} if payload is not None else {}
        res = client.open(url, method=method, **kwargs)

        assert res.status_code == 401
        assert "Unauthorized" in res.get_json()["error"]


class TestGetWishlistTagsRoute:
    def test_200_returns_taglist(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "get_user_taglist",
            return_value=(True, ["gift", "urgent"]),
        ) as mock_svc:
            res = client.get("/wishlist/tags")

        assert res.status_code == 200
        assert res.get_json() == {"taglist": ["gift", "urgent"]}
        mock_svc.assert_called_once_with(101)

    def test_500_on_service_failure(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "get_user_taglist",
            return_value=(False, "Failed to retrieve taglist for user."),
        ):
            res = client.get("/wishlist/tags")

        assert res.status_code == 500
        assert res.get_json()["error"] == "Failed to retrieve taglist for user."


class TestCreateTagRoute:
    def test_201_adds_tag_and_tracks_interest_when_session_matches(self, client, mock_auth):
        with client.session_transaction() as sess:
            sess["user_id"] = 101

        with patch.object(
            routes_module.wishlist_service,
            "add_new_tag_to_item",
            return_value=(True, "Tag added successfully"),
        ) as mock_svc, patch.object(routes_module, "track_interest") as mock_track:
            res = client.post("/wishlist/42/tags", json={"tag": "gift"})

        assert res.status_code == 201
        assert res.get_json() == {"message": "Tag added successfully"}
        mock_svc.assert_called_once_with(101, 42, "gift")
        mock_track.assert_called_once_with(42, 101, "wishlist")

    def test_201_skips_track_interest_when_session_differs(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "add_new_tag_to_item",
            return_value=(True, "Tag added successfully"),
        ), patch.object(routes_module, "track_interest") as mock_track:
            res = client.post("/wishlist/42/tags", json={"tag": "gift"})

        assert res.status_code == 201
        mock_track.assert_not_called()

    @pytest.mark.parametrize(
        "request_kwargs",
        [
            {"data": "not-json", "content_type": "text/plain"},
            {"json": {}},
            {"json": {"tag": ""}},
            {"json": {"tag": "   "}},
        ],
    )
    def test_400_on_invalid_or_missing_json_body(self, client, mock_auth, request_kwargs):
        res = client.post("/wishlist/42/tags", **request_kwargs)
        assert res.status_code == 400
        assert "error" in res.get_json()

    def test_404_when_item_not_in_wishlist(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "add_new_tag_to_item",
            return_value=(False, "Item is not in the user wishlist"),
        ):
            res = client.post("/wishlist/999/tags", json={"tag": "gift"})

        assert res.status_code == 404
        assert res.get_json()["error"] == "Item is not in the user wishlist"

    def test_500_on_unexpected_service_error(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "add_new_tag_to_item",
            return_value=(False, "An unexpected error occurred while adding tag"),
        ):
            res = client.post("/wishlist/42/tags", json={"tag": "gift"})

        assert res.status_code == 500


class TestRenameTagRoute:
    def test_200_renames_tag_globally(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "update_tag",
            return_value=(True, "Successfully updated tag"),
        ) as mock_svc:
            res = client.patch("/wishlist/tags", json={"old_tag": "a", "new_tag": "b"})

        assert res.status_code == 200
        assert res.get_json() == {"message": "Successfully updated tag"}
        mock_svc.assert_called_once_with(101, "a", "b")

    @pytest.mark.parametrize(
        "payload",
        [
            {"old_tag": "a"},
            {"new_tag": "b"},
            {"old_tag": "   ", "new_tag": "b"},
            {"old_tag": "a", "new_tag": ""},
        ],
    )
    def test_400_on_missing_or_empty_fields(self, client, mock_auth, payload):
        res = client.patch("/wishlist/tags", json=payload)
        assert res.status_code == 400

    def test_400_when_service_rejects_identical_tags(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "update_tag",
            return_value=(False, "New tag must be different from the old tag"),
        ):
            res = client.patch("/wishlist/tags", json={"old_tag": "gift", "new_tag": "GIFT"})

        assert res.status_code == 400

    def test_404_when_tag_not_found(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "update_tag",
            return_value=(False, "No wishlist items found with that tag"),
        ):
            res = client.patch("/wishlist/tags", json={"old_tag": "ghost", "new_tag": "new"})

        assert res.status_code == 404

    def test_500_on_db_error(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "update_tag",
            return_value=(False, "Failed to update tag."),
        ):
            res = client.patch("/wishlist/tags", json={"old_tag": "a", "new_tag": "b"})

        assert res.status_code == 500


class TestDeleteTagGloballyRoute:
    def test_200_deletes_url_encoded_tag_with_spaces(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "remove_tag",
            return_value=(True, "Tag was successfully deleted"),
        ) as mock_svc:
            res = client.delete("/wishlist/tags/winter%20fits")

        assert res.status_code == 200
        assert res.get_json() == {"message": "Tag was successfully deleted"}
        mock_svc.assert_called_once_with(101, "winter fits")

    def test_404_when_tag_not_found(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "remove_tag",
            return_value=(False, "Tag was not found in the list"),
        ):
            res = client.delete("/wishlist/tags/unknown")

        assert res.status_code == 404

    def test_400_on_whitespace_only_tag(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "remove_tag",
            return_value=(False, "tag cannot be empty"),
        ):
            res = client.delete("/wishlist/tags/%20%20%20")

        assert res.status_code == 400

    def test_500_on_db_error(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "remove_tag",
            return_value=(False, "Failed to remove tag."),
        ):
            res = client.delete("/wishlist/tags/sale")

        assert res.status_code == 500


class TestRemoveTagFromItemRoute:
    def test_200_removes_tag_from_single_item(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "remove_one_tag_from_item",
            return_value=(True, "Tag removed from item"),
        ) as mock_svc:
            res = client.delete("/wishlist/42/tags/winter%20fits")

        assert res.status_code == 200
        assert res.get_json() == {"message": "Tag removed from item"}
        mock_svc.assert_called_once_with(101, 42, "winter fits")

    def test_404_when_tag_or_item_not_found(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "remove_one_tag_from_item",
            return_value=(False, "Tag not found on this item"),
        ):
            res = client.delete("/wishlist/42/tags/missing")

        assert res.status_code == 404

    def test_400_on_empty_whitespace_tag(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "remove_one_tag_from_item",
            return_value=(False, "tag cannot be empty"),
        ):
            res = client.delete("/wishlist/42/tags/%20%20")

        assert res.status_code == 400

    def test_500_on_db_error(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "remove_one_tag_from_item",
            return_value=(False, "Failed to remove tag from item"),
        ):
            res = client.delete("/wishlist/42/tags/gift")

        assert res.status_code == 500


class TestGetItemsByTagRoute:
    def test_200_returns_matching_items(self, client, mock_auth):
        sample_items = [{"user_id": 101, "listing_id": 42, "tags": ["winter fits"]}]
        with patch.object(
            routes_module.wishlist_service,
            "get_tagged_item_list",
            return_value=(True, sample_items),
        ) as mock_svc:
            res = client.get("/wishlist/tags/winter%20fits/items")

        assert res.status_code == 200
        assert res.get_json() == {"items": sample_items}
        mock_svc.assert_called_once_with(101, "winter fits")

    def test_200_returns_empty_list_when_no_matches(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "get_tagged_item_list",
            return_value=(True, []),
        ):
            res = client.get("/wishlist/tags/unmatched/items")

        assert res.status_code == 200
        assert res.get_json() == {"items": []}

    def test_400_on_whitespace_only_tag(self, client, mock_auth):
        with patch.object(routes_module.wishlist_service, "get_tagged_item_list") as mock_svc:
            res = client.get("/wishlist/tags/%20%20%20/items")

        assert res.status_code == 400
        assert res.get_json()["error"] == "tag cannot be empty"
        mock_svc.assert_not_called()

    def test_500_on_db_error(self, client, mock_auth):
        with patch.object(
            routes_module.wishlist_service,
            "get_tagged_item_list",
            return_value=(False, "Failed to retrieve tagged item list."),
        ):
            res = client.get("/wishlist/tags/gift/items")

        assert res.status_code == 500
        assert res.get_json()["error"] == "Failed to retrieve tagged item list."