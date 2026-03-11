<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const apiBase = "http://localhost:5000";

const loading = ref(false);
const errorMessage = ref("");
const doctorMeta = ref({ name: "", specialization: "" });
const upcomingAppointments = ref([]);
const assignedRecords = ref([]);
const recentHistory = ref([]);
const availability = ref([]);
const navRows = [
  { label: "Upcoming Appointments", route: "/doctor/appointments" },
  { label: "Assigned Records", route: "/doctor/treatments" },
  { label: "Update Prescriptions", route: "/doctor/prescriptions" },
  { label: "Manage Availability", route: "/doctor/availabilities" },
  { label: "Payments", route: "/doctor/payments" },
];

const openRoute = (route) => {
  router.push(route);
};

function getLoggedInUser() {
  const raw = localStorage.getItem("user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

async function resolveDoctorId() {
  const user = getLoggedInUser();
  if (!user?.id) return null;
  if (user.doctor_id) return Number(user.doctor_id);

  const res = await fetch(`${apiBase}/api/doctor/by-user/${user.id}`);
  const data = await res.json();
  if (!res.ok || !data?.doctor_id) return null;

  const nextUser = { ...user, doctor_id: Number(data.doctor_id) };
  localStorage.setItem("user", JSON.stringify(nextUser));
  return Number(data.doctor_id);
}

async function fetchDashboard() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const doctorId = await resolveDoctorId();
    if (!doctorId) {
      errorMessage.value = "Doctor profile missing";
      return;
    }
    const res = await fetch(`${apiBase}/api/doctor/${doctorId}/dashboard/overview`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to load doctor dashboard";
      return;
    }

    doctorMeta.value = data.doctor || doctorMeta.value;
    upcomingAppointments.value = Array.isArray(data.upcoming_appointments)
      ? data.upcoming_appointments
      : [];
    assignedRecords.value = Array.isArray(data.assigned_records)
      ? data.assigned_records
      : [];
    recentHistory.value = Array.isArray(data.recent_history)
      ? data.recent_history
      : [];
    availability.value = Array.isArray(data.availability) ? data.availability : [];
  } catch {
    errorMessage.value = "Unable to load dashboard data";
  } finally {
    loading.value = false;
  }
}

onMounted(fetchDashboard);
</script>

<template>
  <section class="hms-page">
    <header class="card mb-3">
      <div class="card-body">
        <h2 class="h5 mb-1">Doctor Dashboard</h2>
        <p class="text-muted mb-2">{{ doctorMeta.name || "Doctor" }} - {{ doctorMeta.specialization || "General" }}</p>
      </div>
    </header>

    <p v-if="loading" class="text-muted">Loading dashboard...</p>
    <p v-if="errorMessage" class="text-danger">{{ errorMessage }}</p>

    <div class="card mb-3">
      <div class="card-body">
        <h3 class="h6">Quick Navigation</h3>
        <div class="list-group">
      <button
        v-for="row in navRows"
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
          <tr><th>#</th><th>Patient</th><th>Status</th></tr>
        </thead>
        <tbody>
          <tr v-if="!upcomingAppointments.length"><td colspan="3">No upcoming appointments</td></tr>
          <tr v-for="appt in upcomingAppointments" :key="appt.appointment_id">
            <td>{{ appt.appointment_id }}</td>
            <td>{{ appt.patient_name || "-" }}</td>
            <td>{{ appt.status }}</td>
          </tr>
        </tbody>
      </table>
      </div>
      </div>
    </article>

    <article class="card mb-3">
      <div class="card-body">
      <h3 class="h6">Assigned Records</h3>
      <div class="table-responsive">
      <table class="table table-sm">
        <thead>
          <tr><th>Patient</th><th>Visits</th></tr>
        </thead>
        <tbody>
          <tr v-if="!assignedRecords.length"><td colspan="2">No assigned records</td></tr>
          <tr v-for="row in assignedRecords" :key="row.patient_id">
            <td>{{ row.patient_name || `#${row.patient_id}` }}</td>
            <td>{{ row.visit_count }}</td>
          </tr>
        </tbody>
      </table>
      </div>
      </div>
    </article>

    <article class="card mb-3">
      <div class="card-body">
      <h3 class="h6">Patient History</h3>
      <div class="table-responsive">
      <table class="table table-sm">
        <thead>
          <tr><th>ID</th><th>Status</th><th>Diagnosis</th></tr>
        </thead>
        <tbody>
          <tr v-if="!recentHistory.length"><td colspan="3">No history rows</td></tr>
          <tr v-for="row in recentHistory" :key="row.appointment_id">
            <td>{{ row.appointment_id }}</td>
            <td>{{ row.status }}</td>
            <td>{{ row.diagnosis || "-" }}</td>
          </tr>
        </tbody>
      </table>
      </div>
      </div>
    </article>

    <article class="card">
      <div class="card-body">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <h3 class="h6 mb-0">Doctor Availability</h3>
        <button class="btn btn-primary btn-sm" @click="openRoute('/doctor/availabilities')">Manage</button>
      </div>
      <div class="table-responsive">
      <table class="table table-sm">
        <thead>
          <tr><th>Date</th><th>Morning</th><th>Evening</th></tr>
        </thead>
        <tbody>
          <tr v-if="!availability.length"><td colspan="3">No open slots</td></tr>
          <tr v-for="slot in availability" :key="`${slot.date}-${slot.time_slot}`">
            <td>{{ slot.date }}</td>
            <td>{{ slot.time_slot }}</td>
            <td>Open</td>
          </tr>
        </tbody>
      </table>
      </div>
      </div>
    </article>
  </section>
</template>
