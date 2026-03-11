<script setup>
import { computed } from "vue";
import { useRouter } from "vue-router";
import AdminDash from "@/components/AdminDash.vue";
import DoctorDash from "@/components/DoctorDash.vue";
import PatientDash from "@/components/PatientDash.vue";

const router = useRouter();

const currentUser = computed(() => {
  const raw = localStorage.getItem("user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
});

const currentRole = computed(() => currentUser.value?.role || "");

async function logout() {
  try {
    await fetch("http://127.0.0.1:5000/auth/logout", { method: "POST" });
  } catch {
    // Clear local state even if backend logout call fails.
  } finally {
    localStorage.removeItem("user");
    router.push("/login");
  }
}
</script>

<template>
  <section class="hms-page">
    <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
      <h1 class="h4 mb-0">Home</h1>
      <button class="btn btn-outline-danger btn-sm" @click="logout">Logout</button>
    </div>

    <p v-if="currentUser" class="text-muted">
      Welcome, {{ currentUser.username }} ({{ currentRole }})
    </p>

    <div v-if="currentRole === 'admin'">
      <AdminDash />
    </div>

    <div v-else-if="currentRole === 'doctor'">
      <DoctorDash />
    </div>

    <div v-else-if="currentRole === 'patient'">
      <PatientDash />
    </div>

    <div v-else>
      <p class="text-muted">No role found. Please log in again.</p>
    </div>
  </section>
</template>

<style scoped></style>
