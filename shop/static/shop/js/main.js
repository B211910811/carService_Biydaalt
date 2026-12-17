const categoryButton = document.getElementById("toggleCategories");
const categoryGrid = document.querySelector(".category-grid");

if (categoryButton && categoryGrid) {
    categoryButton.addEventListener("click", function () {

        categoryGrid.classList.toggle("show-all");

        if (categoryGrid.classList.contains("show-all")) {
            categoryButton.textContent = "Show Less ↑";
        } else {
            categoryButton.textContent = "View All →";
        }
    });
}

(function () {
    const brands = document.getElementById("pdBrands");
    const models = document.getElementById("pdModels");
    if (!brands || !models) return;     // зөвхөн product_detail хуудсанд ажиллана

    const CAR_MODELS = {
        toyota: ["Prius 10", "Prius 20", "Prius 30", "Camry", "Corolla","Crown", "Land Cruiser"],
        lexus:  ["RX 330", "RX 350", "LX 570", "IS 250"],
        nissan: ["Note", "Juke", "X-Trail", "Qashqai"],
        bmw:    ["E46", "E90", "F10", "X5"],
        benz:   ["W203", "W211", "C200", "E-Class"]
    };
    const selected = document.getElementById("pdSelected");
    let currentBrand = "";

    brands.addEventListener("click", function (e) {
        const btn = e.target.closest(".pd-brand");
        if (!btn) return;

        brands.querySelectorAll(".pd-brand").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        currentBrand = btn.querySelector("span").textContent;
        selected.textContent = "";

        models.innerHTML = "";
        CAR_MODELS[btn.dataset.brand].forEach(function (name) {
            const m = document.createElement("button");
            m.type = "button";
            m.className = "pd-model";
            m.textContent = name;
            models.appendChild(m);
        });
    });

    models.addEventListener("click", function (e) {
        const btn = e.target.closest(".pd-model");
        if (!btn) return;
        models.querySelectorAll(".pd-model").forEach(m => m.classList.remove("active"));
        btn.classList.add("active");
        selected.textContent = "Сонгосон: " + currentBrand + " " + btn.textContent;
    });

    // Тоо ширхэг
    const qty = document.getElementById("pdQty");
    const qtyInput = document.getElementById("pdQtyInput");
    document.querySelectorAll("[data-qty]").forEach(function (b) {
        b.addEventListener("click", function () {
            const next = parseInt(qty.textContent, 10) + parseInt(b.dataset.qty, 10);
            const value = Math.max(1, Math.min(99, next));
            qty.textContent = value;
            qtyInput.value = value;
        });
    });
})();


(function () {
    const input = document.getElementById("imageInput");
    if (!input) return;
    const modal = document.getElementById("cropModal");
    const image = document.getElementById("cropImage");
    const searchBtn = document.getElementById("cropSearch");
    let cropper = null;
    let url = "";

    function close() {
        if (cropper) { cropper.destroy(); cropper = null; }
        modal.hidden = true;
        URL.revokeObjectURL(url);
    }

    input.addEventListener("change", function () {
        if (!input.files.length) return;
        if (!modal || !window.Cropper) { input.form.submit(); return; }

        url = URL.createObjectURL(input.files[0]);
        image.onload = function () {
            image.onload = null;
            modal.hidden = false;
            cropper = new Cropper(image, { aspectRatio: 1, viewMode: 1, autoCropArea: 0.9 });
        };
        image.onerror = function () { input.form.submit(); };
        image.src = url;
    });

    if (!modal) return;

    document.getElementById("cropCancel").addEventListener("click", function () {
        close();
        input.value = "";
    });

    searchBtn.addEventListener("click", function () {
        if (!cropper) return;
        searchBtn.disabled = true;
        searchBtn.textContent = "Хайж байна...";
        cropper.getCroppedCanvas({ maxWidth: 1024, maxHeight: 1024, fillColor: "#fff" }).toBlob(function (blob) {
            const files = new DataTransfer();
            files.items.add(new File([blob], "crop.jpg", { type: "image/jpeg" }));
            input.files = files.files;
            input.form.submit();
        }, "image/jpeg", 0.92);
    });

    window.addEventListener("pageshow", function (e) {
        if (!e.persisted) return;
        close();
        input.value = "";
        searchBtn.disabled = false;
        searchBtn.textContent = "Хайх";
    });
})();