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

function logout() {
  localStorage.removeItem("user");
  router.push("/login");
}
</script>

<template>
  <section>
    <h1>Home Page</h1>

    <p v-if="currentUser">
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
      <p>No role found. Please log in again.</p>
    </div>

    <button @click="logout">Logout</button>
  </section>
</template>

<style scoped></style>
