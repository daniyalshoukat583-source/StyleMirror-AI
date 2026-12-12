
// Image preview function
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

// Person image preview
previewImage("personImage", "personPreview");

// Manual clothing image preview
previewImage("clothingImage", "clothingPreview");


// Load automatically selected website clothing image
let selectedClothingImage = null;

chrome.storage.local.get(
    ["selectedClothingImage"],
    function (data) {
        if (data.selectedClothingImage) {
            selectedClothingImage = data.selectedClothingImage;

            document.getElementById("clothingPreview").src =
                selectedClothingImage;
        }
    }
);


// Generate button
document.getElementById("generateBtn")
    .addEventListener("click", async function () {

        const button = this;

        const personFile =
            document.getElementById("personImage").files[0];

        const clothingFile =
            document.getElementById("clothingImage").files[0];

        // Person image is required
        if (!personFile) {
            alert("Please upload your personal photo first.");
            return;
        }

        button.disabled = true;
        button.textContent = "Generating... Please wait";

        try {
            const formData = new FormData();

            formData.append("person_image", personFile);

            // Use manually uploaded clothing image first
            if (clothingFile) {
                formData.append("clothing_image", clothingFile);
            }

            // Otherwise use automatically selected website image
            else if (selectedClothingImage) {

                const imageResponse = await fetch(selectedClothingImage);

                if (!imageResponse.ok) {
                    throw new Error("Could not load selected clothing image.");
                }

                const clothingBlob = await imageResponse.blob();

                const clothingImageFile = new File(
                    [clothingBlob],
                    "selected-clothing.png",
                    { type: clothingBlob.type || "image/png" }
                );

                formData.append("clothing_image", clothingImageFile);
            }

            else {
                throw new Error("Please select or upload a clothing image.");
            }

            // Send images to FastAPI backend
            const response = await fetch(
                "http://127.0.0.1:8001/virtual-tryon",
                {
                    method: "POST",
                    body: formData
                }
            );

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(
                    errorData.detail || "Virtual Try-On failed."
                );
            }

            // Receive generated image
            const resultBlob = await response.blob();

            const resultURL = URL.createObjectURL(resultBlob);

            // Create result section
            let resultSection = document.getElementById("tryonResult");

            if (!resultSection) {
                resultSection = document.createElement("div");
                resultSection.id = "tryonResult";
                button.insertAdjacentElement("afterend", resultSection);
            }

            resultSection.innerHTML = "";

            const heading = document.createElement("h2");
            heading.textContent = "Your AI Virtual Try-On Result";

            const resultImage = document.createElement("img");
            resultImage.src = resultURL;
            resultImage.alt = "AI Virtual Try-On Result";
            resultImage.style.width = "100%";
            resultImage.style.maxWidth = "500px";
            resultImage.style.height = "auto";
            resultImage.style.display = "block";
            resultImage.style.marginTop = "15px";
            resultImage.style.cursor = "zoom-in";

            // Open larger image on click
            resultImage.addEventListener("click", function () {
                window.open(resultURL, "_blank");
            });

            const downloadLink = document.createElement("a");
            downloadLink.href = resultURL;
            downloadLink.download = "stylemirror-tryon.png";
            downloadLink.textContent = "Download Try-On Image";
            downloadLink.style.display = "block";
            downloadLink.style.marginTop = "15px";

            resultSection.appendChild(heading);
            resultSection.appendChild(resultImage);
            resultSection.appendChild(downloadLink);

        } catch (error) {

            console.error("Virtual Try-On Error:", error);

            alert("Error: " + error.message);

        } finally {

            button.disabled = false;
            button.textContent = "Generate Virtual Try-On";
        }
    });
