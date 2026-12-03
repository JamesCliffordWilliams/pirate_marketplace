/*
    product.js

    Pirate Market
    Created by James Williams - 10/26/26
    This is the product page with the photos, size and quantity, Add to bag and Save.
    It uses the same Add to bag and Save code as the product tiles in listing_card.js.
    Opening the page counts as a view for the Hot page.
*/

(function () {
    const page = document.getElementById("productPage");
    if (!page) return;

    const listingId = Number(page.dataset.listingId);
    const userId = Number(page.dataset.userId) || null;
    const madeToOrder = page.dataset.madeToOrder === "true";
    const title = page.dataset.title;

    PirateListingCard.trackDetailView(listingId, userId);

    // ---------- photos ----------
    const mainPhoto = document.getElementById("galleryMain");
    document.querySelectorAll(".pm-gallery__thumb").forEach((thumb, _index, thumbs) => {
        thumb.addEventListener("click", () => {
            mainPhoto.src = thumb.dataset.src;
            thumbs.forEach((other) => other.setAttribute("aria-pressed", String(other === thumb)));
        });
    });

    // ---------- size and quantity ----------
    const form = document.getElementById("buyForm");
    const qtyInput = document.getElementById("qtyInput");
    const sizeError = document.getElementById("sizeError");
    const sizeInputs = Array.from(form.querySelectorAll('input[name="size"]'));

    function selectedSize() {
        return sizeInputs.find((input) => input.type === "hidden" || input.checked) || null;
    }

    function maxQuantity() {
        if (madeToOrder) return 99;
        const size = selectedSize();
        const fromSize = size ? Number(size.dataset.qty) : NaN;
        return Math.max(1, Number.isFinite(fromSize) && fromSize > 0 ? fromSize : Number(page.dataset.max) || 1);
    }

    function setQuantity(value) {
        if (!qtyInput) return;
        const max = maxQuantity();
        const qty = Math.min(max, Math.max(1, Math.round(Number(value)) || 1));
        qtyInput.value = String(qty);
        qtyInput.max = String(max);
        form.querySelector('[data-step="-1"]').disabled = qty <= 1;
        form.querySelector('[data-step="1"]').disabled = qty >= max;
    }

    // Picks the size for the shopper if there's only one in stock
    const available = sizeInputs.filter((input) => input.type === "radio" && !input.disabled);
    if (available.length === 1) available[0].checked = true;

    sizeInputs.forEach((input) => input.addEventListener("change", () => {
        if (sizeError) sizeError.textContent = "";
        setQuantity(qtyInput ? qtyInput.value : 1);
    }));
    form.querySelectorAll("[data-step]").forEach((button) => {
        button.addEventListener("click", () => setQuantity(Number(qtyInput.value) + Number(button.dataset.step)));
    });
    if (qtyInput) {
        qtyInput.addEventListener("change", () => setQuantity(qtyInput.value));
        setQuantity(1);
    }

    // ---------- add to bag ----------
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const addButton = form.querySelector(".pm-product__add");
        if (!addButton || addButton.disabled) return;
        if (!userId) {
            window.location.href = "/auth/login";
            return;
        }
        const size = selectedSize();
        if (!size) {
            sizeError.textContent = "Choose a size.";
            form.querySelector('input[name="size"]:not(:disabled)').focus();
            return;
        }

        addButton.disabled = true;
        addButton.textContent = "Adding…";
        try {
            await PirateListingCard.addToBag({
                listingId,
                title,
                price: page.dataset.price,
                size: size.value,
                quantity: Number(qtyInput.value)
            });
            PirateListingCard.showToast(`Added to bag: ${title}${size.value === "One Size" ? "" : `, size ${size.value}`}`);
        } catch (error) {
            PirateListingCard.showToast(error.message, "error");
        } finally {
            addButton.disabled = false;
            addButton.textContent = "Add to bag";
        }
    });

    // ---------- save ----------
    const saveButton = document.getElementById("saveBtn");

    function renderSaved(saved) {
        saveButton.setAttribute("aria-pressed", String(saved));
        saveButton.textContent = saved ? "Saved" : "Save";
    }

    if (userId) {
        PirateListingCard.getWishlistIdSet(userId).then((ids) => renderSaved(ids.has(String(listingId))));
    }

    // ---------- reviews (James Williams 11/14/26) ----------
    const reviews = document.getElementById("reviews");
    if (location.hash === "#reviews") reviews.open = true;
    document.querySelector(".pm-rating")?.addEventListener("click", () => { reviews.open = true; });

    const reviewForm = document.getElementById("reviewForm");
    reviewForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const error = document.getElementById("reviewError");
        const rating = Number(reviewForm.rating.value);
        if (!rating) { error.textContent = "Choose a star rating."; return; }
        const button = reviewForm.querySelector("button");
        button.disabled = true;
        try {
            const response = await fetch(`/listings/${listingId}/reviews`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ rating, body: reviewForm.body.value })
            });
            const data = await response.json().catch(() => ({}));
            if (!response.ok) throw new Error(data.error || "Couldn't post your review. Try again.");
            location.hash = "reviews";
            location.reload();
        } catch (err) {
            error.textContent = err.message;
            button.disabled = false;
        }
    });

    saveButton.addEventListener("click", async () => {
        if (!userId) {
            window.location.href = "/auth/login";
            return;
        }
        const save = saveButton.getAttribute("aria-pressed") !== "true";
        saveButton.disabled = true;
        try {
            await PirateListingCard.setSaved(listingId, userId, save);
            renderSaved(save);
        } catch (error) {
            PirateListingCard.showToast(error.message, "error");
        } finally {
            saveButton.disabled = false;
        }
    });
})();
