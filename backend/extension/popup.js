
document.getElementById("tryOn").addEventListener("click", () => {
    chrome.tabs.create({
        url: chrome.runtime.getURL("tryon.html")
    });
});

document.getElementById("designer").addEventListener("click", () => {
    alert("AI Fashion Designer feature is coming soon!");
});

document.getElementById("stylist").addEventListener("click", () => {
    alert("AI Personal Stylist feature is coming soon!");
});

let selectedImage = null;

document.getElementById("detect").addEventListener("click", async () => {
    const result = document.getElementById("result");
    const gallery = document.getElementById("imageGallery");

    result.textContent = "Scanning product images...";
    gallery.replaceChildren();
    selectedImage = null;

    try {
        const [tab] = await chrome.tabs.query({
            active: true,
            currentWindow: true
        });

        if (!tab || !tab.id || !tab.url ||
            !/^https?:\/\//.test(tab.url)) {
            result.textContent = "Open a clothing website first.";
            return;
        }

        const response = await chrome.tabs.sendMessage(tab.id, {
            action: "GET_PRODUCT_IMAGES"
        });

        const images = response.images || [];

        if (images.length === 0) {
            result.textContent = "No product images found.";
            return;
        }

        result.textContent = images.length + " images found. Select one:";

        images.forEach((item, index) => {
            const card = document.createElement("div");
            card.style.cssText =
                "border:2px solid #555;border-radius:8px;padding:5px;cursor:pointer;";

            const img = document.createElement("img");
            img.src = item.src;
            img.alt = item.alt || "Product image " + (index + 1);
            img.style.cssText =
                "width:100%;height:110px;object-fit:contain;background:white;border-radius:5px;";

            const label = document.createElement("p");
            label.textContent = "Image " + (index + 1);
            label.style.cssText =
                "font-size:12px;text-align:center;margin:5px 0;color:white;";

            card.append(img, label);

            card.addEventListener("click", async () => {
    selectedImage = item.src;

    await chrome.storage.local.set({
        selectedClothingImage: item.src
    });
    result.textContent = "Image saved successfully!";

                Array.from(gallery.children).forEach(child => {
                    child.style.border = "2px solid #555";
                });

                card.style.border = "2px solid #22c55e";
                result.textContent = "Image " + (index + 1) + " selected!";
            });

            gallery.appendChild(card);
        });

    } catch (error) {
        result.textContent = "Could not scan this page. Reload it and try again.";
        console.error(error);
    }
});
