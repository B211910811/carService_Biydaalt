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
    input.addEventListener("change", function () {
        if (input.files.length) input.form.submit();
    });
})();