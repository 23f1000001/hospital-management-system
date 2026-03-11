<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");

const patientId = ref(null);
const appointments = ref([]);
const doctors = ref([]);

function getLoggedInUser() {
  const raw = localStorage.getItem("user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

async function resolvePatientId() {
  const user = getLoggedInUser();
  if (!user?.id) {
    errorMessage.value = "User session not found. Please login again.";
    return;
  }

  if (user.patient_id) {
    patientId.value = Number(user.patient_id);
    return;
  }

  try {
    const res = await fetch(`${apiBase}/api/patient/by-user/${user.id}`);
    const data = await res.json();

    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Patient profile not found for current user";
      return;
    }

    patientId.value = Number(data.patient_id);
    const nextUser = { ...user, patient_id: patientId.value };
    localStorage.setItem("user", JSON.stringify(nextUser));
  } catch {
    errorMessage.value = "Failed to resolve patient profile";
  }
}

async function fetchDoctors() {
  try {
    const res = await fetch(`${apiBase}/api/patient/doctors/search`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch doctor list";
      return;
    }
    doctors.value = Array.isArray(data) ? data : [];
  } catch {
    errorMessage.value = "An error occurred while fetching doctor list";
  }
}

async function fetchAppointments() {
  if (!patientId.value) return;

  loading.value = true;
  errorMessage.value = "";

  try {
    const res = await fetch(
      `${apiBase}/api/appointment/list/patient/${patientId.value}`,
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch appointments";
      return;
    }
    appointments.value = Array.isArray(data) ? data : [];
  } catch {
    errorMessage.value = "An error occurred while fetching appointments";
  } finally {
    loading.value = false;
  }
}

function doctorById(doctorId) {
  return (
    doctors.value.find((d) => Number(d.doctor_id) === Number(doctorId)) || null
  );
}

function doctorDisplay(doctorId) {
  const doc = doctorById(doctorId);
  if (!doc) return `Doctor #${doctorId}`;
  return `${doc.name || "Unknown"}${doc.specialization ? ` (${doc.specialization})` : ""}`;
}

const sortedAppointments = computed(() => {
  return [...appointments.value].sort((a, b) => {
    if (a.date === b.date) return a.time_slot.localeCompare(b.time_slot);
    return a.date < b.date ? 1 : -1;
  });
});

const statusSummary = computed(() => {
  const summary = { booked: 0, completed: 0, cancelled: 0 };
  for (const appt of appointments.value) {
    const key = String(appt.status || "").toLowerCase();
    if (summary[key] !== undefined) summary[key] += 1;
  }
  return summary;
});

const todayIso = computed(() => new Date().toISOString().slice(0, 10));

const actionableAppointments = computed(() => {
  return appointments.value.filter((appt) => {
    const status = String(appt.status || "").toLowerCase();
    return status === "booked" || status === "scheduled";
  });
});

const todaysAppointments = computed(() => {
  return actionableAppointments.value
    .filter((appt) => appt.date === todayIso.value)
    .sort((a, b) => a.time_slot.localeCompare(b.time_slot));
});

const upcomingAppointments = computed(() => {
  return actionableAppointments.value
    .filter((appt) => appt.date > todayIso.value)
    .sort((a, b) => {
      if (a.date === b.date) return a.time_slot.localeCompare(b.time_slot);
      return a.date.localeCompare(b.date);
    });
});

async function refreshAll() {
  await Promise.all([fetchDoctors(), fetchAppointments()]);
}

onMounted(async () => {
  await resolvePatientId();
  await refreshAll();
});
</script>

<template>
  <section class="hms-page">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <div>
        <h1 class="h5 mb-1">My Appointments</h1>
        <p class="text-muted mb-0">Track your booking history.</p>
      </div>
      <button class="btn btn-secondary btn-sm" @click="refreshAll" :disabled="loading">Refresh</button>
    </div>

    <div class="d-flex flex-wrap gap-2 mb-3">
      <span class="badge text-bg-secondary">Total: {{ appointments.length }}</span>
      <span class="badge text-bg-primary">Booked: {{ statusSummary.booked }}</span>
      <span class="badge text-bg-success">Completed: {{ statusSummary.completed }}</span>
      <span class="badge text-bg-danger">Cancelled: {{ statusSummary.cancelled }}</span>
      <span class="badge text-bg-info">Today: {{ todaysAppointments.length }}</span>
      <span class="badge text-bg-warning">Upcoming: {{ upcomingAppointments.length }}</span>
    </div>

    <p v-if="loading" class="text-muted">Loading appointments...</p>
    <p v-if="errorMessage" class="text-danger">{{ errorMessage }}</p>

    <div class="card mb-3" v-if="!loading">
      <div class="card-body">
      <h2 class="h6">Today's Appointments</h2>
      <div class="table-responsive">
    <table class="table table-sm">
      <thead>
        <tr>
          <th>ID</th>
          <th>Doctor</th>
          <th>Date</th>
          <th>Time Slot</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="!todaysAppointments.length"><td colspan="5">No appointments for today.</td></tr>
        <tr v-for="appt in todaysAppointments" :key="`today-${appt.id}`">
          <td>{{ appt.id }}</td>
          <td>{{ doctorDisplay(appt.doctor_id) }}</td>
          <td>{{ appt.date }}</td>
          <td>{{ appt.time_slot }}</td>
          <td>{{ appt.status }}</td>
        </tr>
      </tbody>
    </table>
      </div>
      </div>
    </div>

    <div class="card mb-3" v-if="!loading">
      <div class="card-body">
      <h2 class="h6">Upcoming Appointments (Tomorrow and Onwards)</h2>
      <div class="table-responsive">
    <table class="table table-sm">
      <thead>
        <tr>
          <th>ID</th>
          <th>Doctor</th>
          <th>Date</th>
          <th>Time Slot</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="!upcomingAppointments.length"><td colspan="5">No upcoming appointments.</td></tr>
        <tr v-for="appt in upcomingAppointments" :key="`upcoming-${appt.id}`">
          <td>{{ appt.id }}</td>
          <td>{{ doctorDisplay(appt.doctor_id) }}</td>
          <td>{{ appt.date }}</td>
          <td>{{ appt.time_slot }}</td>
          <td>{{ appt.status }}</td>
        </tr>
      </tbody>
    </table>
      </div>
      </div>
    </div>

    <div class="card" v-if="!loading && sortedAppointments.length">
      <div class="card-body">
      <h2 class="h6">All Appointments</h2>
      <div class="table-responsive">
    <table class="table table-sm">
      <thead>
        <tr>
          <th>ID</th>
          <th>Doctor</th>
          <th>Date</th>
          <th>Time Slot</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="appt in sortedAppointments" :key="appt.id">
          <td>{{ appt.id }}</td>
          <td>{{ doctorDisplay(appt.doctor_id) }}</td>
          <td>{{ appt.date }}</td>
          <td>{{ appt.time_slot }}</td>
          <td>{{ appt.status }}</td>
        </tr>
      </tbody>
    </table>
      </div>
      </div>
    </div>

    <p v-else-if="!loading" class="text-muted">No appointments found.</p>
  </section>
</template>

<style scoped></style>
