# Pirate Market
# CSC 405 Sp 26'
# Created for Wishlist feature by Elali McNair 3/3/26
# The frontend protion of this code is not finished or implemented yet. Therfore, this code is not oporational or properly implemented yet.


"""
models/wishlist_model.py

Purpose:
This file handles all direct database operations related to wishlists.

This file includes DB operations for:
- wishlist (user wishlists)

It will:
- Insert new wishlist items
- Retrieve wishlist data for a user
- Remove items from wishlist
- Check if item is in wishlist
- Return results as dictionaries
"""
import json
from db import get_connection


def add_to_wishlist(user_id, listing_id):
    """
    Adds a listing to user's wishlist.
    Returns the created wishlist item as a dictionary.
    If already exists, returns the existing one.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        INSERT INTO wishlist (user_id, listing_id)
        VALUES (%s, %s)
        ON CONFLICT (user_id, listing_id) DO NOTHING
        RETURNING id, user_id, listing_id, added_date;
    """

    cur.execute(query, (user_id, listing_id))
    row = cur.fetchone()
    conn.commit()

    cur.close()
    conn.close()

    if row:
        return {
            "id": row[0],
            "user_id": row[1],
            "listing_id": row[2],
            "added_date": row[3],
        }
    return None  # Already exists


def get_wishlist_by_user_id(user_id):
    """
    Retrieves all wishlist items for a specific user.
    Returns a list of wishlist item dictionaries with listing details.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT w.id, w.user_id, w.listing_id, w.added_date,
               l.title, l.description, l.price, l.fulfillment_type, l.status,
               s.brand_name, s.logo_url,
               (SELECT li.image_url FROM listing_images li
                WHERE li.listing_id = l.id 
                ORDER BY COALESCE(li.is_primary, FALSE) DESC, li.created_at ASC, li.id ASC
                LIMIT 1) AS image_url,
               l.is_made_to_order
        FROM wishlist w
        JOIN listings l ON w.listing_id = l.id
        JOIN storefronts s ON l.storefront_id = s.id
        WHERE w.user_id = %s AND l.status != 'DELETED'
        ORDER BY w.added_date DESC;
    """

    cur.execute(query, (user_id,))
    rows = cur.fetchall()

    cur.close()
    conn.close()

    wishlist_items = []
    for row in rows:
        wishlist_items.append({
            "id": row[0],
            "user_id": row[1],
            "listing_id": row[2],
            "added_date": row[3],
            "listing": {
                "title": row[4],
                "description": row[5],
                "price": float(row[6]),
                "fulfillment_type": row[7],
                "status": row[8],
                "image_url": row[11],
                "is_made_to_order": row[12],
            },
            "storefront": {
                "brand_name": row[9],
                "logo_url": row[10],
            }
        })

    return wishlist_items


def remove_from_wishlist(user_id, listing_id):
    """
    Removes a listing from user's wishlist.
    Returns True if removed, False if not found.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        DELETE FROM wishlist
        WHERE user_id = %s AND listing_id = %s;
    """

    cur.execute(query, (user_id, listing_id))
    deleted = cur.rowcount > 0
    conn.commit()

    cur.close()
    conn.close()

    return deleted


def is_in_wishlist(user_id, listing_id):
    """
    Checks if a listing is in user's wishlist.
    Returns True if in wishlist, False otherwise.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT 1 FROM wishlist
        WHERE user_id = %s AND listing_id = %s;
    """

    cur.execute(query, (user_id, listing_id))
    row = cur.fetchone()

    cur.close()
    conn.close()

    return row is not None


def get_wishlist_item_by_id(wishlist_id):
    """
    Retrieves a specific wishlist item by its ID.
    Returns None if not found.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT w.id, w.user_id, w.listing_id, w.added_date,
               l.title, l.description, l.price, l.fulfillment_type, l.status,
               s.brand_name, s.logo_url
        FROM wishlist w
        JOIN listings l ON w.listing_id = l.id
        JOIN storefronts s ON l.storefront_id = s.id
        WHERE w.id = %s;
    """

    cur.execute(query, (wishlist_id,))
    row = cur.fetchone()

    cur.close()
    conn.close()

    if row:
        return {
            "id": row[0],
            "user_id": row[1],
            "listing_id": row[2],
            "added_date": row[3],
            "listing": {
                "title": row[4],
                "description": row[5],
                "price": float(row[6]),
                "fulfillment_type": row[7],
                "status": row[8],
            },
            "storefront": {
                "brand_name": row[9],
                "logo_url": row[10],
            }
        }
    return None

#Update by Madison Rickman - 11/28/26
"""
These functions are added to enable the adding, modification, and deletion of tags.
"""


def add_tag_to_item(user_id, listing_id, tag):
    """
    Adds a tag to user's wishlist item.
    Returns the created wishlist item as a dictionary.
    If already exists, returns the existing one.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        UPDATE wishlist
        SET tags = (
        SELECT COALESCE(jsonb_agg(DISTINCT elem), '[]'::jsonb) 
        FROM jsonb_array_elements(COALESCE(tags, '[]'::jsonb) || %(new_tag)s::jsonb) AS elem
        )
        WHERE user_id = %(user_id)s AND listing_id = %(listing_id)s
        RETURNING user_id, listing_id, tags;
    """

    parameters = {
        "new_tag": json.dumps([tag]),
        "listing_id": listing_id,
        "user_id": user_id
    }

    try:
        cur.execute(query, parameters)
        row = cur.fetchone()
        conn.commit()

    except Exception as e:
        print("An error occured: ", e)
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    if row:
        return {
            "user_id": row[0],
            "listing_id": row[1],
            "tags": row[2],
        }
    return None


def remove_tag_from_item(user_id, listing_id, tag):
    """
    Removes a tag from an item in the user's wishlist.
    Returns True if removed, False if not found.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        UPDATE wishlist
        SET tags = tags - %(tag_to_remove)s
        WHERE user_id = %(user_id)s AND listing_id = %(listing_id)s
        AND COALESCE(tags, '[]'::jsonb) ? %(tag_to_remove)s;
    """

    parameters = {
            "tag_to_remove": tag,
            "listing_id": listing_id,
            "user_id": user_id
        }

    try:
        cur.execute(query, parameters)
        deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    except Exception as e:
        print("An error has occured: ", e)
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    


def update_tag_on_item(user_id, old_tag, new_tag):
    """
    Updates a given tag on every item in the user's wishlist.
    Returns True if successful, False if unsuccessful.
    """
    success = False

    query = """
    UPDATE wishlist
    SET tags = (
    SELECT COALESCE(jsonb_agg(DISTINCT elem), '[]'::jsonb) 
    FROM jsonb_array_elements((tags - %(old_tags)s) || %(new_tags)s::jsonb) AS elem
    
    )
    WHERE user_id = %(user_id)s
    AND COALESCE(tags, '[]'::jsonb) ? %(old_tags)s;
    """

    parameters = {
        "user_id": user_id,
        "old_tag": old_tag,
        "new_tag": new_tag
    }

    all_items_tagged = get_tagged_items(user_id, old_tag)

    try:
        for i in all_items_tagged:
            remove_tag_from_item(i["user_id"], i["listing_id"], old_tag)
            add_tag_to_item(i["user_id"], i["listing_id"], new_tag)
        success = True
    except Exception as e:
        print("An error has occured: ", e)   

    return success

def get_tagged_items(user_id, tag):
    """
    Retrieves all items with a given tag in the user's wishlist.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT user_id, listing_id, tags
        FROM wishlist
        WHERE user_id = %(user_id)s AND COALESCE(tags, '[]'::jsonb) ? %(searched_tag)s;
    """

    parameters = {
            "searched_tag": tag,
            "user_id": user_id
        }

   
    try:
        cur.execute(query, parameters)
        rows = cur.fetchall()
        return [
           { 
            "user_id": row[0],
            "listing_id": row[1],
            "tag": row[2],
        }
        for row in rows
        ]
    except Exception as e:
        print("An exception has occured: ", e)
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def get_all_tags(user_id):
    """
    Retrieves all tags in the user's wishlist.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT DISTINCT element
        FROM wishlist, jsonb_array_elements_text(COALESCE(tags, '[]'::jsonb)) AS element
        WHERE user_id = %(user_id)s
        ORDER BY element ASC;
    """

    parameters = {
            "user_id": user_id
        }
   
    try:
        cur.execute(query, parameters)
        rows = cur.fetchall()
        return [i[0] for i in rows]
    
    except Exception as e:
        print("An exception has occured: ", e)
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


