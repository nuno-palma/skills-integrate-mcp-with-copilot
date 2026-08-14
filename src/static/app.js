document.addEventListener("DOMContentLoaded", () => {
  // ==================== DOM Elements ====================
  const authModal = document.getElementById("auth-modal");
  const loginFormContainer = document.getElementById("login-form-container");
  const registerFormContainer = document.getElementById("register-form-container");
  const loginForm = document.getElementById("login-form");
  const registerForm = document.getElementById("register-form");
  const loginHeaderBtn = document.getElementById("login-header-btn");
  const logoutBtn = document.getElementById("logout-btn");
  const userInfo = document.getElementById("user-info");
  const closeBtn = document.querySelector(".close-btn");
  const toggleToRegister = document.getElementById("toggle-to-register");
  const toggleToLogin = document.getElementById("toggle-to-login");
  
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const signupContainer = document.getElementById("signup-container");
  const messageDiv = document.getElementById("message");
  const loginMessage = document.getElementById("login-message");
  const registerMessage = document.getElementById("register-message");

  // ==================== Authentication Logic ====================

  function showAuthModal() {
    authModal.classList.remove("hidden");
    loginFormContainer.classList.remove("hidden");
    registerFormContainer.classList.add("hidden");
  }

  function hideAuthModal() {
    authModal.classList.add("hidden");
    clearMessages();
  }

  function toggleToRegisterForm() {
    loginFormContainer.classList.add("hidden");
    registerFormContainer.classList.remove("hidden");
  }

  function toggleToLoginForm() {
    registerFormContainer.classList.add("hidden");
    loginFormContainer.classList.remove("hidden");
  }

  function showMessage(messageEl, text, isError = false) {
    messageEl.textContent = text;
    messageEl.className = isError ? "error" : "success";
    messageEl.classList.remove("hidden");
  }

  function clearMessages() {
    loginMessage.classList.add("hidden");
    registerMessage.classList.add("hidden");
  }

  async function checkAuthStatus() {
    try {
      const response = await fetch("/auth/verify");
      const data = await response.json();

      if (data.authenticated) {
        // User is logged in
        userInfo.textContent = `Logged in as: ${data.email}`;
        userInfo.classList.remove("hidden");
        loginHeaderBtn.classList.add("hidden");
        logoutBtn.classList.remove("hidden");
        signupContainer.classList.remove("hidden");
        return true;
      } else {
        // User is not logged in
        userInfo.classList.add("hidden");
        loginHeaderBtn.classList.remove("hidden");
        logoutBtn.classList.add("hidden");
        signupContainer.classList.add("hidden");
        return false;
      }
    } catch (error) {
      console.error("Error checking auth status:", error);
      return false;
    }
  }

  loginHeaderBtn.addEventListener("click", showAuthModal);

  closeBtn.addEventListener("click", hideAuthModal);

  window.addEventListener("click", (event) => {
    if (event.target === authModal) {
      hideAuthModal();
    }
  });

  toggleToRegister.addEventListener("click", (event) => {
    event.preventDefault();
    toggleToRegisterForm();
  });

  toggleToLogin.addEventListener("click", (event) => {
    event.preventDefault();
    toggleToLoginForm();
  });

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = document.getElementById("login-email").value;
    const password = document.getElementById("login-password").value;

    try {
      const response = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
        credentials: "include",
      });

      const result = await response.json();

      if (response.ok) {
        showMessage(loginMessage, "Login successful! Redirecting...", false);
        loginForm.reset();
        setTimeout(() => {
          hideAuthModal();
          checkAuthStatus();
          fetchActivities();
        }, 1500);
      } else {
        showMessage(loginMessage, result.detail || "Login failed", true);
      }
    } catch (error) {
      showMessage(loginMessage, "Failed to login. Please try again.", true);
      console.error("Error logging in:", error);
    }
  });

  registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const name = document.getElementById("register-name").value;
    const email = document.getElementById("register-email").value;
    const password = document.getElementById("register-password").value;

    try {
      const response = await fetch("/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password, name }),
      });

      const result = await response.json();

      if (response.ok) {
        showMessage(registerMessage, "Registration successful! Please login.", false);
        registerForm.reset();
        setTimeout(() => {
          toggleToLoginForm();
          document.getElementById("login-email").value = email;
        }, 1500);
      } else {
        showMessage(registerMessage, result.detail || "Registration failed", true);
      }
    } catch (error) {
      showMessage(registerMessage, "Failed to register. Please try again.", true);
      console.error("Error registering:", error);
    }
  });

  logoutBtn.addEventListener("click", async () => {
    try {
      const response = await fetch("/auth/logout", {
        method: "POST",
        credentials: "include",
      });

      if (response.ok) {
        checkAuthStatus();
        activitiesList.innerHTML = "";
        activitySelect.innerHTML = '<option value="">-- Select an activity --</option>';
      }
    } catch (error) {
      console.error("Error logging out:", error);
    }
  });

  // ==================== Activities Logic ====================

  // Function to fetch activities from API
  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      const activities = await response.json();

      // Clear loading message
      activitiesList.innerHTML = "";

      // Populate activities list
      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const spotsLeft =
          details.max_participants - details.participants.length;

        // Create participants HTML with delete icons instead of bullet points
        const participantsHTML =
          details.participants.length > 0
            ? `<div class="participants-section">
              <h5>Participants:</h5>
              <ul class="participants-list">
                ${details.participants
                  .map(
                    (email) =>
                      `<li><span class="participant-email">${email}</span><button class="delete-btn" data-activity="${name}" data-email="${email}">❌</button></li>`
                  )
                  .join("")}
              </ul>
            </div>`
            : `<p><em>No participants yet</em></p>`;

        activityCard.innerHTML = `
          <h4>${name}</h4>
          <p>${details.description}</p>
          <p><strong>Schedule:</strong> ${details.schedule}</p>
          <p><strong>Availability:</strong> ${spotsLeft} spots left</p>
          <div class="participants-container">
            ${participantsHTML}
          </div>
        `;

        activitiesList.appendChild(activityCard);

        // Add option to select dropdown
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        activitySelect.appendChild(option);
      });

      // Add event listeners to delete buttons
      document.querySelectorAll(".delete-btn").forEach((button) => {
        button.addEventListener("click", handleUnregister);
      });
    } catch (error) {
      activitiesList.innerHTML =
        "<p>Failed to load activities. Please try again later.</p>";
      console.error("Error fetching activities:", error);
    }
  }

  // Handle unregister functionality
  async function handleUnregister(event) {
    const button = event.target;
    const activity = button.getAttribute("data-activity");
    const email = button.getAttribute("data-email");

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/unregister?email=${encodeURIComponent(email)}`,
        {
          method: "DELETE",
        }
      );

      const result = await response.json();

      if (response.ok) {
        messageDiv.textContent = result.message;
        messageDiv.className = "success";

        // Refresh activities list to show updated participants
        fetchActivities();
      } else {
        messageDiv.textContent = result.detail || "An error occurred";
        messageDiv.className = "error";
      }

      messageDiv.classList.remove("hidden");

      // Hide message after 5 seconds
      setTimeout(() => {
        messageDiv.classList.add("hidden");
      }, 5000);
    } catch (error) {
      messageDiv.textContent = "Failed to unregister. Please try again.";
      messageDiv.className = "error";
      messageDiv.classList.remove("hidden");
      console.error("Error unregistering:", error);
    }
  }

  // Handle form submission
  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    // Get logged-in user's email from the session
    try {
      const response = await fetch("/auth/verify");
      const data = await response.json();

      if (!data.authenticated) {
        messageDiv.textContent = "Please login first";
        messageDiv.className = "error";
        messageDiv.classList.remove("hidden");
        return;
      }

      const email = data.email;
      const activity = document.getElementById("activity").value;

      try {
        const signupResponse = await fetch(
          `/activities/${encodeURIComponent(
            activity
          )}/signup?email=${encodeURIComponent(email)}`,
          {
            method: "POST",
          }
        );

        const result = await signupResponse.json();

        if (signupResponse.ok) {
          messageDiv.textContent = result.message;
          messageDiv.className = "success";
          signupForm.reset();

          // Refresh activities list to show updated participants
          fetchActivities();
        } else {
          messageDiv.textContent = result.detail || "An error occurred";
          messageDiv.className = "error";
        }

        messageDiv.classList.remove("hidden");

        // Hide message after 5 seconds
        setTimeout(() => {
          messageDiv.classList.add("hidden");
        }, 5000);
      } catch (error) {
        messageDiv.textContent = "Failed to sign up. Please try again.";
        messageDiv.className = "error";
        messageDiv.classList.remove("hidden");
        console.error("Error signing up:", error);
      }
    } catch (error) {
      console.error("Error getting user info:", error);
    }
  });

  // ==================== Initialize App ====================
  
  // Check if user is logged in
  checkAuthStatus();
  
  // Fetch activities
  fetchActivities();
});
