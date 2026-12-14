document.addEventListener("DOMContentLoaded", function () {
    // 1. Mobile navigation toggle
    const navToggle = document.getElementById("nav-toggle");
    const navLinks = document.getElementById("nav-links");
    if (navToggle && navLinks) {
        navToggle.addEventListener("click", function () {
            navLinks.classList.toggle("open");
        });
    }

    // 2. Dismissible flash alerts
    document.querySelectorAll(".alert-close").forEach(function (btn) {
        btn.addEventListener("click", function () {
            const alertBox = btn.closest(".alert");
            if (alertBox) {
                alertBox.remove();
            }
        });
    });

    // 3. Demo credential autofill on Login page
    document.querySelectorAll("[data-demo-email]").forEach(function (btn) {
        btn.addEventListener("click", function () {
            const emailInput = document.getElementById("email");
            const passwordInput = document.getElementById("password");
            if (emailInput && passwordInput) {
                emailInput.value = btn.getAttribute("data-demo-email");
                passwordInput.value = btn.getAttribute("data-demo-password");
                emailInput.focus();
            }
        });
    });

    // 4. Dynamic time slot fetching on Booking page
    const dateInput = document.getElementById("appointment_date");
    const slotContainer = document.getElementById("slot-container");
    const dayLabel = document.getElementById("selected-day-label");

    if (dateInput && slotContainer) {
        const doctorId = dateInput.getAttribute("data-doctor-id");

        async function loadSlotsForDate(dateValue) {
            if (!dateValue || !doctorId) return;
            slotContainer.innerHTML =
                '<p class="page-subtitle">Checking available time slots...</p>';
            try {
                const resp = await fetch(
                    `/api/doctors/${doctorId}/slots?date=${encodeURIComponent(dateValue)}`
                );
                const data = await resp.json();
                if (!resp.ok) {
                    const errBox = document.createElement("div");
                    errBox.className = "empty-state";
                    errBox.textContent = data.error || "Unable to load slots.";
                    slotContainer.innerHTML = "";
                    slotContainer.appendChild(errBox);
                    if (dayLabel) dayLabel.textContent = "";
                    return;
                }

                if (dayLabel) {
                    dayLabel.textContent = `(${data.day_of_week})`;
                }

                if (!data.slots || data.slots.length === 0) {
                    const emptyBox = document.createElement("div");
                    emptyBox.className = "empty-state";
                    emptyBox.textContent = `No consultation slots configured for ${data.day_of_week}. Please choose another date.`;
                    slotContainer.innerHTML = "";
                    slotContainer.appendChild(emptyBox);
                    return;
                }

                const grid = document.createElement("div");
                grid.className = "slot-grid";

                data.slots.forEach(function (slot, index) {
                    const wrapper = document.createElement("div");
                    wrapper.className = "slot-option";

                    const input = document.createElement("input");
                    input.type = "radio";
                    input.name = "time_slot";
                    input.id = `slot_${index}`;
                    input.value = slot.time_slot;
                    input.required = true;
                    if (slot.booked) {
                        input.disabled = true;
                    }

                    const label = document.createElement("label");
                    label.className = "slot-label";
                    label.setAttribute("for", `slot_${index}`);
                    label.textContent = slot.booked
                        ? `${slot.time_slot} (Booked)`
                        : slot.time_slot;

                    wrapper.appendChild(input);
                    wrapper.appendChild(label);
                    grid.appendChild(wrapper);
                });

                slotContainer.innerHTML = "";
                slotContainer.appendChild(grid);
            } catch (err) {
                slotContainer.innerHTML =
                    '<p class="empty-state">Network error while loading slots. Please try again.</p>';
            }
        }

        dateInput.addEventListener("change", function () {
            loadSlotsForDate(dateInput.value);
        });
    }

    // 5. Confirmation prompts on destructive actions
    document.querySelectorAll("[data-confirm]").forEach(function (el) {
        el.addEventListener("submit", function (e) {
            const msg = el.getAttribute("data-confirm");
            if (msg && !window.confirm(msg)) {
                e.preventDefault();
            }
        });
    });
});
