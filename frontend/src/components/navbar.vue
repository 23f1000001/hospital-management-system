<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

const route = useRoute();
const router = useRouter();
const currentUser = ref(null);

function syncUserFromStorage() {
  const raw = localStorage.getItem("user");
  if (!raw) {
    currentUser.value = null;
    return;
  }

  try {
    currentUser.value = JSON.parse(raw);
  } catch {
    currentUser.value = null;
  }
}

const role = computed(() => (currentUser.value?.role || "").toLowerCase());

const roleLabel = computed(() => {
  if (role.value === "admin") return "Admin";
  if (role.value === "doctor") return "Doctor";
  if (role.value === "patient") return "Patient";
  return "User";
});

const quickLinks = computed(() => {
  if (role.value === "admin") {
    return [
      { to: "/admin/unified-timeline", label: "Appointment Logs" },
      { to: "/admin/doctor-management", label: "Manage Doctors" },
      { to: "/admin/user-management", label: "Manage Users" },
      { to: "/admin/patient-records", label: "Patient Records" },
    ];
  }

  if (role.value === "doctor") {
    return [
      { to: "/doctor/appointments", label: "Appointments" },
      { to: "/doctor/availabilities", label: "Availability" },
      { to: "/doctor/treatments", label: "Treatments" },
    ];
  }

  if (role.value === "patient") {
    return [
      { to: "/patient/book-appointment", label: "Book" },
      { to: "/patient/appointments", label: "My Appointments" },
      { to: "/patient/treatments", label: "My Treatments" },
    ];
  }

  return [];
});

async function handleLogout() {
  try {
    await fetch("http://127.0.0.1:5000/auth/logout", {
      method: "POST",
      credentials: "include",
    });
  } catch {
    // Local cleanup still runs even if backend is unreachable.
  }

  localStorage.removeItem("user");
  syncUserFromStorage();
  router.push("/login");
}

onMounted(() => {
  syncUserFromStorage();
  window.addEventListener("storage", syncUserFromStorage);
});

onUnmounted(() => {
  window.removeEventListener("storage", syncUserFromStorage);
});

watch(
  () => route.fullPath,
  () => {
    syncUserFromStorage();
  },
  { immediate: true },
);
</script>

<template>
  <nav class="navbar navbar-expand-lg navbar-dark bg-dark mb-3">
    <div class="container-fluid">
      <router-link class="navbar-brand" to="/">HMS</router-link>

      <button
        class="navbar-toggler"
        type="button"
        data-bs-toggle="collapse"
        data-bs-target="#hmsNavbar"
        aria-controls="hmsNavbar"
        aria-expanded="false"
        aria-label="Toggle navigation"
      >
        <span class="navbar-toggler-icon"></span>
      </button>

      <div id="hmsNavbar" class="collapse navbar-collapse">
        <ul class="navbar-nav me-auto mb-2 mb-lg-0">
          <li class="nav-item">
            <router-link class="nav-link" to="/">Home</router-link>
          </li>

          <li v-for="link in quickLinks" :key="link.to" class="nav-item">
            <router-link class="nav-link" :to="link.to">{{ link.label }}</router-link>
          </li>
        </ul>

        <div class="d-flex gap-2">
          <router-link v-if="!currentUser" class="btn btn-outline-light btn-sm" to="/login">Login</router-link>
          <router-link v-if="!currentUser" class="btn btn-light btn-sm" to="/signup">Signup</router-link>
          <span v-if="currentUser" class="navbar-text text-light small">
            {{ currentUser.username }} ({{ roleLabel }})
          </span>
          <button v-if="currentUser" class="btn btn-outline-light btn-sm" type="button" @click="handleLogout">
            Logout
          </button>
        </div>
      </div>
    </div>
  </nav>
</template>
