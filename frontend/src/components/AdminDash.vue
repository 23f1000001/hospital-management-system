<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const apiBase = "http://localhost:5000";

const loading = ref(false);
const errorMessage = ref("");
const stats = ref({ users: 0, doctors: 0, patients: 0, departments: 0 });
const upcomingAppointments = ref([]);
const recentHistory = ref([]);
const navRows = [
  { label: "Audit Logs", route: "/admin/audit-logs" },
  { label: "Manage Doctors", route: "/admin/doctor-management" },
  { label: "Appointment Logs", route: "/admin/unified-timeline" },
  { label: "Patient Records", route: "/admin/patient-records" },
  { label: "Manage Users", route: "/admin/user-management" },
];

const openRoute = (route) => {
  router.push(route);
};

async function fetchOverview() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const res = await fetch(`${apiBase}/api/admin/dashboard/overview`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to load dashboard";
      return;
    }
    stats.value = data.stats || stats.value;
    upcomingAppointments.value = Array.isArray(data.upcoming_appointments)
      ? data.upcoming_appointments
      : [];
    recentHistory.value = Array.isArray(data.recent_history)
      ? data.recent_history
      : [];
  } catch {
    errorMessage.value = "Unable to load dashboard data";
  } finally {
    loading.value = false;
  }
}

onMounted(fetchOverview);
</script>

<template>
  <section class="hms-page">
    <header class="card mb-3">
      <div class="card-body">
        <h2 class="h5 mb-2">Admin Dashboard</h2>
        <p class="text-muted mb-2">Operations overview and management shortcuts.</p>
        <div class="d-flex flex-wrap gap-2 small">
          <span class="badge text-bg-secondary">Users: {{ stats.users }}</span>
          <span class="badge text-bg-secondary">Doctors: {{ stats.doctors }}</span>
          <span class="badge text-bg-secondary">Patients: {{ stats.patients }}</span>
          <span class="badge text-bg-secondary">Departments: {{ stats.departments }}</span>
        </div>
      </div>
    </header>

    <p v-if="loading" class="text-muted">Loading dashboard...</p>
    <p v-if="errorMessage" class="text-danger">{{ errorMessage }}</p>

    <div class="card mb-3">
      <div class="card-body">
        <h3 class="h6">Quick Navigation</h3>
        <div class="list-group">
          <button
        v-for="(row, index) in navRows"
        :key="row.route"
        class="list-group-item list-group-item-action d-flex justify-content-between align-items-center"
        @click="openRoute(row.route)"
      >
        <span>{{ row.label }}</span>
        <span class="text-muted">></span>
      </button>
        </div>
      </div>
    </div>

    <article class="card mb-3">
      <div class="card-body">
      <h3 class="h6">Upcoming Appointments</h3>
      <div class="table-responsive">
      <table class="table table-sm">
        <thead>
          <tr><th>Appointment</th><th>Status</th></tr>
        </thead>
        <tbody>
          <tr v-if="!upcomingAppointments.length"><td colspan="2">No upcoming data</td></tr>
          <tr v-for="appt in upcomingAppointments" :key="appt.appointment_id">
            <td>#{{ appt.appointment_id }} · {{ appt.doctor_name || "Doctor" }}</td>
            <td>{{ appt.status }}</td>
          </tr>
        </tbody>
      </table>
      </div>
      </div>
    </article>

    <article class="card">
      <div class="card-body">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <h3 class="h6 mb-0">Patient History</h3>
        <button class="btn btn-secondary btn-sm" @click="openRoute('/admin/patient-records')">See All</button>
      </div>
      <div class="table-responsive">
      <table class="table table-sm">
        <thead>
          <tr><th>ID</th><th>Patient</th><th>Doctor</th><th>Diagnosis</th></tr>
        </thead>
        <tbody>
          <tr v-if="!recentHistory.length"><td colspan="4">No history data</td></tr>
          <tr v-for="row in recentHistory" :key="row.appointment_id">
            <td>{{ row.appointment_id }}</td>
            <td>{{ row.patient_name || "-" }}</td>
            <td>{{ row.doctor_name || "-" }}</td>
            <td>{{ row.diagnosis || "-" }}</td>
          </tr>
        </tbody>
      </table>
      </div>
      </div>
    </article>
  </section>
</template>
