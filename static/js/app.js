document.addEventListener("DOMContentLoaded", () => {
  const flash = document.getElementById("flash-data");
  if (flash) {
    JSON.parse(flash.dataset.messages).forEach(([category, message]) => {
      Swal.fire({
        icon: category === "danger" ? "error" : category,
        title: message,
        timer: 2200,
        showConfirmButton: false
      });
    });
  }

  document.querySelectorAll(".needs-validation").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!form.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
      }
      form.classList.add("was-validated");
    });
  });

  document.querySelectorAll(".confirm-delete").forEach((button) => {
    button.addEventListener("click", (event) => {
      event.preventDefault();
      Swal.fire({
        title: "Delete this record?",
        icon: "warning",
        showCancelButton: true,
        confirmButtonText: "Delete"
      }).then((result) => {
        if (result.isConfirmed) button.closest("form").submit();
      });
    });
  });

  document.querySelectorAll(".edit-room").forEach((button) => {
    button.addEventListener("click", () => {
      const room = JSON.parse(button.dataset.room);
      Object.keys(room).forEach((key) => {
        const field = document.getElementById(`room-${key}`);
        if (field) field.value = room[key];
      });
    });
  });

  document.querySelectorAll(".edit-tenant").forEach((button) => {
    button.addEventListener("click", () => {
      const tenant = JSON.parse(button.dataset.tenant);
      Object.keys(tenant).forEach((key) => {
        const field = document.getElementById(`tenant-${key}`);
        if (field) field.value = tenant[key];
      });
    });
  });

  document.querySelectorAll(".edit-notice").forEach((button) => {
    button.addEventListener("click", () => {
      const notice = JSON.parse(button.dataset.notice);
      Object.keys(notice).forEach((key) => {
        const field = document.getElementById(`notice-${key}`);
        if (field) field.value = notice[key];
      });
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });

  const occupancy = document.getElementById("occupancyChart");
  if (occupancy) {
    new Chart(occupancy, {
      type: "doughnut",
      data: { labels: ["Occupied", "Vacant"], datasets: [{ data: JSON.parse(occupancy.dataset.values), backgroundColor: ["#ef4444", "#22c55e"] }] }
    });
  }

  const payment = document.getElementById("paymentChart");
  if (payment) {
    new Chart(payment, {
      type: "bar",
      data: { labels: JSON.parse(payment.dataset.labels), datasets: [{ label: "Payments", data: JSON.parse(payment.dataset.values), backgroundColor: "#2454d6" }] },
      options: { scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
    });
  }
});

// Show / Hide Password using Eye Icon
function togglePassword(inputId, button) {
  const passwordInput = document.getElementById(inputId);
  const icon = button.querySelector("i");

  if (!passwordInput || !icon) return;

  if (passwordInput.type === "password") {
    passwordInput.type = "text";
    icon.classList.replace("fa-eye", "fa-eye-slash");
    button.setAttribute("aria-label", "Hide password");
  } else {
    passwordInput.type = "password";
    icon.classList.replace("fa-eye-slash", "fa-eye");
    button.setAttribute("aria-label", "Show password");
  }
}