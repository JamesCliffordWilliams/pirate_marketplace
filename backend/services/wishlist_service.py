# The Vault Campus Marketplace
# CSC 405 Sp 26'
# Created for Wishlist feature by Elali McNair 3/3/26
# The frontend protion of this code is not finished or implemented yet. Therfore, this code is not oporational or properly implemented yet.
# Updated 12/3/26 - Madison Rickman - added services to supplement tagging system

"""
services/wishlist_service.py

Purpose:
This service layer handles business logic for wishlist operations.
It coordinates between controllers and models, adding validation and processing.
"""

import logging
from models.wishlist_model import (
    add_to_wishlist,
    get_wishlist_by_user_id,
    remove_from_wishlist,
    is_in_wishlist,
    get_wishlist_item_by_id,
    add_tag_to_item,
    remove_tag_from_item,
    update_tag_on_item,
    get_tagged_items,
    get_all_tags
)
from models.listing_model import get_listing_by_id


class WishlistService:
    logger = logging.getLogger(__name__)
    MAX_TAG_LENGTH = 50

    def add_item_to_wishlist(self, user_id, listing_id):
        """
        Adds a listing to user's wishlist.
        Validates the listing exists and is available.
        Returns success status and message.
        """
        if not user_id or not listing_id:
            return False, "user_id and listing_id is required"


        # Validate listing exists
        listing = get_listing_by_id(listing_id)
        if not listing:
            return False, "Listing not found"

        # Check if listing is active (allow wishlisting inactive items? For now yes)
        # Users might want to wishlist items that are temporarily out of stock

        try:
            result = add_to_wishlist(user_id, listing_id)
            if result:
                return True, "Item added to wishlist"
            else:
                return False, "Item already in wishlist"
        except Exception as e:
            return False, f"Failed to add item to wishlist: {str(e)}"

    def get_user_wishlist(self, user_id):
        """
        Retrieves the user's wishlist with listing details.
        Returns list of wishlist items.
        """
        try:
            wishlist = get_wishlist_by_user_id(user_id)
            return True, wishlist
        except Exception as e:
            return False, f"Failed to retrieve wishlist: {str(e)}"

    def remove_item_from_wishlist(self, user_id, listing_id):
        """
        Removes a listing from user's wishlist.
        Returns success status and message.
        """
        try:
            removed = remove_from_wishlist(user_id, listing_id)
            if removed:
                return True, "Item removed from wishlist"
            else:
                return False, "Item not found in wishlist"
        except Exception as e:
            return False, f"Failed to remove item from wishlist: {str(e)}"

    def check_item_in_wishlist(self, user_id, listing_id):
        """
        Checks if a specific listing is in user's wishlist.
        Returns boolean status.
        """
        try:
            in_wishlist = is_in_wishlist(user_id, listing_id)
            return True, in_wishlist
        except Exception as e:
            return False, f"Failed to check wishlist status: {str(e)}"

    def get_wishlist_item_details(self, wishlist_id):
        """
        Retrieves detailed information about a specific wishlist item.
        Returns wishlist item details or error.
        """
        try:
            item = get_wishlist_item_by_id(wishlist_id)
            if item:
                return True, item
            else:
                return False, "Wishlist item not found"
        except Exception as e:
            return False, f"Failed to retrieve wishlist item details: {str(e)}"

        """
        Madison Rickman - Updating to add tag functions
        """
    def get_user_taglist(self, user_id):
        """
        Retrieves the user's list of unique tags.
        Returns a tuple of a boolean, then the list of tags.
        """
        if not user_id:
            return False, "User ID is required."
        try:
            taglist = get_all_tags(user_id)
            return True, taglist
        except Exception:
            logging.Exception(f"Failed to retrieve taglist for user: {user_id}")
            return False, "Failed to retrieve taglist for the user"

    def add_new_tag_to_item(self, user_id, listing_id, tag):
        """
        Adds a tag to an item in the user's wishlist.
        Validates the user id and listing exists.
        Normalizes the value in tag, and checks for length requirments.
        Returns success status and message.
        """

        if not user_id or not listing_id:
            return False, "user_id and listing_id are required."

        if not isinstance(tag, str) or not tag.strip():
            return False, "tag cannot be empty"

        normalized_tag = tag.strip().lower()

        if len(normalized_tag) > self.MAX_TAG_LENGTH:
            return False, f"Tag must be {self.MAX_TAG_LENGTH} characters or fewer."

        try:
            result = add_tag_to_item(user_id, listing_id, normalized_tag)
            if result is None:
                return False, "Item is not in the user wishlist" 
            else:
                return True, "Tag added to wishlist item"
        except Exception:
            logging.exception(f"Failed to add %s tag to item %s for user %s", normalized_tag, listing_id, user_id)
            return False, "An error occured when adding the tag to the wishlist"

    def get_tagged_item_list(self, user_id, tag):
        """
        Checks for user_id
        Checks to ensure that tag is not empty
        Normalizes tag to ensure that data is consistent
        Retrieves a list of all the items in the wishlist with a specific tag.
        Returns a list of wishlist items or error.
        """

        if not user_id:
            return False, "user_id is required."
        
        if not isinstance(tag, str) or not tag.strip():
            return False, "tag cannot be empty"

        normalized_tag = tag.strip().lower()

        try:
            tagged_items = get_tagged_items(user_id, normalized_tag)
            return True, tagged_items
        except Exception:
            logging.exception("An error occured when retriving all listing items with %s tag for %s user", normalized_tag, user_id)
            return False, "Failed to retrieve tagged item list."

    def remove_one_tag_from_item(self, user_id, listing_id, tag):
        """
        Removes a tag from an item in the user's wishlist.
        Returns success status and message.
        """
        if not user_id or not listing_id:
            return False, "user_id and listing_id are required."

        if not isinstance(tag, str) or not tag.strip():
            return False, "tag cannot be empty"

        normalized_tag = tag.strip().lower()

        if len(normalized_tag) > self.MAX_TAG_LENGTH:
            return False, "Tag is not found in the list"

        try:
            removed = remove_tag_from_item(user_id, listing_id, normalized_tag)
            if removed:
                return True, "Tag removed from item"
            else:
                return False, "Failed to remove tag from item"
        except Exception:
            logging.exception("Failed to remove tag %s from item %s for user %s", normalized_tag, listing_id, user_id)
            return False, "Failed to remove tag from item"

    def update_tag(self, user_id, old_tag, new_tag):
        """
        Removes the old tag and applies a new tag across all items.
        Returns boolean status.
        """
        if not user_id:
            return False, "user_id is required."

        if not isinstance(old_tag, str) or not old_tag.strip():
            return False, "tag cannot be empty"

        normalized_old_tag = old_tag.strip().lower()

        if not isinstance(new_tag, str) or not new_tag.strip():
                    return False, "tag cannot be empty"

        normalized_new_tag = new_tag.strip().lower()

        if len(normalized_old_tag) > self.MAX_TAG_LENGTH or len(normalized_new_tag) > self.MAX_TAG_LENGTH:
            return False, f"Tag must be {self.MAX_TAG_LENGTH} characters or fewer."

        if normalized_old_tag == normalized_new_tag:
            return False, "New tag must be different from the old tag"

        try:
            tag_updated = update_tag_on_item(user_id, normalized_old_tag, normalized_new_tag)
            if tag_updated:
                return True, "Successfully updated tag"
            else:
                return False, "No items were found with the old tag."
        except Exception:
            logging.exception("Failed to update tag %s to %s for user %s", normalized_old_tag, normalized_new_tag, user_id)
            return False, "Failed to update tag."

    def remove_tag(self, user_id, tag):
        """
        Removes a tag from all the items in the wishlist.
        Returns a boolean, and a status message.
       
        """

        if not user_id:
            return False, "user_id is required."

        if not isinstance(tag, str) or not tag.strip():
            return False, "tag cannot be empty"

        normalized_tag = tag.strip().lower()

        if len(normalized_tag) > self.MAX_TAG_LENGTH:
            return False, "Tag was not found in the list"

        try:
            tag_list = get_tagged_items(user_id, normalized_tag)
            if not tag_list:
                return False, "Tag was not found in the list"

            for i in tag_list:
                remove_tag_from_item(user_id, i['listing_id'], normalized_tag)

            return True, "Tag was successfully deleted"
        except Exception:
            logging.exception("Failure to remove %s tag for %s user.", normalized_tag, user_id)
            return False, "Failed to remove tag."

