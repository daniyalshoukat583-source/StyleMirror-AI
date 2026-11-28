
function getProductImages() {
    const images = Array.from(document.images);

    const results = images
        .filter(img => {
            return img.src &&
                   img.complete &&
                   img.naturalWidth >= 200 &&
                   img.naturalHeight >= 200;
        })
        .map(img => ({
            src: img.currentSrc || img.src,
            width: img.naturalWidth,
            height: img.naturalHeight,
            alt: img.alt || ""
        }));

    return results;
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === "GET_PRODUCT_IMAGES") {
        sendResponse({
            images: getProductImages(),
            page: window.location.href
        });
    }
});
