document.addEventListener("DOMContentLoaded", () => {
    const flashes = document.querySelectorAll(".flash");
    flashes.forEach((flash) => {
        setTimeout(() => {
            flash.style.opacity = "0";
            flash.style.transform = "translateY(-6px)";
            flash.style.transition = "all 0.35s ease";
        }, 3200);
    });

    const root = document.documentElement;
    const themeToggle = document.querySelector("[data-theme-toggle]");
    const storedTheme = localStorage.getItem("campus-theme");

    if (storedTheme) {
        root.setAttribute("data-theme", storedTheme);
    }

    if (themeToggle) {
        themeToggle.addEventListener("click", () => {
            const nextTheme = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
            root.setAttribute("data-theme", nextTheme);
            localStorage.setItem("campus-theme", nextTheme);
        });
    }

    const menuToggle = document.querySelector("[data-menu-toggle]");
    const siteNav = document.querySelector("[data-site-nav]");

    if (menuToggle && siteNav) {
        menuToggle.addEventListener("click", () => {
            siteNav.classList.toggle("open");
            menuToggle.setAttribute("aria-expanded", siteNav.classList.contains("open"));
        });
    }

    const imageInput = document.querySelector("[data-image-input]");
    const imagePreview = document.querySelector("[data-image-preview]");
    const previewImage = document.querySelector("[data-preview-image]");
    const previewName = document.querySelector("[data-preview-name]");
    const clearImage = document.querySelector("[data-clear-image]");
    let previewUrl;

    if (imageInput && imagePreview && previewImage) {
        imageInput.addEventListener("change", () => {
            const file = imageInput.files?.[0];
            if (!file) return;
            if (previewUrl) URL.revokeObjectURL(previewUrl);
            previewUrl = URL.createObjectURL(file);
            previewImage.src = previewUrl;
            previewName.textContent = file.name;
            imagePreview.hidden = false;
        });

        clearImage?.addEventListener("click", () => {
            imageInput.value = "";
            imagePreview.hidden = true;
            previewImage.removeAttribute("src");
            if (previewUrl) URL.revokeObjectURL(previewUrl);
        });
    }

    const revealItems = document.querySelectorAll(".reveal");
    revealItems.forEach((item, index) => {
        item.style.animationDelay = `${index * 0.08}s`;
    });
});
