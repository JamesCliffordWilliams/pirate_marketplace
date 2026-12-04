# The Vault Campus Marketplace
# CSC 405 Sp 26'
# Created for Wishlist feature by Elali McNair 3/3/26
# The frontend protion of this code is not finished or implemented yet. Therfore, this code is not oporational or properly implemented yet.
# Updated by James Williams - 10/26/26 - records wishlist adds for the Hot page
# Updated by Madison Rickman - 12/3/26 - adds functionality for tagging system

"""
controllers/wishlist_controller.py

Purpose:
This controller handles HTTP requests related to wishlist operations.
It processes requests, calls service methods, and returns JSON responses.
"""

from flask import Blueprint, request, jsonify, session  # Updated by James Williams 10/26/26
from services.wishlist_service import WishlistService
from services.interest_service import track_interest  # Added by James Williams 10/26/26

import logging

wishlist_bp = Blueprint('wishlist', __name__, url_prefix="/api")
wishlist_service = WishlistService()


def get_current_user():
    """
    Temporary user identity method (until real auth is connected):
    Read user from headers.

    Required header for protected routes:
      X-User-Id: <int>
    """
    user_id = request.headers.get("X-User-Id")
    role = request.headers.get("X-User-Role", "user")

    if not user_id:
        return None

    try:
        return {"id": int(user_id), "role": role}
    except Exception:
        return None


@wishlist_bp.route('/wishlist', methods=['POST'])
def add_to_wishlist():
    """
    Adds an item to the authenticated user's wishlist.
    Expects JSON: {"listing_id": int}
    """
    try:
        current_user = get_current_user()
        if current_user is None:
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        data = request.get_json()
        if not data or 'listing_id' not in data:
            return jsonify({"error": "Missing required field: listing_id"}), 400

        listing_id = data['listing_id']

        if not isinstance(listing_id, int):
            return jsonify({"error": "Invalid listing_id"}), 400

        success, result = wishlist_service.add_item_to_wishlist(current_user['id'], listing_id)

        if success:
            # Added by James Williams 10/26/26 - counts this for the Hot page, but only if the logged in
            # user is the same one in the header
            if session.get("user_id") == current_user['id']:
                track_interest(listing_id, current_user['id'], "wishlist")
            return jsonify({"message": result}), 201
        else:
            return jsonify({"error": result}), 400

    except Exception as e:
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@wishlist_bp.route('/wishlist', methods=['GET'])
def get_wishlist():
    """
    Retrieves the wishlist for the authenticated user.
    """
    try:
        current_user = get_current_user()
        if current_user is None:
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        success, result = wishlist_service.get_user_wishlist(current_user['id'])

        if success:
            return jsonify({"wishlist": result}), 200
        else:
            return jsonify({"error": result}), 500

    except Exception as e:
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@wishlist_bp.route('/wishlist/<int:listing_id>', methods=['DELETE'])
def remove_from_wishlist(listing_id):
    """
    Removes an item from the authenticated user's wishlist.
    """
    try:
        current_user = get_current_user()
        if current_user is None:
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        success, result = wishlist_service.remove_item_from_wishlist(current_user['id'], listing_id)

        if success:
            return jsonify({"message": result}), 200
        else:
            return jsonify({"error": result}), 404

    except Exception as e:
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@wishlist_bp.route('/wishlist/<int:listing_id>/check', methods=['GET'])
def check_wishlist_status(listing_id):
    """
    Checks if a listing is in the authenticated user's wishlist.
    """
    try:
        current_user = get_current_user()
        if current_user is None:
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        success, result = wishlist_service.check_item_in_wishlist(current_user['id'], listing_id)

        if success:
            return jsonify({"in_wishlist": result}), 200
        else:
            return jsonify({"error": result}), 500

    except Exception as e:
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@wishlist_bp.route('/wishlist/items/<int:wishlist_id>', methods=['GET'])
def get_wishlist_item_details(wishlist_id):
    """
    Retrieves details of a specific wishlist item.
    """
    try:
        current_user = get_current_user()
        if current_user is None:
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        success, result = wishlist_service.get_wishlist_item_details(wishlist_id)

        if success:
            # Check if the wishlist item belongs to the current user
            if result['user_id'] != current_user['id']:
                return jsonify({"error": "Access denied"}), 403
            return jsonify({"wishlist_item": result}), 200
        else:
            return jsonify({"error": result}), 404

    except Exception as e:
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


"""
Madison Rickman - updated to create the routes for the tag list
"""

@wishlist_bp.route('/wishlist/tags', methods=['GET'])
def get_wishlist_tags():
    """
    Retrieves the list of tags for the authenticated user.
    """
    try:
        current_user = get_current_user()
        if not current_user or not current_user.get('id'):
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        success, result = wishlist_service.get_user_taglist(current_user['id'])

        if success:
            return jsonify({"taglist": result}), 200
        
        status_code = 400 if "required" in result.lower() else 500
        return jsonify({"error": result}), status_code
    except Exception:
            logging.exception("Unhandled error in get_wishlist_tags")
            return jsonify({"error": "Internal server error"}), 500

@wishlist_bp.route('/wishlist/<int:listing_id>/tags', methods=['POST'])
def create_tag(listing_id):
    """
    Adds a tag to an item in the authenticated user's wishlist.
    Expects JSON: {"old_tag": str, "new_tag": str}
    """
    try:
        current_user = get_current_user()
        if not current_user or not current_user.get('id'):
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        data = request.get_json(silent=True)
        if not isinstance(data, dict) or 'tag' not in data:
            return jsonify({"error": "Missing required field: tag"}), 400

        tag = data['tag']

        if not isinstance(tag, str) or not tag.strip():
            return jsonify({"error": "Invalid tag: Must be a non-empty string"}), 400

        success, result = wishlist_service.add_new_tag_to_item(current_user['id'], listing_id, tag)

        if success:
            if session.get("user_id") == current_user['id']:
                track_interest(listing_id, current_user['id'], "wishlist")
            return jsonify({"message": result}), 201
        else:
            lower_msg = result.lower()
            if "not in the user wishlist" in lower_msg:
                status_code = 404
            elif "unexpected error" in lower_msg:
                status_code = 500
            else:
                status_code = 400
            return jsonify({"error": result}), status_code

    except Exception:
        logging.exception("Unhandled error in create_tag")
        return jsonify({"error": "Internal server error"}), 500

@wishlist_bp.route('/wishlist/tags', methods=['PATCH'])
def rename_tag():
    """
    Updates a tag from every item in the authenticated user's wishlist.
    """
    try:
        current_user = get_current_user()
        if not current_user or not current_user.get('id'):
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        data = request.get_json(silent=True)
        if not isinstance(data, dict) or 'old_tag' not in data or 'new_tag' not in data:
            return jsonify({"error": "Missing required fields: old_tag and new_tag"}), 400

        old_tag = data['old_tag']
        new_tag = data['new_tag']

        if not isinstance(old_tag, str) or not old_tag.strip():
            return jsonify({"error": "Invalid old_tag: must be a non-empty string"}), 400

        if not isinstance(new_tag, str) or not new_tag.strip():
            return jsonify({"error": "Invalid new_tag: must be a non-empty string"}), 400
        
        success, result = wishlist_service.update_tag(current_user['id'], old_tag, new_tag)
       
        if success:
            return jsonify({"message": result}), 200
        else:
            lower_msg = result.lower()
            if "no wishlist items found" in lower_msg:
                status_code = 404
            elif "failed to update tag" in lower_msg:
                status_code = 500
            else:
                status_code = 400

        return jsonify({"error": result}), status_code

    except Exception:
        logging.exception("Unhandled error in rename_tag")
        return jsonify({"error": "Internal server error"}), 500

 
@wishlist_bp.route('/wishlist/tags/<string:tag>', methods=['DELETE'])
def delete_tag(tag):
    """
    Removes a tag from every item in the authenticated user's wishlist.
    """
    try:
        current_user = get_current_user()
        if not current_user or not current_user.get('id'):
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401
        
        success, result = wishlist_service.remove_tag(current_user['id'], tag)
       
        if success:
            return jsonify({"message": result}), 200
        else:
            lower_msg = result.lower()
            if "not found" in lower_msg:
                status_code = 404
            elif "failed to remove tag" in lower_msg:
                status_code = 500
            else:
                status_code = 400
            
        return jsonify({"error": result}), status_code

    except Exception:
        logging.exception("Unhandled error in delete_tag")
        return jsonify({"error": "Internal server error"}), 500

@wishlist_bp.route("/wishlist/<int:listing_id>/tags/<string:tag>", methods=['DELETE'])
def remove_tag_from_item(listing_id, tag):
    """
    Removes a tag from one item from the authenticated user's wishlist.
    """
    try:
        current_user = get_current_user()
        if not current_user or not current_user.get('id'):
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        success, result = wishlist_service.remove_one_tag_from_item(current_user['id'], listing_id, tag)

        if success:
            return jsonify({"message": result}), 200
        else:
            lower_msg = result.lower()
            if "not found" in lower_msg:
                status_code = 404
            elif "failed to remove tag" in lower_msg:
                status_code = 500
            else:
                status_code = 400
            
        return jsonify({"error": result}), status_code

    except Exception:
        logging.exception("Unhandled error in remove_tag_from_item")
        return jsonify({"error": "Internal server error"}), 500

@wishlist_bp.route('/wishlist/tags/<string:tag>/items', methods=['GET'])
def get_items_by_tag(tag):
    """
    Retrieves all wishlist items matching a specific tag for the authenticated user.
    URL parameter: tag (str)
    Returns JSON: {"items": list[dict]} on 200, or {"error": str} on failure.
    """
    try:
        current_user = get_current_user()
        if not current_user or not current_user.get('id'):
            return jsonify({"error": "Unauthorized: missing/invalid X-User-Id"}), 401

        if not isinstance(tag, str) or not tag.strip():
            return jsonify({"error": "tag cannot be empty"}), 400

        success, result = wishlist_service.get_tagged_item_list(current_user['id'], tag)

        if success:
            return jsonify({"items": result}), 200

        lower_msg = result.lower()
        if "required" in lower_msg or "cannot be empty" in lower_msg:
            status_code = 400
        else:
            status_code = 500

        return jsonify({"error": result}), status_code

    except Exception:
        logging.exception("Unhandled error in get_items_by_tag")
        return jsonify({"error": "Internal server error"}), 500