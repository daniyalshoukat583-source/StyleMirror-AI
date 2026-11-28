function previewImage(inputId, previewId) {
    document.getElementById(inputId)
        .addEventListener("change", function () {
            const file = this.files[0];

            if (file) {
                document.getElementById(previewId).src =
                    URL.createObjectURL(file);
            }
        });
}

// Personal photo upload
previewImage("personImage", "personPreview");

// Manual clothing upload
previewImage("clothingImage", "clothingPreview");

// Automatically load selected website clothing
chrome.storage.local.get(
    ["selectedClothingImage"],
    function (data) {
        if (data.selectedClothingImage) {
            document.getElementById("clothingPreview").src =
                data.selectedClothingImage;
        }
    }
);

// Generate button
document.getElementById("generateBtn")
    .addEventListener("click", function () {
        alert("AI Virtual Try-On will be connected next!");
    });